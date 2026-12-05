import os
import unittest
from unittest import mock

from ets_server_entrypoint import boolean_env


class TestBooleanEnv(unittest.TestCase):

    def test_truthy_values(self):
        truthy = ("true", "TRUE", " True ", "yes", "YES", "on", "ON", "1")
        for raw in truthy:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"ETS_FLAG": raw}, clear=True):
                    self.assertTrue(boolean_env("ETS_FLAG", False))

    def test_falsy_values(self):
        falsy = ("false", "FALSE", " False ", "no", "NO", "off", "OFF", "0")
        for raw in falsy:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"ETS_FLAG": raw}, clear=True):
                    self.assertFalse(boolean_env("ETS_FLAG", True))

    def test_unset_uses_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(boolean_env("ETS_FLAG", True))
            self.assertFalse(boolean_env("ETS_FLAG", False))

    def test_invalid_value_raises(self):
        invalid = ("random", "2", "enabled", "ja", "wahr", "maybe")
        for raw in invalid:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"ETS_FLAG": raw}, clear=True):
                    with self.assertRaises(ValueError):
                        boolean_env("ETS_FLAG", False)

    def test_error_message_lists_accepted_values(self):
        with mock.patch.dict(os.environ, {"ETS_FLAG": "maybe"}, clear=True):
            with self.assertRaisesRegex(
                ValueError,
                "true, false, yes, no, on, off, 1, 0",
            ):
                boolean_env("ETS_FLAG", False)


if __name__ == "__main__":
    unittest.main()
