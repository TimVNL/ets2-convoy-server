import os
import unittest
from unittest import mock

from ets_server_entrypoint import quoted_env


class TestQuotedEnv(unittest.TestCase):

    def test_unset_returns_empty_quoted_string(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(quoted_env("ETS_TEXT"), '""')

    def test_default_used_when_unset(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(quoted_env("ETS_TEXT", "fallback"), '"fallback"')

    def test_value_is_quoted(self):
        with mock.patch.dict(os.environ, {"ETS_TEXT": "My Server"}, clear=True):
            self.assertEqual(quoted_env("ETS_TEXT"), '"My Server"')

    def test_rejects_quotes_backslashes_and_control_characters(self):
        invalid = ('a"b', "a\\b", "a\nb", "a\tb", "a\x7fb")
        for raw in invalid:
            with self.subTest(value=repr(raw)):
                with mock.patch.dict(os.environ, {"ETS_TEXT": raw}, clear=True):
                    with self.assertRaises(ValueError):
                        quoted_env("ETS_TEXT")


if __name__ == "__main__":
    unittest.main()
