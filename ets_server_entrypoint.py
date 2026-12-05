#!/usr/bin/python3

import logging
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


STEAMCMD = Path("/home/steam/steamcmd/steamcmd.sh")
INSTALL_DIRECTORY = Path("/app")
DEFAULT_SAVE_DIRECTORY = (
    "/home/steam/.local/share/Euro Truck Simulator 2"
)

MAX_SIGNED_32 = (2**31) - 1
MAX_UNSIGNED_64 = (2**64) - 1

TRUE_VALUES = {"true", "yes", "on", "1"}
FALSE_VALUES = {"false", "no", "off", "0"}

BRANCH_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
NUMERIC_ID_PATTERN = re.compile(r"[0-9]+")


def getenv(key: str, default: str = "") -> str:
    """Read an environment variable, applying the default when unset."""
    return os.getenv(key, default)


def required_env(key: str) -> str:
    value = getenv(key).strip()

    if not value:
        raise ValueError(f"{key} must be set")

    return value


def contains_control_characters(value: str) -> bool:
    return any(
        ord(character) < 32 or ord(character) == 127
        for character in value
    )


def boolean_env(key: str, default: bool) -> bool:
    """Reject invalid booleans instead of treating them as false."""
    value = getenv(
        key,
        "true" if default else "false",
    ).strip().lower()

    if value in TRUE_VALUES:
        return True

    if value in FALSE_VALUES:
        return False

    raise ValueError(
        f"{key} must be one of: "
        "true, false, yes, no, on, off, 1, 0"
    )


def integer_env(
    key: str,
    default: int,
    minimum: int = 0,
    maximum: int = MAX_SIGNED_32,
) -> int:
    raw_value = getenv(key, str(default)).strip()

    if NUMERIC_ID_PATTERN.fullmatch(raw_value) is None:
        raise ValueError(
            f"{key} must be a non-negative decimal integer"
        )

    # Normalize before checking length so leading zeroes are accepted.
    normalized = raw_value.lstrip("0") or "0"

    if len(normalized) > len(str(maximum)):
        raise ValueError(f"{key} must not exceed {maximum}")

    value = int(normalized)

    if not minimum <= value <= maximum:
        raise ValueError(
            f"{key} must be between {minimum} and {maximum}"
        )

    return value


def quote_value(value: str, key: str) -> str:
    """Validate and quote an SII string value."""
    if (
        '"' in value
        or "\\" in value
        or contains_control_characters(value)
    ):
        raise ValueError(
            f"{key} cannot contain quotes, backslashes, "
            "or control characters"
        )
    return f'"{value}"'


def quoted_env(key: str, default: str = "") -> str:
    return quote_value(getenv(key, default), key)


def secret_env(key: str) -> str:
    """Resolve a secret, supporting a <KEY>_FILE indirection.

    The file variant exists so secrets can be supplied through Docker
    secrets or other mounted files instead of the container environment.
    """
    file_path = getenv(key + "_FILE").strip()
    value = getenv(key)

    if file_path and value:
        raise ValueError(f"{key} and {key}_FILE must not both be set")

    if not file_path:
        return value

    path = absolute_path(file_path, key + "_FILE")

    try:
        value = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"{key}_FILE: cannot read {file_path}: {exc}"
        ) from exc

    if not value:
        raise ValueError(f"{key}_FILE: {file_path} is empty")

    return value


def absolute_path(value: str, key: str) -> Path:
    if not value.strip():
        raise ValueError(f"{key} must not be empty")

    if contains_control_characters(value):
        raise ValueError(
            f"{key} cannot contain control characters"
        )

    path = Path(value)

    if not path.is_absolute():
        raise ValueError(f"{key} must be an absolute path")

    return path


def get_config_path() -> Path:
    save_directory = absolute_path(
        getenv("SAVEGAME_LOCATION", DEFAULT_SAVE_DIRECTORY),
        "SAVEGAME_LOCATION",
    )

    if save_directory.exists() and not save_directory.is_dir():
        raise ValueError(
            "SAVEGAME_LOCATION must point to a directory"
        )

    path = absolute_path(
        getenv(
            "ETS_SERVER_CONFIG_FILE_PATH",
            str(save_directory / "server_config.sii"),
        ),
        "ETS_SERVER_CONFIG_FILE_PATH",
    )

    if path.exists() and not path.is_file():
        raise ValueError(
            "ETS_SERVER_CONFIG_FILE_PATH must point to a file"
        )

    # Atomic replacement would replace the symlink, not its target.
    if path.is_symlink():
        raise ValueError(
            "ETS_SERVER_CONFIG_FILE_PATH must not be a symlink"
        )

    return path


