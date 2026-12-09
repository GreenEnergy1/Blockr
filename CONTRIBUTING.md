# Contributing to Blockr

Thanks for considering a contribution. Blockr is a small desktop utility that edits the operating system hosts file, so correctness and safe handling of system configuration matter more than cleverness.

## Before you start

1. Read the [README](readme.md) and [architecture notes](docs/architecture.md).
2. Check existing issues and pull requests for related work.
3. For a substantial change, open an issue first to discuss the approach.

## Development setup

Blockr requires Python 3.10+ and PyQt6.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install PyQt6
python blockr.py
```

On Windows, activate the environment with `.venv\\Scripts\\Activate.ps1`.

The app may request administrator/root privileges when it needs to modify the hosts file. Use a test environment where possible; do not experiment on a machine whose hosts file contains important custom configuration.

## Change guidelines

- Keep the interface consistent with Blockr's restrained, focus-first visual language.
- Preserve unrelated hosts-file entries. Only manage lines marked with Blockr's `#BLOCKR` marker.
- Handle permission errors and platform differences explicitly.
- Avoid claiming that hosts-file blocking is a firewall or comprehensive DNS filter.
- Keep dependencies lean and explain why a new dependency is needed.
- Update the README or architecture documentation when behaviour or setup changes.

## Pull requests

- Keep each pull request focused.
- Explain the problem and the chosen solution.
- Include reproduction steps for bug fixes.
- Add screenshots for meaningful UI changes.
- State which operating systems you tested on. Do not claim cross-platform support based only on one platform.
- Ensure no credentials, personal information, or unrelated hosts-file contents are committed.

There is currently no established automated test suite. If you add tests, document how to run them and keep them independent of the host machine's real hosts file.
