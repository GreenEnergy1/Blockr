# Blockr — Architecture and Implementation

## Overview

Blockr is a Python desktop application built with PyQt6. Its main implementation is in blockr.py; it does not currently use a separate package/module architecture.

The app edits the operating system's hosts file to redirect selected hostnames to 127.0.0.1. Since this file is protected, Blockr must run with administrator/root privileges.

## Application flow

1. Determine the host operating system.
2. Check whether the process has elevated privileges.
3. If not elevated, relaunch through the native platform privilege mechanism and exit the original process.
4. Load the PyQt6 interface.
5. Read Blockr-tagged hosts entries to populate the list.
6. Apply user actions by appending or removing Blockr-tagged entries.
7. Attempt to flush the OS DNS cache after changes.

## Platform privilege handling

The app uses a platform-specific elevation path:

- **Windows:** checks administrator status and invokes the UAC runas mechanism.
- **macOS:** checks root status and uses AppleScript's administrator-privilege shell prompt.
- **Linux:** checks effective UID and launches through pkexec, forwarding relevant graphical-session environment variables.

The elevation check runs before importing PyQt6 or creating the UI, so the unelevated process exits rather than opening a second window before the privileged relaunch.

## Hosts-file format and ownership marker

The target hosts file is selected by OS:

- Windows: C:\\Windows\\System32\\drivers\\etc\\hosts
- macOS/Linux: /etc/hosts

Blockr writes both the apex hostname and its www form, pointing to loopback and ending with #BLOCKR:

```text
127.0.0.1 example.com #BLOCKR
127.0.0.1 www.example.com #BLOCKR
```

The marker is the app's ownership boundary. Reading and removal operations filter for lines containing the marker; unmarked hosts-file lines are intended to remain outside Blockr's management.

## Domain normalization

The clean_site helper lowercases and trims input, removes http:// or https://, strips www., and discards the path after the hostname. Batch input is split on commas and newlines.

This is lightweight URL cleanup, not full URL parsing or domain validation. Unusual input, ports, IPv6 literals, or malformed hostnames may need stricter validation in a future revision.

## Add, remove, and refresh behavior

- **Add:** checks the current Blockr-managed list, then appends entries for the hostname and its www variant.
- **Batch add:** normalizes each input and tracks added versus skipped entries to avoid duplicates in the current managed set.
- **Remove:** removes exact matching Blockr-marked host entries for the selected hostname and its www form. Exact matching avoids accidental substring removal.
- **Refresh:** reads the hosts file again and rebuilds the UI list.
- **Restore defaults:** adds the built-in default domains through the same managed-entry logic.

## DNS cache flushing

The app makes a best-effort attempt to flush the system DNS cache:

- Windows: ipconfig /flushdns
- macOS: dscacheutil -flushcache and a signal to mDNSResponder
- Linux: resolvectl flush-caches

Failures are suppressed so a missing resolver cache or unavailable command does not crash the application. This means the flush is not guaranteed to succeed on every system.

## UI and styling

The UI is constructed in PyQt6 and styled with a Qt stylesheet. Font stacks and the general visual treatment vary by OS to feel more native. The palette uses a dark interface with a green accent, matching the product landing page and icon.

## Packaging

PyInstaller specs and helper scripts live under packaging/. PACKAGING.md describes building a Windows executable, macOS app/DMG, and Linux DEB/RPM packages.

PyInstaller builds must run on their target OS. Linux packages also depend on the target distribution's compatibility baseline and PolicyKit setup.

## Known limitations and areas to harden

- Domain cleanup is intentionally simple and does not fully validate hostnames.
- Hosts-file blocking covers only the entered domains and their www variants; it is not a comprehensive domain/subdomain blocking engine.
- Browser-level caches and DNS-over-HTTPS can affect observed blocking behavior.
- DNS cache flushing is best effort and resolver-specific.
- The application edits a sensitive system file. Robustness improvements could include creating a backup before writes, atomic file replacement, explicit error reporting, and tests for preservation of unrelated entries.
- No automated test suite was identified in the repository during this review.

These notes describe the implementation inspected in the repository and should be revised alongside future code changes.