def get_executable_path() -> Path:
    return absolute_path(
        required_env("EXECUTABLE"),
        "EXECUTABLE",
    )


def get_app_id() -> str:
    app_id = integer_env(
        "APP_ID",
        1948160,
        minimum=1,
        maximum=(2**32) - 1,
    )

    return str(app_id)


def get_server_branch() -> str:
    branch = getenv("ETS_SERVER_BRANCH", "public").strip() or "public"

    if BRANCH_PATTERN.fullmatch(branch) is None:
        raise ValueError(
            "ETS_SERVER_BRANCH must be 1-128 characters, "
            "start with a letter or digit, and contain only "
            "letters, digits, underscores, dots, or hyphens"
        )

    return branch


def get_version() -> str:
    try:
        with Path("/version").open(encoding="utf-8") as version_file:
            return version_file.readline().strip() or "unknown"
    except OSError:
        return "unknown"


def atomic_write(path: Path, content: str) -> None:
    """Replace the config atomically with owner-only permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        temporary_path.chmod(0o600)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def generate_moderator_list() -> list[str]:
    moderators: list[str] = []

    for entry in getenv("ETS_SERVER_MODERATORS").split(","):
        moderator = entry.strip()

        if not moderator:
            continue

        if NUMERIC_ID_PATTERN.fullmatch(moderator) is None:
            raise ValueError(
                "ETS_SERVER_MODERATORS must contain "
                "comma-separated numeric Steam IDs"
            )

        normalized = moderator.lstrip("0") or "0"

        if len(normalized) > 20:
            raise ValueError(
                "Moderator Steam IDs must fit unsigned "
                "64-bit integers"
            )

        moderator_id = int(normalized)

        if not 1 <= moderator_id <= MAX_UNSIGNED_64:
            raise ValueError(
                "Moderator Steam IDs must be positive "
                "unsigned 64-bit integers"
            )

        moderators.append(str(moderator_id))

    moderators = list(dict.fromkeys(moderators))

    lines = [f" moderator_list: {len(moderators)}"]
    lines.extend(
        f" moderator_list[{index}]: {moderator}"
        for index, moderator in enumerate(moderators)
    )

    return lines


def generate_config(max_players: int) -> str:
    fields: list[tuple[str, str | int]] = [
        (
            "lobby_name",
            quoted_env(
                "ETS_SERVER_NAME",
                "Euro Truck Simulator 2 Docker Server",
            ),
        ),
        ("description", quoted_env("ETS_SERVER_DESCRIPTION")),
        ("welcome_message", quoted_env("ETS_SERVER_WELCOME_MESSAGE")),
        ("password", quote_value(
            secret_env("ETS_SERVER_PASSWORD"),
            "ETS_SERVER_PASSWORD",
        )),
        ("max_players", max_players),
        (
            "max_vehicles_total",
            integer_env("ETS_SERVER_MAX_VEHICLES_TOTAL", 100),
        ),
        (
            "max_ai_vehicles_player",
            integer_env("ETS_SERVER_MAX_AI_VEHICLES_PLAYER", 50),
        ),
        (
            "max_ai_vehicles_player_spawn",
            integer_env(
                "ETS_SERVER_MAX_AI_VEHICLES_PLAYER_SPAWN",
                50,
            ),
        ),
        (
            "connection_virtual_port",
            integer_env(
                "ETS_SERVER_CONNECTION_VIRTUAL_PORT",
                100,
                minimum=1,
                maximum=65535,
            ),
        ),
        (
            "query_virtual_port",
            integer_env(
                "ETS_SERVER_QUERY_VIRTUAL_PORT",
                101,
                minimum=1,
                maximum=65535,
            ),
        ),
        (
            "connection_dedicated_port",
            integer_env(
                "ETS_SERVER_PORT",
                27015,
                minimum=1,
                maximum=65535,
            ),
        ),
        (
            "query_dedicated_port",
            integer_env(
                "ETS_SERVER_QUERY_PORT",
                27016,
                minimum=1,
                maximum=65535,
            ),
        ),
        ("server_logon_token", quote_value(
            secret_env("ETS_SERVER_LOGON_TOKEN"),
            "ETS_SERVER_LOGON_TOKEN",
        )),
    ]

    boolean_fields = [
        ("player_damage", "ETS_SERVER_PLAYER_DAMAGE", True),
        ("traffic", "ETS_SERVER_TRAFFIC", True),
        ("hide_in_company", "ETS_SERVER_HIDE_IN_COMPANY", False),
        ("hide_colliding", "ETS_SERVER_HIDE_COLLIDING", True),
        (
            "force_speed_limiter",
            "ETS_SERVER_FORCE_SPEEDLIMITER",
            False,
        ),
        ("mods_optioning", "ETS_SERVER_MODS_OPTIONING", False),
        (
            "service_no_collision",
            "ETS_SERVER_SERVICE_NO_COLLISION",
            False,
        ),
        ("in_menu_ghosting", "ETS_SERVER_IN_MENU_GHOSTING", False),
        ("name_tags", "ETS_SERVER_NAME_TAGS", True),
        ("friends_only", "ETS_SERVER_FRIENDS_ONLY", False),
        ("show_server", "ETS_SERVER_SHOW_SERVER", True),
    ]

    for field_name, environment_key, default in boolean_fields:
        value = boolean_env(environment_key, default)
        fields.append((field_name, str(value).lower()))

    fields.append(
        (
            "timezones",
            int(boolean_env("ETS_SERVER_TIMEZONES", False)),
        )
    )

    lines = [
        "SiiNunit",
        "{",
        "server_config : _nameless.44c.eab0 {",
    ]

    lines.extend(f" {name}: {value}" for name, value in fields)
    lines.extend(generate_moderator_list())
    lines.extend(["}", "}", ""])

    return "\n".join(lines)


def validate_existing_config(path: Path) -> None:
    """Check the player limit, not the complete SII syntax."""
    content = path.read_text(encoding="utf-8")

    declarations = re.findall(
        r"^\s*max_players\s*:(.*)$",
        content,
        flags=re.MULTILINE,
    )

    if len(declarations) != 1:
        raise ValueError(
            f"{path} must contain exactly one max_players setting"
        )

    match = re.fullmatch(
        r"\s*([0-9]+)\s*(?://.*)?",
        declarations[0],
    )

    if match is None:
        raise ValueError(
            f"max_players in {path} must be an integer from 1 to 8"
        )

    normalized = match.group(1).lstrip("0") or "0"

    if normalized not in {str(value) for value in range(1, 9)}:
        raise ValueError(
            f"max_players in {path} must be an integer from 1 to 8"
        )


def update_server(
    app_id: str,
    branch: str,
    executable: Path,
    update_requested: bool,
    validate_files: bool,
) -> None:
    if not update_requested and executable.is_file():
        logging.info("Skipping server update.")
        return

    if not STEAMCMD.is_file():
        raise FileNotFoundError(f"SteamCMD not found: {STEAMCMD}")

    logging.info("Updating Steam app %s, branch %s...", app_id, branch)

    command = [
        str(STEAMCMD),
        "+force_install_dir",
        str(INSTALL_DIRECTORY),
        "+login",
        "anonymous",
        "+app_update",
        app_id,
        "-beta",
        branch,
    ]

    if validate_files:
        command.append("validate")

    command.append("+quit")

    result = subprocess.run(command, check=False)

    if result.returncode != 0:
        logging.error(
            "SteamCMD update failed with exit code %s.",
            result.returncode,
        )
        raise SystemExit(1)

    logging.info("SteamCMD update finished.")


def verify_server_executable(executable: Path) -> None:
    if not executable.is_file():
        raise FileNotFoundError(
            f"Server executable not found: {executable}"
        )

    if not os.access(executable, os.X_OK):
        raise PermissionError(
            f"Server executable is not executable: {executable}"
        )


def main() -> None:
    logging.basicConfig(
        stream=sys.stdout,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s]: %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )

    if boolean_env("DEBUG", False):
        logging.getLogger().setLevel(logging.DEBUG)

    logging.info("Docker container version: %s", get_version())

    # Validate settings before updating or writing files.
    app_id = get_app_id()
    branch = get_server_branch()
    executable = get_executable_path()
    path = get_config_path()

    write_config = boolean_env("ETS_SERVER_WRITE_CONFIG", True)
    update_requested = boolean_env(
        "ETS_SERVER_UPDATE_ON_START",
        True,
    )
    validate_files = boolean_env(
        "ETS_SERVER_VALIDATE_ON_START",
        True,
    )

    max_players = integer_env(
        "ETS_SERVER_MAX_PLAYERS",
        8,
        minimum=1,
        maximum=8,
    )

    logging.debug("App ID: %s", app_id)
    logging.debug("Branch: %s", branch)
    logging.debug("Config path: %s", path)
    logging.debug("Generate config: %s", write_config)

    if write_config:
        config = generate_config(max_players)
        atomic_write(path, config)
        logging.info("Server configuration written to %s.", path)
    else:
        validate_existing_config(path)
        logging.info(
            "Existing player limit validated; "
            "gameplay environment settings are not applied."
        )

    update_server(
        app_id=app_id,
        branch=branch,
        executable=executable,
        update_requested=update_requested,
        validate_files=validate_files,
    )

    verify_server_executable(executable)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        logging.error("%s", exc)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)