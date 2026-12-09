"""
Blockr — a small cross-platform utility that blocks websites system-wide by
redirecting them to 127.0.0.1 in the OS hosts file.

Only lines tagged with MARKER are ever touched, so anything else already
in the hosts file is left alone.

Supported platforms: Windows, macOS, Linux.
"""

import os
import sys
import platform
import subprocess
import shlex


OS_NAME = platform.system()  # "Windows", "Darwin", or "Linux"


# ---------------- ADMIN ELEVATION ----------------
# This has to happen before anything else — including the PyQt6 import —
# because we want to relaunch elevated and exit, not open a window first.
# Each OS gets its native equivalent of a "run as administrator" prompt.

def is_admin() -> bool:
    """True if the current process already has elevated privileges."""
    try:
        if OS_NAME == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        return os.geteuid() == 0
    except Exception:
        return False


def _relaunch_argv() -> list[str]:
    """The command needed to start this same program again, whether it's
    running from source (`python blockr.py`) or as a frozen build."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *sys.argv[1:]]
    return [sys.executable, os.path.abspath(__file__), *sys.argv[1:]]


def relaunch_as_admin() -> None:
    """Re-launch this same process with elevated privileges, using
    whichever mechanism the OS provides for a native permission prompt."""
    argv = _relaunch_argv()

    if OS_NAME == "Windows":
        import ctypes
        exe, *rest = argv
        params = " ".join(f'"{a}"' for a in rest)
        ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
        return

    if OS_NAME == "Darwin":
        # macOS has no "runas" equivalent. AppleScript's
        # `do shell script ... with administrator privileges` pops the
        # native password dialog and runs the command as root.
        command = " ".join(shlex.quote(a) for a in argv)
        escaped = command.replace("\\", "\\\\").replace('"', '\\"')
        subprocess.Popen(
            ["osascript", "-e", f'do shell script "{escaped}" with administrator privileges']
        )
        return

    # Linux: pkexec talks to the desktop's PolicyKit agent — the same
    # mechanism GUI package managers use — and shows a graphical prompt.
    env_forward = [
        f"{var}={os.environ[var]}"
        for var in ("DISPLAY", "XAUTHORITY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR")
        if var in os.environ
    ]
    try:
        subprocess.Popen(["pkexec", "env", *env_forward, *argv])
    except FileNotFoundError:
        print(
            "Blockr needs root privileges to edit /etc/hosts, but pkexec "
            "isn't installed. Install polkit, or run Blockr with sudo."
        )


if __name__ == "__main__" and not is_admin():
    relaunch_as_admin()
    sys.exit()


from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QMessageBox,
    QFrame,
    QGraphicsDropShadowEffect,
)
from PyQt6.QtGui import QIcon, QColor
from PyQt6.QtCore import Qt


HOSTS_PATH = (
    r"C:\Windows\System32\drivers\etc\hosts" if OS_NAME == "Windows" else "/etc/hosts"
)
REDIRECT_IP = "127.0.0.1"
MARKER = "#BLOCKR"

# Seed list used by "Restore Default Blocklist". Deduplicated on load, so
# it's safe to add to this without worrying about repeats.
DEFAULT_BLOCKS = sorted(set([
    "pornhub.com", "xvideos.com", "xnxx.com", "redtube.com", "youporn.com",
    "brazzers.com", "spankbang.com", "txxx.com", "hclips.com", "beeg.com",
    "xhamster.com", "slutload.com", "porndig.com", "motherless.com",
    "sex.com", "faketaxi.com", "erome.com", "xkeezmovies.com", "nuvid.com",
    "yespornplease.com", "xtube.com", "3movs.com", "sextvx.com", "porn.com",
    "drtuber.com", "empflix.com", "hdzog.com", "keeplinks.org",
    "lubetube.com", "mylust.com", "shooshtime.com",
]))


def resource_path(filename: str) -> str:
    """Resolve a bundled resource whether running from source or as a
    PyInstaller-frozen build."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)


# ---------------- HOSTS FILE I/O ----------------

def clean_site(raw: str) -> str | None:
    """Normalize user input down to a bare domain, e.g.
    'https://www.Example.com/path' -> 'example.com'."""
    if not raw:
        return None

    site = raw.strip().lower()
    site = site.replace("https://", "").replace("http://", "")
    site = site.replace("www.", "")
    site = site.split("/")[0]

    return site or None


