# Blockr

**Stay in your zone.** Blockr is a desktop focus tool that blocks distracting websites across your computer by managing entries in the operating system's hosts file.

It redirects selected domains to `127.0.0.1`. Its PyQt6 interface lets you add sites, remove them, refresh the current list, or restore a built-in blocklist.

<div align="center">

[**Website**](https://blockr.joelkajubi.site/) · [**Download latest release**](https://github.com/GreenEnergy1/Blockr/releases/latest) · [**Portfolio**](https://joelkajubi.site/project.html?slug=blockr) · [**Architecture**](docs/architecture.md) · [**Packaging guide**](PACKAGING.md)

</div>

<div align="center">

[![Build and publish Blockr](https://github.com/GreenEnergy1/Blockr/actions/workflows/build-release.yml/badge.svg)](https://github.com/GreenEnergy1/Blockr/actions/workflows/build-release.yml)
[![Latest release](https://img.shields.io/github/v/release/GreenEnergy1/Blockr?display_name=tag)](https://github.com/GreenEnergy1/Blockr/releases/latest)
[![Last commit](https://img.shields.io/github/last-commit/GreenEnergy1/Blockr)](https://github.com/GreenEnergy1/Blockr/commits/master)

</div>

## At a glance

- System-level hosts-file blocking—not a browser extension
- Add a single domain or paste a batch separated by commas or new lines
- Normalize common URL input (protocol, www, and path) to a domain entry
- View Blockr-managed entries, remove selected domains, and refresh the list
- Restore the built-in starter blocklist
- Attempt an OS DNS cache flush after changes
- Request administrator/root privileges using the platform's native elevation mechanism
- Package for Windows, macOS, and Linux

## Preview

See the [Blockr website](https://blockr.joelkajubi.site/) for the product overview and download information.

## How it works

Blockr writes entries like these to the system hosts file:

```text
127.0.0.1 example.com #BLOCKR
127.0.0.1 www.example.com #BLOCKR
```

The `#BLOCKR` marker identifies lines managed by the app. Blockr uses this marker to find and remove its own entries while leaving unrelated hosts-file entries outside its management.

This is local hostname redirection, not a network firewall, DNS filtering service, or browser-only extension. It blocks the listed hostnames but does not automatically cover every subdomain, mirror, or alternate domain a site may use.

## Requirements

- Python 3.10+
- PyQt6
- Administrator/root privileges to modify the system hosts file
- Linux graphical elevation: `pkexec` and a PolicyKit authentication agent

Hosts-file locations:

| OS | Path |
| --- | --- |
| Windows | `C:\\Windows\\System32\\drivers\\etc\\hosts` |
| macOS | `/etc/hosts` |
| Linux | `/etc/hosts` |

## Run from source

### Windows (PowerShell)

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

Blockr checks for elevated privileges and relaunches through the platform privilege prompt when required.

## Build packages

| Platform | Output | Build spec |
| --- | --- | --- |
| Windows | `blockr.exe` | `packaging/windows/blockr-win.spec` |
| macOS | `Blockr.app` + versioned DMG | `packaging/mac/blockr-mac.spec` |
| Linux | `.deb` and `.rpm` | `packaging/linux/blockr-linux.spec` |

Build on the target OS; PyInstaller does not cross-compile native bundles. See [PACKAGING.md](PACKAGING.md) for complete steps, dependencies, output names, and macOS signing notes.

## GitHub Actions

The workflow in [`.github/workflows/build-release.yml`](.github/workflows/build-release.yml) builds Windows, macOS, and Linux packages in parallel when a `v*` tag is pushed. It uploads build artifacts and attaches the resulting installers to the matching GitHub Release. You can also trigger it manually from the Actions tab.

To publish a release:

1. Update the project version and release notes as appropriate.
2. Push a version tag, for example `v1.0.0`.
3. Check the workflow run and download the attached assets from the GitHub Release.

## Important notes

- Hosts-file changes affect the whole computer; DNS updates may take time.
- Blockr attempts to flush the DNS cache, but success depends on OS and resolver setup.
- Browsers may keep their own DNS cache or use DNS-over-HTTPS.
- Blocking a domain does not guarantee that all subdomains or alternate domains are blocked.
- The built-in list is a starter list, not a maintained or exhaustive catalog.
- Back up your hosts file if it contains custom entries you cannot easily recreate.

## Repository map

```text
Blockr/
├── blockr.py                  # PyQt6 app, UI, hosts logic, elevation, DNS flush
├── index.html                 # Product landing page
├── PACKAGING.md               # Native package build instructions
├── docs/
│   └── architecture.md        # Implementation notes and limitations
├── packaging/
│   ├── windows/               # Windows PyInstaller spec
│   ├── mac/                   # macOS spec and DMG script
│   └── linux/                 # Linux spec, DEB/RPM scripts, desktop entry
├── .github/workflows/
│   └── build-release.yml      # OS matrix build and tagged release
└── icon.*                     # Platform icon assets
```

## License

The repository currently has no root-level license file. Packaging documentation includes an MIT license example for a sample RPM spec, which does not itself establish the project's license. Check licensing before redistribution or reuse.

---

<p align="center"><sub>BLOCKR / FOCUS TOOL — LOCAL RULES. INTENTIONAL ATTENTION.</sub></p>
