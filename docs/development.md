# Development

[Back to README](../README.md)

## Requirements

- Docker with BuildKit support.
- Docker Compose.
- Python 3.10 or newer for local execution and tests.
- Optional linting and scanning tools:
  - Hadolint
  - ShellCheck
  - Trivy

The Docker build checks that the installed Python version is at least
3.10.

## Repository Layout

```text
Dockerfile
entrypoint.sh
ets_server_entrypoint.py
VERSION
default_packages/
  server_packages.sii
  server_packages.dat
tests/
ci/
  smoke-test.sh
docs/
  configuration.md
  troubleshooting.md
  development.md
.github/
  workflows/
    publish.yml
    test.yml
README.md
```

## Build

From the repository root:

```bash
docker build --pull -t ets2-server:local .
```

Build and start through Compose:

```bash
docker compose build --pull
docker compose up -d
```

## Run Tests

```bash
python3 -m unittest discover -s tests
```

The suite covers the environment helpers, configuration generation,
existing-config validation, and atomic file writes. CI runs it on pull
requests and pushes to `master` (`.github/workflows/test.yml`), and the
publish workflow gates image builds on it.

Mock SteamCMD subprocess calls in unit tests. Do not require Steam access
or game downloads for ordinary validation tests.

## Static Checks

The `lint` job in `.github/workflows/test.yml` runs these checks on
every push and pull request. Run them locally as well (with the
corresponding tools installed):

```bash
hadolint Dockerfile
shellcheck entrypoint.sh ci/smoke-test.sh
python3 -m py_compile ets_server_entrypoint.py
```

Hadolint ignores are configured in `.hadolint.yaml`.

Scan the built image:

```bash
trivy image ets2-server:local
```

The publish workflow runs the same scan automatically (vulnerabilities
only, fixable HIGH/CRITICAL findings) and publishes the results to the
repository's Security tab.

When the pushed image digest differs from the previous one, the publish
workflow also posts a Discord announcement (optionally pinging a role)
via the `DISCORD_WEBHOOK_URL` secret; the ping target comes from the
`DISCORD_PING_ROLE_ID` variable.

Review findings rather than treating a successful scan as a guarantee
that the image is secure.

## Recommended Tests

The unit test suite in `tests/` covers the validation items below
(booleans, numerics, branches, moderator IDs, paths, atomic writes, and
existing-configuration validation). The remaining items need a
container runtime and are listed for integration testing.

### Boolean Validation

- Every accepted true and false spelling.
- Case-insensitive values.
- Surrounding whitespace.
- Empty and invalid values.

### Numeric Validation

- Player counts from 1 to 8.
- Rejection of 0 and values above 8.
- Vehicle-count boundaries.
- Dedicated and virtual port boundaries.
- Negative values.
- Decimal and scientific notation.
- Leading zeroes.
- Excessively long numeric input.

### Branch Selection

- Unset branch selects `public`.
- Empty or whitespace-only branch selects `public`.
- Valid branch names.
- Invalid characters and excessive length.
- Explicit selection of `public` in the SteamCMD command.

### Moderator IDs

- Empty list.
- Whitespace and empty entries.
- Duplicate and zero-padded IDs.
- Non-numeric IDs.
- Zero.
- Maximum unsigned 64-bit value.
- Values above the unsigned 64-bit limit.

### Paths and File Writes

- Absolute configuration paths.
- Empty and relative paths.
- Control characters.
- Config path pointing to a directory.
- Config path pointing to a symbolic link.
- Missing parent directories.
- Unwritable directories.
- Owner-only generated config permissions.
- Temporary-file cleanup after write failures.

### Startup and Updates

- Missing executable triggers installation.
- Existing executable with updates disabled skips SteamCMD.
- Validation flag is included only when enabled.
- Nonzero SteamCMD exit status stops startup.
- Missing or non-executable server binary stops startup.
- Neither package file exists.
- Exactly one package file exists.
- Both package files exist.

### Manual Configuration

- Existing player count from 1 to 8.
- Missing player-count declaration.
- Duplicate declarations.
- Invalid or out-of-range values.
- Existing configuration remains unchanged.

## Build Context

The repository includes a `.dockerignore` that keeps documentation,
tests, CI configuration, VCS metadata, and `.env` files out of the
build context. Do not exclude files copied by the Dockerfile, including
`default_packages/`.

## Base Image Maintenance

The current base uses the mutable tag:

```dockerfile
FROM cm2network/steamcmd:steam
```

For reproducible releases, pin a verified digest and automate update
proposals.

Digest pinning must be paired with regular updates. It does not prevent
vulnerabilities from accumulating.

## Security Design

Keep these properties when making changes:

- Run the server as a non-root user.
- Keep entrypoint scripts owned by root.
- Do not bake credentials into the image.
- Avoid logging secrets.
- Use argument lists rather than shell command strings in Python.
- Validate input interpreted by SteamCMD as well as shell input.
- Preserve owner-only permissions on generated configuration.
- Keep writable mounts limited to required paths.
- Keep unofficial player-limit modifications out of startup.

The current image updates game files at startup. Read-only operation
requires identifying and mounting every required writable path, or
separating installation and updates from the runtime container.

## Before Releasing

1. Run unit tests and static checks.
2. Build with an updated base image.
3. Scan the resulting image.
4. Test first installation and subsequent startup.
5. Test with a persistent save directory.
6. Verify clean shutdown under Docker.
7. Verify the 1–8 player validation.
8. Check documentation against implemented variables and defaults.
9. Tag the release with `git tag vX.Y.Z && git push origin vX.Y.Z`.
   The publish workflow derives the image version from the nearest tag
   (`git describe`), so trigger or re-run the publish workflow after
   tagging. `VERSION` in the repository is a placeholder.