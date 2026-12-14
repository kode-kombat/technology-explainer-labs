# Matching a SQLite index to a query

Run `python3 index_lab.py` from the folder containing the script. Python standard library only; tested with CPython 3.11.15 and its bundled SQLite 3.53.4. No installation, server, network access or personal database is required.

The script creates an in-memory50,000-row reader directory using original `.test` email addresses and closes it in `finally`. Six cases compare a table scan, plain email index, lower(email) mismatch, matching expression index, absent key and covering email/name index. The actual plans and answers are asserted. Sherlock is an explicitly fictional tester; no human participation or lore knowledge is implied.

Progress callbacks run every 1 SQLite VM instruction during query execution/fetch. Counts are not disk reads, rows visited, milliseconds or a universal performance multiplier. Total database page counts include earlier retained indexes and do not isolate individual index sizes. Exact plan text and counts can change with SQLite/version/schema/data. The sample row/locator records support conceptual diagrams, not an internal physical B-tree trace. The lower() fixture is ASCII, not a full Unicode casefold or email-policy demonstration.
