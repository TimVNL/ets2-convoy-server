import stat
import tempfile
import unittest
from pathlib import Path

from ets_server_entrypoint import atomic_write


class TestAtomicWrite(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

    def _path(self, name="config.sii") -> Path:
        return Path(self._temporary_directory.name) / name

    def test_writes_content(self):
        path = self._path()
        atomic_write(path, "SiiNunit")
        self.assertEqual(path.read_text(encoding="utf-8"), "SiiNunit")

    def test_creates_missing_parent_directories(self):
        path = Path(self._temporary_directory.name) / "nested" / "config.sii"
        atomic_write(path, "content")
        self.assertEqual(path.read_text(encoding="utf-8"), "content")

    def test_replaces_existing_file(self):
        path = self._path()
        path.write_text("old", encoding="utf-8")
        atomic_write(path, "new")
        self.assertEqual(path.read_text(encoding="utf-8"), "new")

    def test_sets_owner_only_permissions(self):
        path = self._path()
        atomic_write(path, "content")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_permissions_apply_when_replacing_existing_file(self):
        path = self._path()
        path.write_text("old", encoding="utf-8")
        path.chmod(0o644)
        atomic_write(path, "new")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_leaves_no_temporary_files_behind(self):
        path = self._path()
        atomic_write(path, "content")
        self.assertEqual(
            sorted(entry.name for entry in path.parent.iterdir()),
            [path.name],
        )


if __name__ == "__main__":
    unittest.main()
