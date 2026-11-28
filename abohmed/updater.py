"""التحديث التلقائي من GitHub Releases (للمتجر ولكل تطبيق).

كل تطبيق لما يفتح بيسأل GitHub عن آخر إصدار:
- إذا ما في جديد → بيكمل عادي.
- إذا في جديد → إجباري: بينزل الـ exe الجديد تبعه، بيبدّله مكان القديم، وبيعيد التشغيل.

طريقة التبديل: الويندوز بيسمح نعيد تسمية exe شغّال، فبنسمي القديم .old
وبنحط الجديد مكانه، والـ .old بينمسح أول ما يفتح التطبيق المرة الجاية.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from .config import IS_FROZEN, RELEASES_API
from .logger import log
from .tools import UA, download_file
from .version import VERSION


def ver(s: str) -> tuple:
    s = (s or "").strip().lstrip("vV")
    parts = []
    for p in s.split("."):
        num = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(num) if num else 0)
    return tuple(parts + [0] * (3 - len(parts)))


def latest() -> dict | None:
    """آخر إصدار على GitHub: {version, notes, assets: {اسم: رابط}}"""
    try:
        req = urllib.request.Request(RELEASES_API, headers={**UA, "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        log.info("release check skipped: %s", e)
        return None
    return {"version": (data.get("tag_name") or "").lstrip("vV"), "notes": data.get("body") or "",
            "assets": {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}}


def check(asset_name: str, rel: dict | None = None) -> dict | None:
    """يرجع معلومات التحديث إذا في إصدار أجدد من اللي شغّال، وإلا None."""
    rel = rel or latest()
    if not rel or ver(rel["version"]) <= ver(VERSION):
        return None
    url = rel["assets"].get(asset_name)
    if not url:
        return None
    return {"version": rel["version"], "notes": rel["notes"], "url": url}


def current_exe() -> Path:
    return Path(sys.executable).resolve()


def cleanup_old() -> None:
    if not IS_FROZEN:
        return
    old = current_exe().with_suffix(".old")
    try:
        if old.exists():
            old.unlink()
    except Exception:
        pass


def launch(exe, args=()) -> None:
    """تشغيل exe ثاني من أبوحميد (بيئة نظيفة عشان PyInstaller)."""
    env = dict(os.environ)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen([str(exe), *args], env=env, cwd=str(Path(exe).parent), close_fds=True)


def apply(info: dict, progress=None) -> None:
    """ينزل ويبدّل ويعيد التشغيل. لازم يكون التطبيق exe."""
    exe = current_exe()
    new = exe.with_suffix(".new")
    old = exe.with_suffix(".old")
    download_file(info["url"], new, progress)
    if new.stat().st_size < 1_000_000:
        raise RuntimeError("الملف اللي نزل ناقص، جرّب كمان مرة")
    if old.exists():
        old.unlink()
    os.rename(exe, old)
    try:
        os.rename(new, exe)
    except Exception:
        os.rename(old, exe)  # رجّع القديم إذا صار إشي
        raise
    try:
        (exe.parent / "version.txt").write_text(info["version"], encoding="utf-8")
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # تحديث أيقونات الويندوز
        except Exception:
            pass
    launch(exe)
    log.info("updated to %s, restarting", info["version"])
    os._exit(0)
