# Troubleshooting

[Back to README](../README.md)

## Contents

- [Check the Logs](#check-the-logs)
- [Invalid Environment Variable](#invalid-environment-variable)
- [Cannot Write Configuration](#cannot-write-configuration)
- [Missing Server Package File](#missing-server-package-file)
- [SteamCMD Update Failed](#steamcmd-update-failed)
- [Server Is Not Visible or Cannot Be Joined](#server-is-not-visible-or-cannot-be-joined)
- [Login Error 15](#login-error-15)
- [Login Error 106](#login-error-106)
- [Configuration Changes Are Not Applied](#configuration-changes-are-not-applied)
- [Previously Enabled Player-Limit Workaround](#previously-enabled-player-limit-workaround)
- [Reporting a Problem](#reporting-a-problem)

## Check the Logs

View recent logs:

```bash
docker compose logs --tail=100 ets2
```

Follow startup:

```bash
docker compose logs -f ets2
```

Check container status:

```bash
docker compose ps -a
```

The image ships a healthcheck: `(healthy)` means the server process is
running, `(starting)` means startup (including a possible SteamCMD
update) is still in progress.

## Invalid Environment Variable

Startup stops when an active setting fails validation.

Examples:

```text
DEBUG=maybe
ETS_SERVER_MAX_PLAYERS=16
ETS_SERVER_PORT=-1
ETS_SERVER_BRANCH=branch name with spaces
```

Accepted boolean values:

```text
true / false
yes / no
on / off
1 / 0
```

Player counts must be integers from **1 to 8**.

After correcting Compose environment variables, recreate the container:

```bash
docker compose up -d
```

See [validation rules](configuration.md#validation-rules).

## Cannot Write Configuration

The save directory must be writable by the container's non-root
`steam` user.

Determine the image's numeric UID and GID:

```bash
docker run --rm \
  --entrypoint id \
  ets2-server:local steam
```

For a bind mount, assign ownership of the intended host directory to
those numeric IDs.

Do not assume the IDs are always `1000:1000`, and do not recursively
change ownership of unrelated host directories.

Also check:

- The mount is writable.
- The parent directory permits file creation and replacement.
- The filesystem has free space and inodes.
- You mounted the directory, not just `server_config.sii`.
- `ETS_SERVER_CONFIG_FILE_PATH` is absolute.
- The config path is not a symbolic link.
- Host security policy, such as SELinux, permits access.

Generated configuration uses atomic replacement. Individual file bind
mounts are incompatible with that approach.

Do not use `chmod 777` as a blanket permissions fix.

## Missing Server Package File

Both files are required:

```text
server_packages.sii
server_packages.dat
```

If only one exists, startup stops.

Supply both files from the same game export. Do not combine one custom
file with one default file.

See [custom packages](configuration.md#custom-maps-dlc-and-mods).

## SteamCMD Update Failed

Check the SteamCMD output immediately before the failure message.

Possible causes include:

- Steam service or network availability.
- DNS resolution.
- Insufficient disk space.
- Unwritable installation paths.
- An unavailable branch.
- A branch that requires credentials or a beta password.

The current entrypoint uses anonymous Steam login and does not implement
beta-password configuration.

Return to the public branch with:

```yaml
environment:
  ETS_SERVER_BRANCH: "public"
```

Then recreate the container:

```bash
docker compose up -d
```

Avoid disabling updates merely to hide a failed or incomplete first
installation.

## Server Is Not Visible or Cannot Be Joined

Check:

1. The server completed startup successfully.
2. Client and server versions are compatible.
3. Dedicated connection and query ports match your configuration.
4. Docker publishes the required ports.
5. Host and upstream firewalls permit the traffic.
6. Router forwarding targets the correct host.
7. Custom packages and mod content are compatible.
8. Any configured logon token is valid.

Virtual ports are internal values, not host ports to forward.

For host networking, Docker port publishing is not used; configure the
host firewall and router directly.

No client-side player-limit modifications are required for the standard
eight-player configuration.

## Login Error 15

This can indicate that the game server token is associated with the
wrong game.

Check the token's game association and the surrounding server logs.

See [token setup](../ETS_SERVER_README.md#7-server-logon-token).

## Login Error 106

This can indicate an invalid or expired game server logon token.

Check the token on Steam's
[game server account management page](https://steamcommunity.com/dev/managegameservers).

Replace the token if necessary, update your configuration, and recreate
the container.

## Configuration Changes Are Not Applied

### Compose Environment Changes

A restart does not replace the container's environment.

Use:

```bash
docker compose up -d
```

### Manual Config Changes Disappear

Automatic configuration generation is enabled by default.

Disable it to preserve a manually managed file:

```yaml
environment:
  ETS_SERVER_WRITE_CONFIG: "false"
```

### Environment Values Do Not Change Gameplay Settings

When `ETS_SERVER_WRITE_CONFIG=false`, gameplay environment variables are
not written to the config.

Edit the existing config or re-enable generation.

### Custom Config Path Is Ignored by the Game

`ETS_SERVER_CONFIG_FILE_PATH` only controls the Python script's file
location.

The game must separately be configured to load that location. Prefer
the default path unless your launch configuration supports an
alternative.

## Previously Enabled Player-Limit Workaround

This version no longer modifies `config_ds.cfg` or enables sessions
above eight players.

If an earlier version applied the workaround:

1. Stop the server.
2. Restore owner write permission on `config_ds.cfg`.
3. Reset the existing setting:

   ```text
   uset g_max_convoy_size "8"
   ```

4. Ensure `server_config.sii` specifies `max_players` from 1 to 8.
5. Start the server again.

Perform file changes through the mounted directory or a maintenance
container using the same volume.

Do not delete your persistent volume merely to remove the workaround.

## Reporting a Problem

Include:

- Relevant logs.
- Docker and Compose versions.
- Host operating system and architecture.
- The image version or source commit.
- A sanitized Compose file.
- Whether the problem occurs with default packages.
- Whether configuration is generated or manually managed.

Remove passwords, logon tokens, and other sensitive values before
sharing logs or configuration.