# Blockr

**Blockr is a desktop focus tool that blocks distracting websites across your computer by managing entries in the operating system's hosts file.**

Instead of running a browser extension, Blockr redirects selected domains to the local loopback address 127.0.0.1. Its small PyQt6 interface lets you add sites, remove them, refresh the current list, or restore a built-in blocklist.

- Website: https://blockr.joelkajubi.site/
- Portfolio project: https://joelkajubi.site/project.html?slug=blockr
- Repository: https://github.com/GreenEnergy1/Blockr

## Features

- Block one domain or paste a batch of domains separated by commas or new lines.
- Normalize common URL input (protocol, www, and path) to a domain entry.
- View Blockr-managed entries and remove a selected domain.
- Restore the built-in default blocklist.
- Refresh the displayed list from the system hosts file.
- Flush the OS DNS cache after changes when a supported cache-flush command is available.
- Request administrator/root privileges through the platform's native elevation mechanism.
- Build distributable packages for Windows, macOS, and Linux.

## How blocking works

Blockr writes entries like these to the system hosts file:

```text
127.0.0.1 example.com #BLOCKR
127.0.0.1 www.example.com #BLOCKR
```

The #BLOCKR marker identifies entries that belong to the app. Blockr only lists, removes, and manages lines carrying that marker; it is designed to leave unrelated hosts-file entries untouched.

This is system-wide hosts-file blocking, not a network firewall, DNS filtering service, or browser-only extension. It can block the listed hostnames, but it does not automatically cover every subdomain or alternate domain a site may use.

## Requirements

- Python 3.10 or newer
- PyQt6
- Administrator/root privileges to modify the system hosts file
- On Linux, pkexec and a PolicyKit authentication agent for the graphical elevation flow

Hosts file locations:

| Platform | File |
| --- | --- |
| Windows | C:\\Windows\\System32\\drivers\\etc\\hosts |
| macOS | /etc/hosts |
| Linux | /etc/hosts |

## Run from source

### Windows

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install PyQt6
python blockr.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install PyQt6
python3 blockr.py
```

Blockr checks whether it is running with elevated privileges and relaunches itself through the platform's privilege prompt when needed.

## Build installers

Detailed platform-specific packaging instructions, dependencies, outputs, and signing notes are in [PACKAGING.md](PACKAGING.md).

| Platform | Package |
| --- | --- |
| Windows | .exe |
| macOS | .dmg containing the app bundle |
| Linux | .deb and .rpm |

Build each package on its target operating system. PyInstaller does not cross-compile these native bundles.

## Important notes

- Hosts-file changes affect the whole computer and may take a moment to become visible. Blockr attempts to flush the DNS cache, but behavior depends on the OS and resolver setup.
- A browser may retain its own DNS cache or use DNS-over-HTTPS; restarting the browser or adjusting its DNS settings may be necessary.
- Blocking a domain does not guarantee that all related subdomains, mirrors, or alternate domains are blocked.
- The built-in blocklist is a starter list, not a maintained or exhaustive catalog.
- Back up your hosts file if it contains custom entries you cannot easily recreate.

## Project structure

- blockr.py — PyQt6 desktop app, privilege elevation, hosts-file operations, DNS cache flush, and UI.
- index.html — product landing page.
- PACKAGING.md — native package build instructions.
- packaging/ — platform-specific PyInstaller specs, scripts, and desktop integration assets.
- icon.* — application icon assets and formats.

## License

The repository currently includes packaging documentation that references MIT for a sample RPM build, but no root-level license file was found during documentation review. Check the repository's licensing status before redistributing or incorporating Blockr into another project.
