"""إعدادات عامة: المسارات، الألوان، رابط GitHub."""
import os
import sys
from pathlib import Path

APP_NAME = "ABOHMEDAPP"
APP_TITLE = "تطبيق أبوحميد"
GITHUB_REPO = "abohmed098/ABOHMEDAPP"
GITHUB_URL = f"https://github.com/{GITHUB_REPO}"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASE_DL = f"https://github.com/{GITHUB_REPO}/releases/latest/download/"
CATALOG_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/apps.json"
HUB_EXE = "ABOHMEDAPP.exe"
SHORTCUT_SUFFIX = " - أبوحميد"

IS_WINDOWS = sys.platform == "win32"
IS_FROZEN = getattr(sys, "frozen", False)

# ألوان استديو أبوحميد
ORANGE = "#E8650F"
ORANGE_HOVER = "#C9550B"
DARK = "#141210"
PANEL = "#1C1A17"
PANEL_2 = "#26231F"
TEXT = "#F2EEE9"
MUTED = "#B5ADA4"
GREEN = "#3FB950"
YELLOW = "#E3B341"
RED = "#F85149"

FONT = "Segoe UI" if IS_WINDOWS else "DejaVu Sans"


def resource_path(rel: str) -> Path:
    """مسار ملف داخل الـ exe (assets) أو جنب الكود."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def data_dir() -> Path:
    """مجلد بيانات التطبيق: الأدوات (ffmpeg/yt-dlp) واللوقات."""
    if IS_WINDOWS:
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path.home() / ".local" / "share"
    d = root / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def apps_dir() -> Path:
    """التطبيقات اللي بتنزل من المتجر بتتثبت جنب المتجر: <مكان التثبيت>\\apps\\<id>"""
    if IS_FROZEN:
        d = Path(sys.executable).resolve().parent / "apps"
    else:
        d = data_dir() / "apps"
    d.mkdir(parents=True, exist_ok=True)
    return d


def bin_dir() -> Path:
    d = data_dir() / "bin"
    d.mkdir(parents=True, exist_ok=True)
    return d


def logs_dir() -> Path:
    d = data_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def downloads_dir() -> Path:
    """مجلد Downloads الحقيقي بالويندوز (حتى لو منقول لقرص ثاني)."""
    if IS_WINDOWS:
        try:
            import ctypes
            from ctypes import wintypes
            import uuid

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

            u = uuid.UUID("{374DE290-123F-4565-9164-39C4925E467B}")
            guid = GUID(u.fields[0], u.fields[1], u.fields[2],
                        (ctypes.c_ubyte * 8).from_buffer_copy(u.bytes[8:]))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(p)) == 0:
                path = Path(p.value)
                ctypes.windll.ole32.CoTaskMemFree(p)
                return path
        except Exception:
            pass
    return Path.home() / "Downloads"


def output_dir(sub: str) -> Path:
    """Downloads\\تطبيق أبوحميد\\<اسم الأداة>"""
    d = downloads_dir() / APP_TITLE / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


def open_folder(path) -> None:
    path = str(path)
    if IS_WINDOWS:
        os.startfile(path)  # noqa
    else:
        import subprocess
        subprocess.Popen(["xdg-open", path])
