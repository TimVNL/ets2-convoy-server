import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ets_server_entrypoint import get_config_path


class TestGetConfigPath(unittest.TestCase):

    def test_default_path(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                get_config_path(),
                Path(
                    "/home/steam/.local/share/"
                    "Euro Truck Simulator 2/server_config.sii"
                ),
            )

    def test_custom_absolute_path(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_CONFIG_FILE_PATH": "/etc/ets2/server_config.sii"},
            clear=True,
        ):
            self.assertEqual(
                get_config_path(),
                Path("/etc/ets2/server_config.sii"),
            )

    def test_rejects_relative_save_location(self):
        with mock.patch.dict(
            os.environ,
            {"SAVEGAME_LOCATION": "relative/path"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                get_config_path()

    def test_rejects_relative_config_path(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_CONFIG_FILE_PATH": "config.sii"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                get_config_path()

    def test_rejects_empty_config_path(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_CONFIG_FILE_PATH": "   "},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                get_config_path()

    def test_rejects_symlinked_config_path(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "config.sii"
            target.touch()
            link = Path(directory) / "link.sii"
            link.symlink_to(target)

            with mock.patch.dict(
                os.environ,
                {"ETS_SERVER_CONFIG_FILE_PATH": str(link)},
                clear=True,
            ):
                with self.assertRaises(ValueError):
                    get_config_path()


if __name__ == "__main__":
    unittest.main()
