"""Original Unix-style ordinary-file lab; only its owned temporary files are changed."""
import errno
import hashlib
import json
import os
import platform
import tempfile
from pathlib import Path

if os.name != "posix":
    raise SystemExit("This lab requires Unix-style unlink semantics; tested on macOS, not Windows.")

ORIGINAL = b"Milk and bread\n"
APPENDED = b"Buy batteries\n"
REPLACEMENT = b"A new shopping list\n"


def identity(stat):
    return stat.st_dev, stat.st_ino


def read_handle(fd):
    os.lseek(fd, 0, os.SEEK_SET)
    return os.read(fd, 4096)


def run():
    events = []
    with tempfile.TemporaryDirectory(prefix="kode-owned-deleted-file-") as owned:
        first = Path(owned) / "notes.txt"
        second = Path(owned) / "spare.txt"
        first.write_bytes(ORIGINAL)
        fd = os.open(first, os.O_RDWR)
        original_identity = identity(os.fstat(fd))
        try:
            def record(action):
                stat = os.fstat(fd)
                assert identity(stat) == original_identity
                row = {"action": action, "notes_exists": first.exists(),
                       "spare_exists": second.exists(), "original_link_count": stat.st_nlink,
                       "open_handle_reads": read_handle(fd).decode(),
                       "handle_still_original_object": True}
                events.append(row)
                return row

            assert record("create_and_open")["original_link_count"] == 1
            os.link(first, second)
            assert identity(os.stat(second)) == original_identity
            assert record("add_second_hard_link")["original_link_count"] == 2
            first.unlink()
            assert second.read_bytes() == ORIGINAL
            assert record("unlink_notes")["original_link_count"] == 1
            second.unlink()
            row = record("unlink_spare")
            assert row["original_link_count"] == 0
            assert not row["notes_exists"] and not row["spare_exists"]
            try:
                first.read_bytes()
            except FileNotFoundError as error:
                assert error.errno == errno.ENOENT
                missing_name_failed = True
            else:
                raise AssertionError("Opening the removed name unexpectedly succeeded")
            assert read_handle(fd) == ORIGINAL
            os.lseek(fd, 0, os.SEEK_END)
            assert os.write(fd, APPENDED) == len(APPENDED)
            assert read_handle(fd) == ORIGINAL + APPENDED
            record("write_through_open_handle")
            first.write_bytes(REPLACEMENT)
            replacement_is_distinct = identity(os.stat(first)) != original_identity
            assert replacement_is_distinct
            assert first.read_bytes() == REPLACEMENT
            assert read_handle(fd) == ORIGINAL + APPENDED
            row = record("recreate_notes_as_new_file")
            row.update({"new_notes_reads": first.read_text(),
                        "same_path_new_object": replacement_is_distinct})
        finally:
            os.close(fd)
        try:
            os.read(fd, 1)
        except OSError as error:
            assert error.errno == errno.EBADF
            closed_handle_refused = True
        else:
            raise AssertionError("Closed descriptor unexpectedly worked")
        assert first.read_bytes() == REPLACEMENT
        assert not second.exists()
    assert not Path(owned).exists()
    return {"python": platform.python_version(), "system": platform.system(),
            "system_release": platform.release(), "scope": "Owned temporary ordinary files on the local Unix-style filesystem; no user files",
            "fictional_context": "Sherlock is a fictional example tester, not an observed human participant",
            "original_text": ORIGINAL.decode(), "appended_text": APPENDED.decode(),
            "replacement_text": REPLACEMENT.decode(), "events": events,
            "removed_name_open_raises_FileNotFoundError": missing_name_failed,
            "closed_descriptor_raises_EBADF": closed_handle_refused,
            "owned_directory_cleaned": True,
            "limits": "No measurement of physical erasure, disk-free accounting, snapshots, SSD/TRIM, recovery or other operating-system behavior",
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
