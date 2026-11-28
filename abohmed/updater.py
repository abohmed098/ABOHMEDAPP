"""التحديث التلقائي من GitHub Releases.

كل ما يفتح التطبيق: بيسأل GitHub عن آخر إصدار.
- إذا ما في جديد → بيكمل عادي.
- إذا في جديد → إجباري: بينزل الـ exe الجديد، بيبدّله مكان القديم، وبيعيد التشغيل.

طريقة التبديل: الويندوز بيسمح نعيد تسمية exe شغّال، فبنسمي القديم .old
وبنحط الجديد مكانه، والـ .old بينمسح أول ما يفتح التطبيق المرة الجاية.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from .config import EXE_ASSET_NAME, IS_FROZEN, RELEASES_API
from .logger import log
from .tools import UA, download_file
from .version import VERSION


def _ver(s: str) -> tuple:
    s = s.strip().lstrip("vV")
    parts = []
    for p in s.split("."):
        num = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(num) if num else 0)
    return tuple(parts + [0] * (3 - len(parts)))


def check() -> dict | None:
    """يرجع معلومات الإصدار الجديد إذا موجود، وإلا None."""
    try:
        req = urllib.request.Request(RELEASES_API, headers={**UA, "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        log.info("update check skipped: %s", e)
        return None
    tag = data.get("tag_name", "")
    if _ver(tag) <= _ver(VERSION):
        return None
    asset = next((a for a in data.get("assets", []) if a.get("name") == EXE_ASSET_NAME), None)
    if not asset:
        return None
    return {"version": tag.lstrip("vV"), "notes": data.get("body") or "", "url": asset["browser_download_url"],
            "size": asset.get("size", 0)}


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
    env = dict(os.environ)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen([str(exe)], env=env, close_fds=True)
    log.info("updated to %s, restarting", info["version"])
    os._exit(0)
