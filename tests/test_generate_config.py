import os
import unittest
from unittest import mock

from ets_server_entrypoint import generate_config


class TestGenerateConfig(unittest.TestCase):

    def test_defaults(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            config = generate_config(8)

        self.assertTrue(config.startswith("SiiNunit\n{\n"))
        self.assertIn(
            ' lobby_name: "Euro Truck Simulator 2 Docker Server"\n',
            config,
        )
        self.assertIn(" max_players: 8\n", config)
        self.assertIn(" max_vehicles_total: 100\n", config)
        self.assertIn(" max_ai_vehicles_player: 50\n", config)
        self.assertIn(" connection_virtual_port: 100\n", config)
        self.assertIn(" query_virtual_port: 101\n", config)
        self.assertIn(" connection_dedicated_port: 27015\n", config)
        self.assertIn(" query_dedicated_port: 27016\n", config)
        self.assertIn(" player_damage: true\n", config)
        self.assertIn(" show_server: true\n", config)
        self.assertIn(" timezones: 0\n", config)
        self.assertIn(" moderator_list: 0\n", config)
        self.assertTrue(config.endswith("}\n}\n"))

    def test_custom_values(self):
        environment = {
            "ETS_SERVER_NAME": "My Server",
            "ETS_SERVER_DESCRIPTION": "Test description",
            "ETS_SERVER_PASSWORD": "secret",
            "ETS_SERVER_PORT": "27017",
            "ETS_SERVER_QUERY_PORT": "27018",
            "ETS_SERVER_SHOW_SERVER": "false",
            "ETS_SERVER_TIMEZONES": "true",
            "ETS_SERVER_MODERATORS": "111, 222, 111, ",
        }
        with mock.patch.dict(os.environ, environment, clear=True):
            config = generate_config(4)

        self.assertIn(' lobby_name: "My Server"\n', config)
        self.assertIn(' description: "Test description"\n', config)
        self.assertIn(' password: "secret"\n', config)
        self.assertIn(" max_players: 4\n", config)
        self.assertIn(" connection_dedicated_port: 27017\n", config)
        self.assertIn(" query_dedicated_port: 27018\n", config)
        self.assertIn(" show_server: false\n", config)
        self.assertIn(" timezones: 1\n", config)

        # Duplicates and empty entries are dropped, order is preserved.
        self.assertIn(" moderator_list: 2\n", config)
        self.assertIn(" moderator_list[0]: 111\n", config)
        self.assertIn(" moderator_list[1]: 222\n", config)
        self.assertNotIn("moderator_list[2]", config)

    def test_invalid_string_value_stops_startup(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_NAME": 'bad"name'},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                generate_config(8)

    def test_invalid_boolean_stops_startup(self):
        with mock.patch.dict(
            os.environ,
            {"ETS_SERVER_TRAFFIC": "maybe"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                generate_config(8)

    def test_invalid_moderator_ids_stop_startup(self):
        invalid = ("abc", "0", "18446744073709551616")
        for raw in invalid:
            with self.subTest(value=raw):
                with mock.patch.dict(
                    os.environ,
                    {"ETS_SERVER_MODERATORS": raw},
                    clear=True,
                ):
                    with self.assertRaises(ValueError):
                        generate_config(8)


if __name__ == "__main__":
    unittest.main()
