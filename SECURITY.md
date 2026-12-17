# Security Policy

## Supported versions

Only the latest published image
(`ghcr.io/timvnl/ets2-convoy-server:latest` and the matching version
tag) receives security fixes. Older image tags are unsupported.

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://github.com/TimVNL/ets2-convoy-server/security/advisories/new):
click **Report a vulnerability** on the repository's Security tab.

**Do not open a public issue for a security problem.**

Please include:

- The image tag or commit the issue was found on.
- A description of the impact and how it could be exploited.
- Steps or configuration to reproduce, if possible.

Reports receive a response within a few days. Fix timelines depend on
the nature of the issue; upstream components (the game server itself,
the SteamCMD base image, Debian packages) are fixed by their respective
maintainers and reach this image through rebuilds.

## Automated scanning

Every published image is scanned with Trivy for fixable HIGH and
CRITICAL vulnerabilities; results are published to the repository's
[Security tab](https://github.com/TimVNL/ets2-convoy-server/security).
Findings in base-image packages are expected to appear and close as the
base image updates.

## Scope

- **In scope**: the container tooling in this repository — the
  entrypoint scripts, Dockerfile, compose files, and CI workflows.
- **Out of scope**: the Euro Truck Simulator 2 dedicated server itself,
  Steam, SteamCMD, and Debian packages — report those to their
  respective maintainers (SCS Software, Valve, Debian).
