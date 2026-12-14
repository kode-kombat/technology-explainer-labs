"""Original in-memory SQLite index controls. No personal data or external service."""
import hashlib
import json
import platform
import sqlite3
from pathlib import Path

ROWS = 50_000
TARGET = "member-49999@example.test"


def run():
    db = sqlite3.connect(":memory:")
    cases = []
    try:
        db.execute("CREATE TABLE people (id INTEGER PRIMARY KEY, email TEXT, name TEXT)")
        db.executemany("INSERT INTO people VALUES (?, ?, ?)",
                       ((i, f"member-{i}@example.test", f"Reader {i}") for i in range(ROWS)))
        db.commit()

        def measure(label, sql, value=TARGET):
            # Observe the prepared plan separately; count only executing/fetching the SELECT.
            plan = [list(row) for row in db.execute("EXPLAIN QUERY PLAN " + sql, (value,))]
            callbacks = 0
            def progress():
                nonlocal callbacks
                callbacks += 1
                return 0
            db.set_progress_handler(progress, 1)
            try:
                result = [list(row) for row in db.execute(sql, (value,)).fetchall()]
            finally:
                db.set_progress_handler(None, 0)
            row = {"label": label, "sql": sql, "parameter": value,
                   "plan": plan, "result": result, "vm_progress_callbacks_every_1_instruction": callbacks,
                   "total_database_pages_at_this_stage": db.execute("PRAGMA page_count").fetchone()[0]}
            cases.append(row)
            return row

        plain = "SELECT name FROM people WHERE email = ?"
        expression = "SELECT name FROM people WHERE lower(email) = ?"
        baseline = measure("no_secondary_index", plain)
        db.execute("CREATE INDEX people_email ON people(email)")
        db.commit()
        indexed = measure("matching_email_index", plain)
        wrapped = measure("different_expression_plain_index", expression)
        db.execute("CREATE INDEX people_lower_email ON people(lower(email))")
        db.commit()
        repaired = measure("matching_expression_index", expression)
        missing = measure("missing_key_boundary", expression, "absent@example.test")
        db.execute("CREATE INDEX people_email_name ON people(email, name)")
        db.commit()
        covering = measure("covering_email_name_index", plain)
        assert all(row["result"] == [["Reader 49999"]] for row in cases if row is not missing)
        assert missing["result"] == []
        assert baseline["plan"][0][-1] == "SCAN people"
        assert "SEARCH people USING INDEX people_email" in indexed["plan"][0][-1]
        assert wrapped["plan"][0][-1] == "SCAN people"
        assert "people_lower_email" in repaired["plan"][0][-1] and "SEARCH" in repaired["plan"][0][-1]
        assert "COVERING INDEX people_email_name" in covering["plan"][0][-1]
        assert baseline["vm_progress_callbacks_every_1_instruction"] > indexed["vm_progress_callbacks_every_1_instruction"]
        assert wrapped["vm_progress_callbacks_every_1_instruction"] > repaired["vm_progress_callbacks_every_1_instruction"]
        # Real rowid locators for five display examples, not a physical page or traversal trace.
        example_rows = [list(row) for row in db.execute(
            "SELECT rowid, email, name FROM people WHERE id IN (100,200,300,400,49999) ORDER BY id")]
        sorted_index_examples = [list(row) for row in db.execute(
            "SELECT email, rowid FROM people WHERE id IN (100,200,300,400,49999) ORDER BY email")]
        assert db.execute("SELECT count(*) FROM people").fetchone()[0] == ROWS
        return {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                "rows": ROWS, "database": "In-memory, original public .test email fixtures only",
                "fictional_context": "Sherlock is a fictional example tester looking up a reader",
                "cases": cases, "display_example_rows": example_rows,
                "sorted_index_examples": sorted_index_examples,
                "row_count_unchanged": True,
                "limits": "VM callback counts are not disk reads, row visits, latency or general speedups. Plans/page totals depend on version and schema; displayed routes are conceptual, not physical B-tree traces. ASCII lower fixture, not a universal Unicode casefold example.",
                "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    finally:
        db.close()


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
