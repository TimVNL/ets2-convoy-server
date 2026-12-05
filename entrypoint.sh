#!/bin/sh

set -eu

: "${SAVEGAME_LOCATION:?SAVEGAME_LOCATION must be set}"

if [ "$#" -eq 0 ]; then
    echo "[ERROR]: No server command provided." >&2
    exit 1
fi

mkdir -p "${SAVEGAME_LOCATION}"

packages_sii="${SAVEGAME_LOCATION%/}/server_packages.sii"
packages_dat="${SAVEGAME_LOCATION%/}/server_packages.dat"

# Package files must come from the same game export.
# Seed defaults only when neither file exists.
if [ ! -e "${packages_sii}" ] && [ ! -e "${packages_dat}" ]; then
    echo "[INFO]: Installing default server packages..."

    cp /default_packages/server_packages.sii "${packages_sii}"
    cp /default_packages/server_packages.dat "${packages_dat}"
elif [ ! -f "${packages_sii}" ] || [ ! -f "${packages_dat}" ]; then
    echo "[ERROR]: Missing or invalid server package file." >&2
    echo "[ERROR]: Supply both files from the same game export:" >&2
    echo "[ERROR]: ${packages_sii}" >&2
    echo "[ERROR]: ${packages_dat}" >&2
    exit 1
fi

echo "[INFO]: Preparing server..."
/usr/bin/python3 /ets_server_entrypoint.py

echo "[INFO]: Starting server..."
exec "$@"