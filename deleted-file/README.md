# An open file after its names disappear

Run `python3 deleted_file_lab.py` on a compatible Unix-style ordinary filesystem. Tested with CPython3.11.15 on macOS26.0.1 (Darwin25.0.0), arm64. Standard library only; no third-party dependencies, network calls or installation are required.

The script creates its own temporary directory. It creates `notes.txt` containing `Milk and bread`, opens it, adds a second hard link `spare.txt`, then unlinks both names. Assertions verify directory-link counts1→2→1→0, a missing-path ENOENT error, exact original content still read through the old descriptor, an actual appended second line, a distinct replacement file at `notes.txt`, and EBADF when reading after close. The temporary directory is cleaned automatically. Sherlock is merely a fictional example tester; no lore or observed-human claim is involved.

Read the JSON output and compare states, not arbitrary inode numbers across different runs. The device/inode pair is compared while the original remains open; this is not a permanent global identity guarantee. Do not adapt this exercise to your own documents or disks. It does not test free-space accounting, secure deletion, recovery, SSD/TRIM, snapshots, cloud retention or every operating system.
