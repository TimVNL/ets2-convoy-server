import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ets_server_entrypoint import generate_config, secret_env


class TestSecretEnv(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

    def _write(self, name: str, content: str) -> str:
        path = Path(self._temporary_directory.name) / name
        path.write_text(content, encoding="utf-8")
        return str(path)

    def test_unset_returns_empty(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(secret_env("ETS_SERVER_PASSWORD"), "")

    def test_value_without_file_variant(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD": "pw"},
            clear=True,
        ):
            self.assertEqual(secret_env("ETS_SERVER_PASSWORD"), "pw")

    def test_file_content_is_trimmed(self):
        path = self._write("password", "  secret\n")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": path},
            clear=True,
        ):
            self.assertEqual(secret_env("ETS_SERVER_PASSWORD"), "secret")

    def test_file_without_trailing_newline(self):
        path = self._write("password", "secret")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": path},
            clear=True,
        ):
            self.assertEqual(secret_env("ETS_SERVER_PASSWORD"), "secret")

    def test_variable_and_file_together_raise(self):
        path = self._write("password", "secret")
        with mock.patch.dict(
            os.environ,
            {
                "ETS_SERVER_PASSWORD": "other",
                "ETS_SERVER_PASSWORD_FILE": path,
            },
            clear=True,
        ):
            with self.assertRaises(ValueError):
                secret_env("ETS_SERVER_PASSWORD")

    def test_missing_file_raises(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": "/nonexistent/secret"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                secret_env("ETS_SERVER_PASSWORD")

    def test_whitespace_only_file_raises(self):
        path = self._write("password", "\n \n")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": path},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                secret_env("ETS_SERVER_PASSWORD")

    def test_relative_path_raises(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": "secrets/password"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                secret_env("ETS_SERVER_PASSWORD")

    def test_logon_token_uses_its_own_key(self):
        path = self._write("token", "tok\n")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_LOGON_TOKEN_FILE": path},
            clear=True,
        ):
            self.assertEqual(secret_env("ETS_SERVER_LOGON_TOKEN"), "tok")


class TestGenerateConfigSecrets(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

    def _write(self, name: str, content: str) -> str:
        path = Path(self._temporary_directory.name) / name
        path.write_text(content, encoding="utf-8")
        return str(path)

    def test_password_from_file(self):
        path = self._write("password", "secret\n")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": path},
            clear=True,
        ):
            config = generate_config(8)
        self.assertIn(' password: "secret"\n', config)

    def test_logon_token_from_file(self):
        path = self._write("token", "tok")
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_LOGON_TOKEN_FILE": path},
            clear=True,
        ):
            config = generate_config(8)
        self.assertIn(' server_logon_token: "tok"\n', config)

    def test_invalid_file_content_stops_startup(self):
        path = self._write("password", 'bad"quote')
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_PASSWORD_FILE": path},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                generate_config(8)


if __name__ == "__main__":
    unittest.main()
