# ETS2 Convoy Multiplayer Dedicated Server

Run a Euro Truck Simulator 2 dedicated server in Docker with automatic
configuration, SteamCMD updates, and persistent server data.

This project is derived from
[LsHallo/ets2-dedicated-convoy-server](https://github.com/LsHallo/ets2-dedicated-convoy-server),
based on upstream commit
[`339c879`](https://github.com/LsHallo/ets2-dedicated-convoy-server/commit/339c879).

It is maintained independently in a separate repository. Thanks to
LsHallo and the original contributors for building the foundation of
this project.

This version focuses on stricter input validation, container security,
clearer documentation, and sessions limited to **1–8 players**.
Unofficial player-limit workarounds have been removed.

## Documentation

- [Configuration](docs/configuration.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Development](docs/development.md)

## Requirements

- Docker Engine and the Docker Compose plugin.
- A host compatible with the Linux x86-64 server executable.
- Internet access for SteamCMD and Steam services.
- Writable storage for server data.
- Access to ETS2 to export packages for custom maps, DLC, or mods.

## Quick Start

Run the published image from GitHub Container Registry — no build step
required. Note that the original upstream image
(`lshallo/ets2-convoy-server`) does not include this repository's
changes.

### 1. Create the Compose File

Create `docker-compose.yml` in any directory (the repository ships an
identical file, plus `docker-compose.dev.yml` for building locally and
`docker-compose.readonly.yml` for a read-only root filesystem):

```yaml
services:
  ets2:
    image: ghcr.io/timvnl/ets2-convoy-server:latest
    # For reproducible updates, pin a version instead of latest:
    # image: ghcr.io/timvnl/ets2-convoy-server:v1.2.3

    # The image ships a HEALTHCHECK (checks the server process), so
    # `docker compose ps` shows health status, and other services can
    # wait for readiness with depends_on: condition: service_healthy.

    init: true
    restart: unless-stopped
    stop_grace_period: 60s

    cap_drop:
      - ALL

    security_opt:
      - no-new-privileges:true

    ports:
      - "27015:27015/tcp"
      - "27015:27015/udp"
      - "27016:27016/tcp"
      - "27016:27016/udp"

    # Host networking instead of port mapping makes the server appear in
    # the in-game server list. With port mapping the server does not show
    # up there, but you can still join via the direct join token that is
    # displayed in the logs on startup.
    #network_mode: host

    volumes:
      # Save data, server config, server packages, and banlist.
      - ets2-data:/home/steam/.local/share/Euro Truck Simulator 2

      # Server files (installed by SteamCMD at startup).
      # Only mount if you know what you are doing. Can lead to
      # permissions issues.
      #- /opt/ets2-server/game-data:/app

    environment:
      ETS_SERVER_UPDATE_ON_START: "true"
      ETS_SERVER_NAME: "My Server"
      ETS_SERVER_DESCRIPTION: "My server description"
      ETS_SERVER_WELCOME_MESSAGE: "Welcome to my server!"
      ETS_SERVER_PASSWORD: "abc123"
      ETS_SERVER_MAX_PLAYERS: "8"
      ETS_SERVER_PORT: "27015"
      ETS_SERVER_QUERY_PORT: "27016"
      # Keeps a stable entry in the server list; see docs/configuration.md
      #ETS_SERVER_LOGON_TOKEN: "your-token-here"
      # More variables: docs/configuration.md

    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"

volumes:
  ets2-data:
```

The example publishes both TCP and UDP for the configured ports.
Restrict exposure to the protocols and sources required by your
deployment.

Configure your host firewall and router as needed.

### 2. Start

```bash
docker compose up -d
```

Compose pulls the image on the first start. Downloading the game server
files via SteamCMD can take some time.

### 3. Check the Logs and Status

```bash
docker compose logs -f ets2
```

Check the server status:

```bash
docker compose ps
```

The image ships a healthcheck, so the status shows `(healthy)` once the
server process is running.

## Basic Commands

Stop the server:

```bash
docker compose stop
```

Start an existing container:

```bash
docker compose start
```

Restart the server:

```bash
docker compose restart ets2
```

Apply Compose configuration changes:

```bash
docker compose up -d
```

Remove the container and Compose network:

```bash
docker compose down
```

Named volumes remain unless explicitly removed. Do not use
`docker compose down -v` unless you intend to delete persistent data.

## Important Configuration Notes

- Player counts must be between **1 and 8**.
- Configuration is regenerated on each start by default.
- Manual edits to `server_config.sii` are overwritten unless
  `ETS_SERVER_WRITE_CONFIG=false`.
- Mount the entire save directory, not `server_config.sii` individually.
- The server runs as the non-root `steam` user.
- Bind-mounted directories must be writable by that user's UID and GID.
- Passwords and logon tokens are stored in the generated configuration.
  Protect your data volume and backups.

See [Configuration](docs/configuration.md) for all settings, manual
configuration, and custom packages.

## Updates

### Container Image

Pull the new image and recreate the container:

```bash
docker compose pull
docker compose up -d
```

Building the image locally is a development task — see
[Development](docs/development.md) and `docker-compose.dev.yml`.

### Game Server

With `ETS_SERVER_UPDATE_ON_START=true`, SteamCMD runs during startup.

Trigger a startup update with:

```bash
docker compose restart ets2
```

If you changed environment variables in Compose, use
`docker compose up -d` instead so the container is recreated.

The default Compose setup does not persist `/app`. Recreating the
container can therefore require another game server download.

## Security

The Compose example:

- Uses the image's non-root user.
- Drops Linux capabilities.
- Enables `no-new-privileges`.
- Rotates container logs.
- Gives the server time to shut down.

Generated configuration has owner-only permissions. Environment
variables remain visible to users with sufficient Docker access; the
`_FILE` secret-file variants in
[Configuration](docs/configuration.md#secret-files) avoid that for
passwords and logon tokens.

The publish workflow scans the built image with Trivy (fixable
HIGH/CRITICAL vulnerabilities) and publishes findings to the
repository's Security tab.

Do not mount the Docker socket into the container.

See [Security Considerations](docs/configuration.md#security-considerations)
for additional details.

## Changes from Upstream

This version modifies the original implementation to provide:

- Strict validation of boolean and numeric environment variables.
- A player-count range of **1–8**, without unofficial workarounds.
- Validation of branch names, moderator IDs, and configuration paths.
- Correct handling of SteamCMD exit codes.
- Atomic configuration writes with owner-only permissions.
- Checks for incomplete server package pairs.
- A built-in Docker healthcheck reporting the server process state.
- Improved Docker package cleanup and installation-directory ownership.
- Separate configuration, troubleshooting, and development documentation.

## Credits

This project is derived from
[LsHallo/ets2-dedicated-convoy-server](https://github.com/LsHallo/ets2-dedicated-convoy-server),
based on upstream commit
[`339c879`](https://github.com/LsHallo/ets2-dedicated-convoy-server/commit/339c879).

Credit for the original implementation belongs to LsHallo and the
[upstream contributors](https://github.com/LsHallo/ets2-dedicated-convoy-server/graphs/contributors).

This repository is maintained independently. Please report issues
specific to this version in this repository rather than upstream.

Euro Truck Simulator 2 is developed by SCS Software. This project is
not affiliated with or endorsed by SCS Software.

## License

The container tooling in this repository is licensed under the
[Apache License, Version 2.0](LICENSE).

Original copyright and attribution notices are retained. See source
file notices and any accompanying `NOTICE` file for attribution details.

SteamCMD, Euro Truck Simulator 2 server files, container dependencies,
and third-party content are subject to their respective licenses.
The Apache 2.0 license does not grant additional rights to those
components.