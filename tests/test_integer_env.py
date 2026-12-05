import os
import unittest
from unittest import mock

from ets_server_entrypoint import MAX_SIGNED_32, integer_env


class TestIntegerEnv(unittest.TestCase):

    def test_unset_uses_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(integer_env("ETS_COUNT", 42), 42)

    def test_valid_values(self):
        cases = [
            ("7", 7),
            (" 7 ", 7),
            ("007", 7),
            ("0", 0),
            ("000", 0),
            ("2147483647", MAX_SIGNED_32),
        ]
        for raw, expected in cases:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"ETS_COUNT": raw}, clear=True):
                    self.assertEqual(integer_env("ETS_COUNT", 1), expected)

    def test_rejects_non_numeric(self):
        invalid = ("abc", "", "1.5", "-1", "+1", "1e3", "1 2", "one")
        for raw in invalid:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"ETS_COUNT": raw}, clear=True):
                    with self.assertRaises(ValueError):
                        integer_env("ETS_COUNT", 0)

    def test_rejects_values_above_signed_32_bit_range(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_COUNT": str(MAX_SIGNED_32 + 1)},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                integer_env("ETS_COUNT", 0)

    def test_range_check(self):
        with mock.patch.dict(os.environ, {"ETS_COUNT": "5"}, clear=True):
            with self.assertRaises(ValueError):
                integer_env("ETS_COUNT", 1, minimum=10)
            with self.assertRaises(ValueError):
                integer_env("ETS_COUNT", 1, maximum=4)
            self.assertEqual(
                integer_env("ETS_COUNT", 1, minimum=5, maximum=5),
                5,
            )


if __name__ == "__main__":
    unittest.main()
