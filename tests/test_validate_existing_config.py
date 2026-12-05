import tempfile
import unittest
from pathlib import Path

from ets_server_entrypoint import validate_existing_config


class TestValidateExistingConfig(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

    def _write_config(self, content: str) -> Path:
        path = Path(self._temporary_directory.name) / "server_config.sii"
        path.write_text(content, encoding="utf-8")
        return path

    def test_accepts_player_limits_from_1_to_8(self):
        for limit in range(1, 9):
            with self.subTest(limit=limit):
                path = self._write_config(f"max_players: {limit}\n")
                validate_existing_config(path)

    def test_accepts_comment_after_value(self):
        path = self._write_config("max_players: 6 // six players\n")
        validate_existing_config(path)

    def test_accepts_leading_zeroes(self):
        path = self._write_config("max_players: 08\n")
        validate_existing_config(path)

    def test_rejects_out_of_range_values(self):
        for content in ("max_players: 0\n", "max_players: 9\n", "max_players: 100\n"):
            with self.subTest(content=content):
                with self.assertRaises(ValueError):
                    validate_existing_config(self._write_config(content))

    def test_rejects_non_numeric_value(self):
        with self.assertRaises(ValueError):
            validate_existing_config(self._write_config("max_players: abc\n"))

    def test_rejects_missing_value(self):
        with self.assertRaises(ValueError):
            validate_existing_config(self._write_config("max_players:\n"))

    def test_rejects_duplicate_declarations(self):
        content = "max_players: 4\nmax_players: 5\n"
        with self.assertRaises(ValueError):
            validate_existing_config(self._write_config(content))

    def test_rejects_missing_declaration(self):
        with self.assertRaises(ValueError):
            validate_existing_config(self._write_config('lobby_name: "x"\n'))

    def test_missing_file_raises(self):
        path = Path(self._temporary_directory.name) / "missing.sii"
        with self.assertRaises(FileNotFoundError):
            validate_existing_config(path)


if __name__ == "__main__":
    unittest.main()
