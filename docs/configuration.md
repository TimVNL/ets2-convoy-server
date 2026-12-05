# Configuration

[Back to README](../README.md)

## Contents

- [Automatic Configuration](#automatic-configuration)
- [Manual Configuration](#manual-configuration)
- [Persistent Storage](#persistent-storage)
- [Validation Rules](#validation-rules)
- [Environment Variables](#environment-variables)
- [Custom Maps, DLC, and Mods](#custom-maps-dlc-and-mods)
- [Update Behavior](#update-behavior)
- [Health Checks](#health-checks)
- [Security Considerations](#security-considerations)

## Automatic Configuration

By default, startup generates `server_config.sii` from environment
variables.

Manual changes to this file are overwritten while
`ETS_SERVER_WRITE_CONFIG=true`.

Example:

```yaml
environment:
  ETS_SERVER_NAME: "My ETS2 Server"
  ETS_SERVER_MAX_PLAYERS: "8"
  ETS_SERVER_PASSWORD: "change-me"
```

After editing Compose settings, recreate the container:

```bash
docker compose up -d
```

A restart alone does not apply changed container environment variables.

## Manual Configuration

Disable automatic generation:

```yaml
environment:
  ETS_SERVER_WRITE_CONFIG: "false"
```

Place your configuration in the mounted save directory before startup.

The script requires exactly one recognizable `max_players` setting with
an integer value from **1 to 8**:

```text
max_players: 8
```

This is a targeted check, not a complete SII parser.

Gameplay environment variables are not applied in manual mode.
`ETS_SERVER_MAX_PLAYERS` must still contain a valid value if set.

## Persistent Storage

The default save directory is:

```text
/home/steam/.local/share/Euro Truck Simulator 2
```

Mount the whole directory. Generated configuration uses atomic file
replacement, requiring write access to the parent directory.

### Named Volume

```yaml
volumes:
  - ets2-data:/home/steam/.local/share/Euro Truck Simulator 2
```

Declare the named volume at the top level:

```yaml
volumes:
  ets2-data:
```

### Bind Mount

```yaml
volumes:
  - /opt/ets2:/home/steam/.local/share/Euro Truck Simulator 2
```

Create the host directory and assign appropriate ownership before
starting the container.

See [permission troubleshooting](troubleshooting.md#cannot-write-configuration).

### Custom Configuration Paths

`ETS_SERVER_CONFIG_FILE_PATH` controls where the Python script reads or
writes configuration. The server is launched with
`-server_cfg <configuration path>` and `-server <packages path>`, so a
custom configuration path is used by the game as well. The packages
path is derived from `SAVEGAME_LOCATION`; keep the configuration and
packages in the locations these two variables point to.

The path must:

- Be absolute.
- Be non-empty.
- Contain no ASCII control characters.
- Not point to a directory or other non-regular existing file.
- Not itself be a symbolic link.

## Validation Rules

### Booleans

Accepted values:

```text
true / false
yes / no
on / off
1 / 0
```

Values are case-insensitive, and surrounding whitespace is ignored.

Invalid values stop startup rather than silently becoming false.

### Integers

Values must contain decimal digits after whitespace trimming.

Signs, decimal points, and scientific notation are not accepted.

Each setting has its own allowed range.

### Strings

Generated SII string values cannot contain:

- Double quotes.
- Backslashes.
- ASCII control characters.

This conservative validation avoids assuming unsupported escaping
rules.

## Environment Variables

### Startup and Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `ETS_SERVER_WRITE_CONFIG` | `true` | Generate configuration from environment variables. |
| `ETS_SERVER_UPDATE_ON_START` | `true` | Run SteamCMD updates at startup. Updates also run if the executable is missing. |
| `ETS_SERVER_VALIDATE_ON_START` | `true` | Validate files when SteamCMD updates run. Does not independently trigger an update. |
| `ETS_SERVER_CONFIG_FILE_PATH` | Save directory + `/server_config.sii` | Absolute configuration path used by the Python script. |
| `ETS_SERVER_BRANCH` | `public` | Steam branch. Empty or whitespace-only values select `public`. |
| `DEBUG` | `false` | Enable debug logging. |

Branch names must:

- Be 1–128 characters long.
- Start with an ASCII letter or digit.
- Contain only ASCII letters, digits, underscores, dots, or hyphens.

Validation does not establish whether a branch exists or permits
anonymous access.

Check available branches on
[SteamDB](https://steamdb.info/app/1948160/depots).

### Server Identity and Access

| Variable | Default | Description |
| --- | --- | --- |
| `ETS_SERVER_NAME` | `Euro Truck Simulator 2 Docker Server` | Lobby name. |
| `ETS_SERVER_DESCRIPTION` | Empty | Server description. |
| `ETS_SERVER_WELCOME_MESSAGE` | Empty | Welcome message. |
| `ETS_SERVER_PASSWORD` | Empty | Password required to join. |
| `ETS_SERVER_LOGON_TOKEN` | Empty | Steam game server logon token. |
| `ETS_SERVER_MAX_PLAYERS` | `8` | Integer from 1 to 8. |
| `ETS_SERVER_MODERATORS` | Empty | Comma-separated numeric Steam IDs. |

Moderator IDs are:

- Trimmed.
- Normalized to decimal representation.
- Deduplicated while preserving order.
- Restricted to positive unsigned 64-bit integers.

Empty moderator-list entries are ignored. Numeric validation does not
verify that an account exists.

The logon token receives string validation only. Steam verifies its
validity and game association.

#### Secret Files

`ETS_SERVER_PASSWORD_FILE` and `ETS_SERVER_LOGON_TOKEN_FILE` point to a
file containing the value, so secrets can be supplied through Docker
secrets or other mounted files instead of the environment:

```yaml
services:
  ets2:
    secrets:
      - ets2-password
    environment:
      ETS_SERVER_PASSWORD_FILE: /run/secrets/ets2-password

secrets:
  ets2-password:
    file: ./ets2-password.txt
```

Rules:

- The path must be absolute.
- Surrounding whitespace is trimmed from the file content.
- An empty or whitespace-only file stops startup.
- Setting a variable and its file variant together stops startup.
- The value must pass the same validation as the variable form.

See the existing server reference for:

- [Logon tokens](../ETS_SERVER_README.md#7-server-logon-token)
- [Moderators](../ETS_SERVER_README.md#8-session-moderators)

### Vehicle Counts

| Variable | Default | SII field |
| --- | --- | --- |
| `ETS_SERVER_MAX_VEHICLES_TOTAL` | `100` | `max_vehicles_total` |
| `ETS_SERVER_MAX_AI_VEHICLES_PLAYER` | `50` | `max_ai_vehicles_player` |
| `ETS_SERVER_MAX_AI_VEHICLES_PLAYER_SPAWN` | `50` | `max_ai_vehicles_player_spawn` |

Allowed numeric range:

```text
0–2147483647
```

This is a defensive numeric ceiling, not a recommended or verified
gameplay maximum. Use sensible values compatible with your server
version and resources.

### Networking

| Variable | Default | Description |
| --- | --- | --- |
| `ETS_SERVER_CONNECTION_VIRTUAL_PORT` | `100` | Internal virtual connection port. |
| `ETS_SERVER_QUERY_VIRTUAL_PORT` | `101` | Internal virtual query port. |
| `ETS_SERVER_PORT` | `27015` | Dedicated connection port. |
| `ETS_SERVER_QUERY_PORT` | `27016` | Dedicated query port. |

The script accepts integers from `1` to `65535` for all four fields.
It does not check port availability or all game-specific restrictions.

Virtual ports are not host ports and should not be published through
Docker.

If you change dedicated ports, update the container port mappings,
firewall rules, and router forwarding as needed.

### Gameplay Options

All settings below use strict boolean validation.

The table identifies the generated SII field. Consult documentation for
your server version for exact gameplay behavior.

| Variable | Default | SII field |
| --- | --- | --- |
| `ETS_SERVER_PLAYER_DAMAGE` | `true` | `player_damage` |
| `ETS_SERVER_TRAFFIC` | `true` | `traffic` |
| `ETS_SERVER_HIDE_IN_COMPANY` | `false` | `hide_in_company` |
| `ETS_SERVER_HIDE_COLLIDING` | `true` | `hide_colliding` |
| `ETS_SERVER_FORCE_SPEEDLIMITER` | `false` | `force_speed_limiter` |
| `ETS_SERVER_MODS_OPTIONING` | `false` | `mods_optioning` |
| `ETS_SERVER_TIMEZONES` | `false` | `timezones`, written as `0` or `1` |
| `ETS_SERVER_SERVICE_NO_COLLISION` | `false` | `service_no_collision` |
| `ETS_SERVER_IN_MENU_GHOSTING` | `false` | `in_menu_ghosting` |
| `ETS_SERVER_NAME_TAGS` | `true` | `name_tags` |
| `ETS_SERVER_FRIENDS_ONLY` | `false` | `friends_only` |
| `ETS_SERVER_SHOW_SERVER` | `true` | `show_server` |

### Advanced Runtime Settings

Normally, leave these at their image defaults.

| Variable | Default | Description |
| --- | --- | --- |
| `APP_ID` | `1948160` | Positive unsigned 32-bit Steam application ID. |
| `EXECUTABLE` | `/app/bin/linux_x64/eurotrucks2_server` | Absolute server executable path. |
| `SAVEGAME_LOCATION` | `/home/steam/.local/share/Euro Truck Simulator 2/` | Absolute save-directory path. |

SteamCMD installs into `/app`.

The server is launched with `-server` (packages from
`SAVEGAME_LOCATION`) and `-server_cfg` (`ETS_SERVER_CONFIG_FILE_PATH`).
Changing `SAVEGAME_LOCATION` does not recalculate the separately defined
`ETS_SERVER_CONFIG_FILE_PATH`, so keep the two values aligned: the
configuration must exist at the `-server_cfg` path and the packages at
the `-server` path.

## Custom Maps, DLC, and Mods

Export a matching package pair from ETS2 for your desired content.

### 1. Locate the ETS2 User Directory

Typical locations:

- Windows: `%USERPROFILE%\Documents\Euro Truck Simulator 2`
- Linux: `~/.local/share/Euro Truck Simulator 2`
- macOS: `~/Library/Application Support/Euro Truck Simulator 2`

Paths can differ when Documents is redirected or a custom home
directory is configured.

### 2. Enable the Console

Close ETS2 and edit `config.cfg`:

```text
uset g_console "1"
uset g_developer "1"
```

Save the file.

### 3. Export Packages

Start ETS2 and load the profile with your desired content.

Open the developer console and run:

```text
export_server_packages
```

The console key depends on your keyboard layout.

Locate the exported files:

```text
server_packages.sii
server_packages.dat
```

### 4. Copy Both Files

Stop the server:

```bash
docker compose stop ets2
```

For the named-volume Compose setup in the README, copy the files from
your current directory:

```bash
docker compose cp \
  ./server_packages.sii \
  "ets2:/home/steam/.local/share/Euro Truck Simulator 2/server_packages.sii"

docker compose cp \
  ./server_packages.dat \
  "ets2:/home/steam/.local/share/Euro Truck Simulator 2/server_packages.dat"
```

Ensure both files remain readable by the container's `steam` user.

With a bind mount, you can instead copy them into the host's mounted
directory.

Start the server:

```bash
docker compose start ets2
```

Always use files from the same export.

Startup behavior:

- Neither file exists: install the image's default pair.
- Only one file exists: stop with an error.
- Both files exist: preserve them.

The script cannot verify that two existing files belong to the same
export.

Keep mod content compatible with the exported packages and follow the
dedicated server's requirements for installing that content.

## Update Behavior

SteamCMD runs when:

- `ETS_SERVER_UPDATE_ON_START=true`, or
- The configured executable is missing.

`ETS_SERVER_VALIDATE_ON_START` controls whether that operation includes
file validation.

The configured branch is explicitly selected, including `public`.

A nonzero SteamCMD exit status stops startup. The script then checks
that the executable exists and has execute permission.

These checks do not independently verify the installed game version.

Game files are stored in `/app`, which the default Compose example does
not persist. Recreating the container can therefore require another
download.

## Health Checks

The image defines a Docker `HEALTHCHECK` that reports healthy once the
dedicated server process is running:

```bash
docker ps
docker inspect --format '{{.State.Health.Status}}' <container>
```

The start period is generous so the SteamCMD download on a first start
does not mark the container unhealthy. A failed update exits and lets
the restart policy handle the container.

Compose services can wait for readiness with:

```yaml
depends_on:
  ets2:
    condition: service_healthy
```

The check only verifies that the server process exists. It does not
verify that the server accepts connections or answers game queries.

## Security Considerations

- Configuration contains passwords and logon tokens.
- Generated configuration uses permissions `0600`.
- Protect the save directory and backups.
- Environment variables are visible to users with sufficient Docker
  access. Secret values can be supplied through files instead
  (`ETS_SERVER_PASSWORD_FILE`, `ETS_SERVER_LOGON_TOKEN_FILE`); Docker
  secrets mounted under `/run/secrets` are the recommended source.
- Environment settings and mounted files must come from trusted
  administrators.
- Do not mount the Docker socket.
- Keep the image rebuilt and scan dependencies regularly.

A read-only root filesystem is supported through
`docker-compose.readonly.yml`, which moves every writable path to a
named volume or tmpfs. SteamCMD still runs inside the container at
startup and writes the game files into the `game-files` volume, so that
volume persists the installation across container recreations.