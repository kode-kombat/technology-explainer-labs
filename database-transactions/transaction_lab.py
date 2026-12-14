#!/usr/bin/env python3
"""Original SQLite process-exit experiment; creates only owned temporary databases."""
import hashlib
from datetime import datetime, timezone
import json
import multiprocessing as mp
import os
from pathlib import Path
import platform
import sqlite3
import sys
import tempfile

CASES = ("autocommit_first", "transaction_first", "transaction_both", "committed_both")


def connect(path):
    # Python's implicit BEGIN is disabled: explicit SQL boundaries are visible.
    db = sqlite3.connect(path, isolation_level=None)
    assert db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete"
    db.execute("PRAGMA synchronous=FULL")
    assert db.execute("PRAGMA synchronous").fetchone()[0] == 2
    return db


def rows(db):
    return dict(db.execute("SELECT name, points FROM scores ORDER BY name"))


def writer(path, case, pipe):
    db = connect(path)
    trace = []
    db.set_trace_callback(trace.append)
    grouped = case != "autocommit_first"
    if grouped:
        db.execute("BEGIN")
    db.execute("UPDATE scores SET points=points-20 WHERE name='A'")
    if case in ("transaction_both", "committed_both"):
        db.execute("UPDATE scores SET points=points+20 WHERE name='B'")
    if case == "committed_both":
        db.execute("COMMIT")
    local_rows = rows(db)
    pipe.send({"case": case, "writer_view_before_exit": local_rows,
               "in_transaction_before_exit": db.in_transaction,
               "executed_sql": trace,
               "journal_mode": db.execute("PRAGMA journal_mode").fetchone()[0],
               "synchronous": db.execute("PRAGMA synchronous").fetchone()[0]})
    # No close(), commit(), rollback(), context-manager exit or Python cleanup.
    os._exit(73)


def main():
    result = {"observed_at": datetime.now(timezone.utc).isoformat(), "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
              "platform": platform.platform(), "method": "spawned writer os._exit(73), then new connection SELECT",
              "limits": "Process exit, not OS crash/power loss; no timing, concurrent-writer, WAL or full-ACID benchmark.",
              "cases": []}
    ctx = mp.get_context("spawn")
    with tempfile.TemporaryDirectory(prefix="sqlite-transaction-lab-") as folder:
        owned = Path(folder)
        for case in CASES:
            path = owned / (case + ".db")
            assert path.parent == owned and not path.exists()
            db = connect(path)
            db.execute("CREATE TABLE scores(name TEXT PRIMARY KEY, points INTEGER NOT NULL CHECK(points>=0))")
            db.executemany("INSERT INTO scores VALUES(?,?)", [("A", 100), ("B", 100)])
            assert rows(db) == {"A": 100, "B": 100}
            db.close()
            receive, send = ctx.Pipe(duplex=False)
            process = ctx.Process(target=writer, args=(str(path), case, send))
            process.start()
            send.close()
            if not receive.poll(15):
                process.terminate()
                process.join(5)
                raise RuntimeError("writer did not reach its checkpoint")
            checkpoint = receive.recv()
            receive.close()
            process.join(15)
            if process.is_alive():
                process.terminate()
                process.join(5)
                raise RuntimeError("writer did not exit")
            assert process.exitcode == 73
            journal = Path(str(path) + "-journal")
            before = {"exists": journal.exists(),
                      "bytes": journal.stat().st_size if journal.exists() else 0,
                      "header_first_16_hex": journal.read_bytes()[:16].hex() if journal.exists() else None}
            # Reading through SQLite performs any recovery it needs; do not manually delete journals.
            reopened = sqlite3.connect(path, isolation_level=None)
            actual = rows(reopened)
            integrity = reopened.execute("PRAGMA integrity_check").fetchone()[0]
            reopened.close()
            expected = {"A": 80, "B": 100} if case == "autocommit_first" else {"A": 80, "B": 120} if case == "committed_both" else {"A": 100, "B": 100}
            assert actual == expected, (case, actual)
            assert integrity == "ok"
            assert checkpoint["in_transaction_before_exit"] == (case in ("transaction_first", "transaction_both"))
            result["cases"].append({**checkpoint, "exit_code": process.exitcode,
                                    "reopened_rows": actual, "reopened_total": sum(actual.values()),
                                    "integrity_check": integrity, "journal_before_reopen": before,
                                    "journal_exists_after_read": journal.exists(),
                                    "database_sha256_after_read": hashlib.sha256(path.read_bytes()).hexdigest()})
    result["temporary_directory_removed"] = not owned.exists()
    assert result["temporary_directory_removed"]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
