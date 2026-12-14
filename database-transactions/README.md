# Two point updates and an abrupt writer exit

Original Python 3.11+ standard-library experiment. No pip packages, services, user database files or accounts.

```sh
python3 transaction_lab.py > my-proof.json
```

Run the saved script as a file, not an interactive pasted multiprocessing snippet. It uses spawned child processes. Each case gets a separate database inside one newly created temporary directory. Children exit directly with `os._exit(73)`, after a synchronous pipe checkpoint; no close/rollback/cleanup handler runs in the child. Parent waits for that exact exit, then reads through a new SQLite connection. The parent removes only its owned temporary directory at the end. The script accepts no database path and never opens a user's existing database.

| Case | Writer sees before exit | New connection reads |
| --- | --- | --- |
| Separate implicit transactions, first update only |80/100|80/100|
| BEGIN, first update, no COMMIT |80/100|100/100|
| BEGIN, both updates, no COMMIT |80/120|100/100|
| BEGIN, both, COMMIT returned, exit |80/120|80/120|

All start 100/100. Updates subtract 20 from A and add 20 to B. The intended application total is 200. Schema constraints do not enforce that cross-row total. A database integrity check can say okay despite an incomplete application operation.

Recorded author run: Python 3.11.15, SQLite 3.53.4. DELETE journal mode; synchronous FULL (2), actual settings asserted. Driver isolation_level=None disables implicit Python BEGIN; explicit SQL controls grouping. See proof-results.json for actual platform, SQL trace, flags, rows, exit codes, file hashes, journal metadata and removed-directory assertion. Each run can have different journal salt/header/hash values; do not expect byte-identical JSON or overwrite an approved proof.

An existing journal is not proof a hot journal replayed. These small transactions may leave dirty pages only in memory; the initial recorded journal header is zeroed. Do not delete or rename journals to simulate recovery. The diagram explains documented rollback-journal mechanics, not an extracted physical-page trace.

Bounds: abrupt writer-process exit only, not OS/power loss, storage failure, timing/speed, concurrent writers, WAL or every ACID guarantee. SQLite FULL+DELETE has power-loss durability qualifications; this result does not prove a hardware persistence guarantee. No real financial/accounting advice or permanent data mutation.
