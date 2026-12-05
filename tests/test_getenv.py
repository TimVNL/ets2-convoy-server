import os
import unittest
from unittest import mock

from ets_server_entrypoint import getenv


class TestGetenv(unittest.TestCase):

    def test_returns_set_value(self):
        with mock.patch.dict(os.environ, {"TEST_VAR": "ABC"}):
            self.assertEqual(getenv("TEST_VAR"), "ABC")
            self.assertEqual(getenv("TEST_VAR", "fallback"), "ABC")

    def test_undefined_returns_empty_string(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                getenv("UNDEFINED_VARIABLE_DOES_NOT_EXIST_1239u5qpof"),
                "",
            )
            self.assertEqual(
                getenv("UNDEFINED_VARIABLE_DOES_NOT_EXIST_1239u5qpof", "abc"),
                "abc",
            )

    def test_no_ats_fallback(self):
        # ATS_* variables are not read; this image is ETS2-only.
        with mock.patch.dict(os.environ, {"ATS_TEST": "ats"}, clear=True):
            self.assertEqual(getenv("ETS_TEST"), "")
            self.assertEqual(getenv("TEST"), "")


if __name__ == "__main__":
    unittest.main()
