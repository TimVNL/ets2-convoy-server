FROM cm2network/steamcmd:steam

LABEL org.opencontainers.image.title="ETS2 Convoy Server" \
      org.opencontainers.image.description="Euro Truck Simulator 2 dedicated convoy server in Docker" \
      org.opencontainers.image.source="https://github.com/TimVNL/ets2-convoy-server" \
      org.opencontainers.image.licenses="Apache-2.0"

ARG APP_ID=1948160
ARG SAVEGAME_LOCATION="/home/steam/.local/share/Euro Truck Simulator 2/"
ARG EXECUTABLE="/app/bin/linux_x64/eurotrucks2_server"

ENV SAVEGAME_LOCATION="${SAVEGAME_LOCATION}" \
    ETS_SERVER_CONFIG_FILE_PATH="${SAVEGAME_LOCATION}server_config.sii" \
    EXECUTABLE="${EXECUTABLE}" \
    APP_ID="${APP_ID}" \
    PYTHONUNBUFFERED=1

USER root

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y \
        --no-install-recommends \
        python3 \
        libatomic1 \
        libx11-6 \
        procps \
    && python3 -c \
        'import sys; assert sys.version_info >= (3, 10), "Python 3.10+ required"' \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p "${SAVEGAME_LOCATION}" /app /default_packages /home/steam/Steam \
    && chown -R steam:steam "${SAVEGAME_LOCATION}" /app /home/steam/Steam

WORKDIR /app

# Stable, large files first: code changes below do not invalidate the
# cached package layers.
COPY ["default_packages/server_packages.dat", "/default_packages/"]
COPY ["default_packages/server_packages.sii", "/default_packages/"]

COPY ets_server_entrypoint.py /ets_server_entrypoint.py
COPY --chmod=0755 entrypoint.sh /entrypoint
COPY VERSION /version

USER steam

# Reports healthy once the dedicated server process is running. The long
# start period covers the SteamCMD download on a first start; a successful
# probe marks the container healthy immediately, so normal restarts are
# not delayed. Uses exec form (no shell wrapper) on purpose: a shell-form
# command line would contain the pattern itself, and pgrep would then
# match the wrapper instead of the server.
HEALTHCHECK --interval=30s --timeout=5s --start-period=1800s --retries=3 \
    CMD ["pgrep", "-f", "eurotrucks2_server"]

ENTRYPOINT ["/entrypoint"]
# Explicit paths: -server_cfg is the generated configuration, -server the
# packages file the entrypoint installs into SAVEGAME_LOCATION. Without
# these the server only looks in its default home directory.
CMD ["bash", "-c", "exec \"${EXECUTABLE}\" -server \"${SAVEGAME_LOCATION%/}/server_packages.dat\" -server_cfg \"${ETS_SERVER_CONFIG_FILE_PATH}\""]