def get_blocked_sites() -> list[str]:
    """Return the sorted set of bare domains currently managed by Blockr."""
    sites = set()
    try:
        with open(HOSTS_PATH, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if MARKER not in line:
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    host = parts[1].removeprefix("www.")
                    sites.add(host)
    except FileNotFoundError:
        pass

    return sorted(sites)


def add_site(site: str, already_blocked: set[str]) -> bool:
    """Append hosts entries for a domain. Returns False if it's already
    blocked (so callers can report skipped domains) rather than writing a
    duplicate line."""
    site = clean_site(site)
    if not site or site in already_blocked:
        return False

    with open(HOSTS_PATH, "a", encoding="utf-8") as f:
        f.write(f"{REDIRECT_IP} {site} {MARKER}\n")
        f.write(f"{REDIRECT_IP} www.{site} {MARKER}\n")

    already_blocked.add(site)
    return True


def remove_site(site: str) -> None:
    """Remove every Blockr-tagged line for an exact domain (and its www.
    variant) — never a substring match, so 'sex.com' can't accidentally
    also remove 'unisex.com'."""
    site = site.strip().lower()
    targets = {site, f"www.{site}"}

    with open(HOSTS_PATH, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    with open(HOSTS_PATH, "w", encoding="utf-8") as f:
        for line in lines:
            parts = line.split()
            is_match = (
                MARKER in line and len(parts) >= 2 and parts[1] in targets
            )
            if not is_match:
                f.write(line)


def batch_add(raw: str) -> tuple[int, int]:
    """Add every domain in a comma/newline separated blob.
    Returns (added_count, skipped_count)."""
    if not raw:
        return 0, 0

    already_blocked = set(get_blocked_sites())
    parts = raw.replace(",", "\n").split("\n")

    added = skipped = 0
    for part in parts:
        site = clean_site(part)
        if not site:
            continue
        if add_site(site, already_blocked):
            added += 1
        else:
            skipped += 1

    return added, skipped


def flush_dns_cache() -> None:
    """Best-effort DNS cache flush so a block/unblock takes effect
    immediately instead of waiting out a cached lookup. Never raises —
    on some Linux setups there's simply no cache to flush."""
    try:
        if OS_NAME == "Windows":
            subprocess.run(["ipconfig", "/flushdns"], capture_output=True, timeout=5)
        elif OS_NAME == "Darwin":
            subprocess.run(["dscacheutil", "-flushcache"], capture_output=True, timeout=5)
            subprocess.run(["killall", "-HUP", "mDNSResponder"], capture_output=True, timeout=5)
        else:
            subprocess.run(["resolvectl", "flush-caches"], capture_output=True, timeout=5)
    except Exception:
        pass


# ---------------- STYLE ----------------
# Warm editorial UI inspired by Blockr's focus-first landing page.
_FONT_SANS = {
    "Windows": '"Segoe UI Variable Text", "Segoe UI", Arial, sans-serif',
    "Darwin": '-apple-system, "SF Pro Text", "Helvetica Neue", Arial, sans-serif',
}.get(OS_NAME, '"Ubuntu", "Cantarell", "Noto Sans", "DejaVu Sans", sans-serif')

_FONT_MONO = {
    "Windows": 'Consolas, "Courier New", monospace',
    "Darwin": '"SF Mono", Menlo, monospace',
}.get(OS_NAME, '"Ubuntu Mono", "DejaVu Sans Mono", monospace')

STYLESHEET = f"""
QWidget {{ background: #eeede7; color: #20221e; font-family: {_FONT_SANS}; font-size: 13px; }}
QLabel#eyebrow, QLabel#muted, QLabel#count {{ color: #77796f; font-family: {_FONT_MONO}; font-size: 11px; letter-spacing: 1px; }}
QLabel#brand {{ font-size: 25px; font-weight: 800; letter-spacing: -1px; }}
QLabel#hero {{ font-size: 30px; font-weight: 800; letter-spacing: -1.5px; }}
QLabel#heroSmall {{ font-size: 14px; color: #77796f; }}
QLabel#status {{ color: #252820; font-family: {_FONT_MONO}; font-size: 12px; }}
QFrame#sidebar {{ background: #e4e3dc; border: none; }}
QFrame#panel {{ background: #f8f7f1; border: 1px solid #d9d8d0; border-radius: 14px; }}
QFrame#divider {{ background: #d8d7cf; max-height: 1px; min-height: 1px; }}
QLineEdit {{ background: #fffef9; border: 1px solid #d7d6ce; border-radius: 8px; padding: 12px; color: #20221e; }}
QLineEdit:focus {{ border: 1px solid #a7e85b; }}
QListWidget {{ background: #fffef9; border: 1px solid #d7d6ce; border-radius: 10px; padding: 6px; font-family: {_FONT_MONO}; outline: none; }}
QListWidget::item {{ padding: 10px; border-radius: 6px; color: #55574f; }}
QListWidget::item:selected {{ background: #e2f4c6; color: #20221e; }}
QPushButton {{ border-radius: 8px; padding: 11px 13px; font-weight: 600; }}
QPushButton#primary {{ background: #b5f36c; color: #20221e; border: none; }}
QPushButton#primary:hover {{ background: #a6e85a; }}
QPushButton#secondary {{ background: #f8f7f1; color: #20221e; border: 1px solid #d7d6ce; }}
QPushButton#secondary:hover {{ border-color: #999b90; }}
QPushButton#nav {{ background: transparent; color: #77796f; border: none; text-align: left; padding: 12px 14px; }}
QPushButton#nav:checked {{ background: #f8f7f1; color: #20221e; }}
QPushButton#ghost {{ background: transparent; color: #77796f; border: 1px solid #d7d6ce; }}
QMessageBox {{ background: #f8f7f1; }}
"""

# ---------------- UI ----------------
class Blockr(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blockr — Focus")
        self.resize(780, 720)
        self.setMinimumSize(640, 580)
        self.setStyleSheet(STYLESHEET)

        icon_name = {"Windows": "icon.ico", "Darwin": "icon.icns"}.get(OS_NAME, "icon.png")
        icon_path = resource_path(icon_name)
        if not os.path.exists(icon_path):
            icon_path = resource_path("icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        shell = QHBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 26, 18, 22)
        side.setSpacing(10)
        brand = QLabel("B.")
        brand.setObjectName("brand")
        side.addWidget(brand)
        eyebrow = QLabel("BLOCKR / FOCUS")
        eyebrow.setObjectName("eyebrow")
        side.addWidget(eyebrow)
        side.addSpacing(22)

        overview = QPushButton("Overview")
        overview.setObjectName("nav")
        overview.setCheckable(True)
        overview.setChecked(True)
        blocklist_nav = QPushButton("Blocklist")
        blocklist_nav.setObjectName("nav")
        blocklist_nav.setCheckable(True)
        settings_nav = QPushButton("Settings")
        settings_nav.setObjectName("nav")
        settings_nav.setCheckable(True)
        side.addWidget(overview)
        side.addWidget(blocklist_nav)
        side.addWidget(settings_nav)
        side.addStretch(1)
        side_status = QLabel("●  SYSTEM RULES\n\nHOSTS FILE")
        side_status.setObjectName("eyebrow")
        side.addWidget(side_status)
        shell.addWidget(sidebar)

        main = QVBoxLayout()
        main.setContentsMargins(28, 26, 28, 24)
        main.setSpacing(16)
        shell.addLayout(main, 1)

        header = QHBoxLayout()
        title = QLabel("YOUR FOCUS, PROTECTED")
        title.setObjectName("eyebrow")
        header.addWidget(title)
        header.addStretch(1)
        self.status_label = QLabel("LOCAL CONTROL / READY")
        self.status_label.setObjectName("status")
        header.addWidget(self.status_label)
        main.addLayout(header)

        hero_panel = QFrame()
        hero_panel.setObjectName("panel")
        hero = QVBoxLayout(hero_panel)
        hero.setContentsMargins(24, 22, 24, 22)
        hero.setSpacing(10)
        hero_kicker = QLabel("01 — DESKTOP / SYSTEM-WIDE")
        hero_kicker.setObjectName("eyebrow")
        hero.addWidget(hero_kicker)
        headline = QLabel("Stay in\nyour zone.")
        headline.setObjectName("hero")
        hero.addWidget(headline)
        description = QLabel("Block distracting domains across your computer.\nNo browser extension. No account. Just a local hosts-file rule.")
        description.setObjectName("heroSmall")
        description.setWordWrap(True)
        hero.addWidget(description)
        status_row = QHBoxLayout()
        self.protection_dot = QLabel("●")
        self.protection_dot.setStyleSheet("color:#80b83d;font-size:20px;")
        status_row.addWidget(self.protection_dot)
        self.protection_label = QLabel("SYSTEM BLOCKING / READY")
        self.protection_label.setObjectName("status")
        status_row.addWidget(self.protection_label)
        status_row.addStretch(1)
        hero.addLayout(status_row)
        main.addWidget(hero_panel)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Add domains — paste a URL, or separate sites with commas / new lines")
        self.input.returnPressed.connect(self.add_sites)
        main.addWidget(self.input)
        add_btn = QPushButton("Add to blocklist  ↗")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self.add_sites)
        main.addWidget(add_btn)

        list_header = QHBoxLayout()
        list_title = QLabel("BLOCKLIST / MANAGED HOSTS")
        list_title.setObjectName("eyebrow")
        list_header.addWidget(list_title)
        list_header.addStretch(1)
        self.count_label = QLabel()
        self.count_label.setObjectName("count")
        list_header.addWidget(self.count_label)
        main.addLayout(list_header)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.remove)
        self.list_widget.itemSelectionChanged.connect(self._sync_actions)
        main.addWidget(self.list_widget, stretch=1)

        actions = QHBoxLayout()
        self.remove_btn = QPushButton("Remove selected")
        self.remove_btn.setObjectName("secondary")
        self.remove_btn.clicked.connect(self.remove)
        actions.addWidget(self.remove_btn)
        refresh_btn = QPushButton("Refresh list")
        refresh_btn.setObjectName("secondary")
        refresh_btn.clicked.connect(self.refresh)
        actions.addWidget(refresh_btn)
        seed_btn = QPushButton("Restore defaults")
        seed_btn.setObjectName("ghost")
        seed_btn.clicked.connect(self.seed_defaults)
        actions.addWidget(seed_btn)
        main.addLayout(actions)

        overview.clicked.connect(lambda: self._nav(overview, "Overview"))
        blocklist_nav.clicked.connect(lambda: self._nav(blocklist_nav, "Blocklist"))
        settings_nav.clicked.connect(lambda: self._nav(settings_nav, "Settings"))
        self.refresh()

    def _nav(self, active, section):
        for button in self.findChildren(QPushButton, "nav"):
            button.setChecked(button is active)
        if section == "Settings":
            QMessageBox.information(self, "Blockr settings", "Blockr edits your operating system hosts file.\n\nWindows: C:\\Windows\\System32\\drivers\\etc\\hosts\nmacOS / Linux: /etc/hosts\n\nOnly entries tagged #BLOCKR are managed by the app.")
        elif section == "Blocklist":
            self.input.setFocus()
        else:
            self.list_widget.setFocus()

    def _report_error(self, err: Exception) -> None:
        if isinstance(err, PermissionError):
            QMessageBox.critical(self, "Permission denied", "Blockr couldn't write to the hosts file.\n\nMake sure it's running with administrator/root access, then try again.")
        else:
            QMessageBox.critical(self, "Something went wrong", str(err))

    def _sync_actions(self) -> None:
        item = self.list_widget.currentItem()
        selectable = bool(item) and bool(item.flags() & Qt.ItemFlag.ItemIsSelectable)
        self.remove_btn.setEnabled(selectable)

    def refresh(self) -> None:
        try:
            sites = get_blocked_sites()
        except Exception as err:
            self._report_error(err)
            return
        self.list_widget.clear()
        if sites:
            self.list_widget.addItems(sites)
        else:
            empty = QListWidgetItem("Nothing blocked yet — add a domain above")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            empty.setForeground(QColor("#77796f"))
            self.list_widget.addItem(empty)
        n = len(sites)
        self.count_label.setText(f"{n:02d} DOMAIN{'S' if n != 1 else ''}")
        self.protection_label.setText("SYSTEM BLOCKING / ACTIVE" if n else "SYSTEM BLOCKING / READY")
        self.status_label.setText(f"{n} RULE{'S' if n != 1 else ''} ACTIVE")
        self._sync_actions()

    def add_sites(self) -> None:
        raw = self.input.text()
        if not raw.strip():
            return
        try:
            added, skipped = batch_add(raw)
        except Exception as err:
            self._report_error(err)
            return
        self.input.clear()
        self.refresh()
        if added:
            flush_dns_cache()
        if added and skipped:
            self.status_label.setText(f"ADDED {added} / {skipped} ALREADY EXIST")
        elif added:
            self.status_label.setText(f"ADDED {added} DOMAIN{'S' if added != 1 else ''}")
        else:
            self.status_label.setText("ALREADY ON BLOCKLIST")

    def remove(self) -> None:
        item = self.list_widget.currentItem()
        if not item or not (item.flags() & Qt.ItemFlag.ItemIsSelectable):
            return
        site = item.text()
        try:
            remove_site(site)
        except Exception as err:
            self._report_error(err)
            return
        self.refresh()
        flush_dns_cache()
        self.status_label.setText(f"REMOVED {site}")

    def seed_defaults(self) -> None:
        reply = QMessageBox.question(self, "Restore default blocklist", f"Add {len(DEFAULT_BLOCKS)} default domains to your blocklist?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            already_blocked = set(get_blocked_sites())
            added = sum(1 for site in DEFAULT_BLOCKS if add_site(site, already_blocked))
        except Exception as err:
            self._report_error(err)
            return
        self.refresh()
        if added:
            flush_dns_cache()
        self.status_label.setText(f"RESTORED DEFAULTS / +{added}")


# ---------------- RUN ----------------
if __name__ == "__main__":
    if not is_admin():
        print("Run with administrator/root privileges.")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setApplicationName("Blockr")
    app.setOrganizationName("Joel Kajubi")
    if OS_NAME == "Linux" and hasattr(app, "setDesktopFileName"):
        # Lets Wayland/GNOME/KDE match the running window to the .desktop
        # entry's icon, instead of falling back to a generic icon.
        app.setDesktopFileName("com.joelkajubi.blockr")

    window = Blockr()
    window.show()
    sys.exit(app.exec())
