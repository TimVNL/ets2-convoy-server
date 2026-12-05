import os
import unittest
from unittest import mock

from ets_server_entrypoint import get_app_id, get_server_branch


class TestGetAppId(unittest.TestCase):

    def test_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(get_app_id(), "1948160")

    def test_valid_value_is_normalized_to_string(self):
        with mock.patch.dict(os.environ, {"APP_ID": "2239530"}, clear=True):
            self.assertEqual(get_app_id(), "2239530")

    def test_invalid_values_raise(self):
        invalid = ("0", "abc", "-1", "1.5", "4294967296")
        for raw in invalid:
            with self.subTest(value=raw):
                with mock.patch.dict(os.environ, {"APP_ID": raw}, clear=True):
                    with self.assertRaises(ValueError):
                        get_app_id()


class TestGetServerBranch(unittest.TestCase):

    def test_default_is_public(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(get_server_branch(), "public")

    def test_empty_or_whitespace_falls_back_to_public(self):
        for raw in ("", "   "):
            with self.subTest(value=repr(raw)):
                with mock.patch.dict(
                    os.environ,
                    {"ETS_SERVER_BRANCH": raw},
                    clear=True,
                ):
                    self.assertEqual(get_server_branch(), "public")

    def test_valid_branches(self):
        valid = ("temporary_1_47", "beta-1.5", "Public", "a" * 128)
        for raw in valid:
            with self.subTest(value=raw):
                with mock.patch.dict(
                    os.environ,
                    {"ETS_SERVER_BRANCH": raw},
                    clear=True,
                ):
                    self.assertEqual(get_server_branch(), raw)

    def test_invalid_branches_raise(self):
        invalid = ("-beta", ".beta", "_beta", "beta 1", "beta!", "a" * 129)
        for raw in invalid:
            with self.subTest(value=raw):
                with mock.patch.dict(
                    os.environ,
                    {"ETS_SERVER_BRANCH": raw},
                    clear=True,
                ):
                    with self.assertRaises(ValueError):
                        get_server_branch()


if __name__ == "__main__":
    unittest.main()
