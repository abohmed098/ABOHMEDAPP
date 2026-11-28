"""متجر تطبيقات أبوحميد — الصفحة الرئيسية اللي بتنفتح بعد التثبيت.

كل تطبيق إله كرت: تثبيت ← (فتح / إزالة).
قائمة التطبيقات بتنقرا من apps.json على GitHub، فأي تطبيق جديد بيطلع لحاله.
"""
import json
import shutil
import urllib.request
from pathlib import Path

import customtkinter as ctk

from . import config as C
from . import tools, updater
from .logger import log
from .programs import catalog as bundled_catalog
from .shell import AppWindow, run
from .ui import bg, button, label, progress, ui

PS_SHORTCUT = r"""
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:AH_LNK)
$s.TargetPath = $env:AH_TARGET
$s.WorkingDirectory = Split-Path $env:AH_TARGET
$s.IconLocation = $env:AH_TARGET + ',0'
$s.Description = $env:AH_DESC
$s.Save()
"""


def _ps(script, env) -> str:
    """تشغيل PowerShell بأمان (EncodedCommand = بدون مشاكل عربي أو علامات تنصيص)."""
    if not C.IS_WINDOWS:
        return ""
    import base64
    import os
    import subprocess
    e = dict(os.environ)
    e.update(env)
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-EncodedCommand", enc], env=e, creationflags=tools.NO_WINDOW,
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=40)
    out = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
    if r.returncode != 0 or out:
        log.warning("powershell rc=%s: %s", r.returncode, out[:500])
    return out


def make_shortcut(lnk: Path, target: Path, desc="") -> bool:
    try:
        _ps(PS_SHORTCUT, {"AH_LNK": str(lnk), "AH_TARGET": str(target), "AH_DESC": desc})
    except Exception as e:
        log.warning("powershell shortcut failed: %s", e)
    ok = lnk.exists()
    if not ok and C.IS_WINDOWS:
        # بديل بدون PowerShell: اختصار .url بأيقونة التطبيق
        try:
            url = lnk.with_suffix(".url")
            url.write_text("[InternetShortcut]\r\nURL=" + target.as_uri() + "\r\nIconFile=" + str(target) +
                           "\r\nIconIndex=0\r\n", encoding="utf-8")
            ok = url.exists()
        except Exception as e:
            log.warning("url shortcut failed: %s", e)
    log.info("shortcut %s -> %s", lnk, ok)
    return ok


def refresh_icon_cache():
    """يخلّي الويندوز يعيد رسم الأيقونات (بدل ما يضل عارض القديمة)."""
    if not C.IS_WINDOWS:
        return
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)  # SHCNE_ASSOCCHANGED
    except Exception as e:
        log.warning("icon cache refresh failed: %s", e)


def shortcut_exists(lnk: Path) -> bool:
    return lnk.exists() or lnk.with_suffix(".url").exists()


def icon_path(app):
    """مسار أيقونة التطبيق: من داخل المتجر، أو بتنزل من GitHub (لتطبيق جديد). بتنادى بالخلفية."""
    p = C.resource_path(f"assets/apps/{app['id']}.png")
    if p.exists():
        return p
    p = C.data_dir() / "icons" / f"{app['id']}.png"
    if not p.exists():
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            tools.download_file(C.ICONS_URL + f"{app['id']}.png", p)
        except Exception:
            return None
    return p


def icon_image(path, size=58):
    from PIL import Image
    try:
        return ctk.CTkImage(Image.open(path), size=(size, size)) if path else None
    except Exception:
        return None


def remote_catalog():
    try:
        req = urllib.request.Request(C.CATALOG_URL, headers=tools.UA)
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))["apps"]
    except Exception as e:
        log.info("catalog fetch failed: %s", e)
        return None


class AppCard(ctk.CTkFrame):
    def __init__(self, master, hub, app):
        super().__init__(master, fg_color=C.PANEL, corner_radius=16)
        self.hub, self.app = hub, app
        self.dir = C.apps_dir() / app["id"]
        self.exe = self.dir / app["exe"]
        self.shortcut = C.desktop_dir() / f"{app['name']}{C.SHORTCUT_SUFFIX}.lnk"

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(16, 6))
        img = icon_image(hub.icons.get(app["id"]) or icon_path(app))
        if img:
            icon = ctk.CTkLabel(top, image=img, text="")
        else:
            icon = ctk.CTkLabel(top, text=app.get("emoji", "🧩"), width=58, height=58, corner_radius=14,
                                fg_color=C.ORANGE, font=ctk.CTkFont(size=28))
        icon.pack(side="right")
        names = ctk.CTkFrame(top, fg_color="transparent")
        names.pack(side="right", fill="x", expand=True, padx=12)
        label(names, app["name"], 18, True).pack(fill="x")
        self.state_lbl = label(names, "", 12, color=C.MUTED)
        self.state_lbl.pack(fill="x")
        label(self, app.get("desc", ""), 13, color=C.MUTED, wraplength=380).pack(fill="x", padx=16)

        self.bar = progress(self)
        self.btns = ctk.CTkFrame(self, fg_color="transparent")
        self.btns.pack(fill="x", padx=16, pady=(12, 16))
        self.refresh()

    def installed(self):
        return self.exe.exists()

    def installed_version(self):
        try:
            return (self.dir / "version.txt").read_text(encoding="utf-8").strip()
        except Exception:
            return ""

    def refresh(self):
        for w in self.btns.winfo_children():
            w.destroy()
        self.bar.pack_forget()
        if self.installed():
            v = self.installed_version()
            self.state_lbl.configure(text="✅ مثبّت" + (f"  •  v{v}" if v else ""), text_color=C.GREEN)
            button(self.btns, "▶  فتح", self.open, width=120).pack(side="right")
            button(self.btns, "🗑  إزالة", self.uninstall, primary=False, width=110).pack(side="right", padx=8)
        else:
            available = self.hub.asset_url(self.app["exe"]) is not None or self.hub.release is None
            self.state_lbl.configure(text="غير مثبّت" if available else "قريباً", text_color=C.MUTED)
            b = button(self.btns, "⬇️  تثبيت", self.install, width=130)
            b.pack(side="right")
            if not available:
                b.configure(state="disabled")

    # ---------- تثبيت ----------
    def install(self):
        for w in self.btns.winfo_children():
            w.configure(state="disabled")
        self.bar.set(0)
        self.bar.pack(fill="x", padx=16, pady=(8, 0), before=self.btns)
        self.state_lbl.configure(text="بنثبّت...", text_color=C.ORANGE)
        bg(self._install, on_error=self._fail)

    def _install(self):
        url = self.hub.asset_url(self.app["exe"]) or (C.RELEASE_DL + self.app["exe"])
        self.dir.mkdir(parents=True, exist_ok=True)

        def prog(done, total):
            if total:
                ui(self.bar.set, done / total)
            ui(self.state_lbl.configure, text=f"بنثبّت...  {done / 1048576:.1f}" +
               (f" / {total / 1048576:.1f} MB" if total else " MB"))
        tools.download_file(url, self.exe, prog)
        if self.hub.release:
            (self.dir / "version.txt").write_text(self.hub.release["version"], encoding="utf-8")
        ok = make_shortcut(self.shortcut, self.exe, self.app.get("desc", ""))
        refresh_icon_cache()
        log.info("installed %s", self.app["id"])
        ui(self._installed, ok)

    def _installed(self, shortcut_ok):
        self.refresh()
        if shortcut_ok:
            self.state_lbl.configure(text="✅ تثبّت! وإله أيقونة على سطح المكتب", text_color=C.GREEN)
        else:
            self.state_lbl.configure(text="✅ تثبّت — بس ما قدرت أعمل أيقونة على سطح المكتب (شوف ملف الأخطاء)",
                                     text_color=C.YELLOW)

    def _fail(self, e):
        self.refresh()
        self.state_lbl.configure(text=f"❌ ما زبط: {e}", text_color=C.RED)

    # ---------- فتح / إزالة ----------
    def open(self):
        try:
            updater.launch(self.exe)
            self.state_lbl.configure(text="▶ انفتح", text_color=C.GREEN)
        except Exception as e:
            self.state_lbl.configure(text=f"❌ ما انفتح: {e}", text_color=C.RED)

    def uninstall(self):
        from tkinter import messagebox
        if not messagebox.askyesno("إزالة", f"متأكد بدك تشيل ({self.app['name']})؟"):
            return
        try:
            shutil.rmtree(self.dir)
        except PermissionError:
            self.state_lbl.configure(text="❌ سكّر التطبيق أول وبعدين شيله", text_color=C.RED)
            return
        except FileNotFoundError:
            pass
        try:
            self.shortcut.unlink(missing_ok=True)
            self.shortcut.with_suffix(".url").unlink(missing_ok=True)
        except Exception as e:
            log.warning("shortcut delete failed: %s", e)
        log.info("uninstalled %s", self.app["id"])
        self.refresh()
        self.state_lbl.configure(text="انشال ✅", text_color=C.MUTED)


class HubWindow(AppWindow):
    TITLE = C.APP_TITLE
    EXE = C.HUB_EXE
    NEEDS = ()
    SIZE = "1000x700"

    def __init__(self):
        super().__init__()
        self.release = None
        self.apps = bundled_catalog()
        self.icons = {}

    def asset_url(self, name):
        return (self.release or {}).get("assets", {}).get(name)

    def boot(self):
        def work():
            rel = updater.latest()
            cat = remote_catalog() or self.apps
            for a in cat:
                self.icons[a["id"]] = icon_path(a)
            ui(self._booted, rel, cat)
        bg(work)

    def _booted(self, rel, cat):
        self.release = rel
        if cat:
            self.apps = cat
        self._after_update_check(updater.check(self.EXE, rel) if rel else None)

    def build(self):
        self.topbar("متجر تطبيقات أبوحميد · ABOHMED STUDIO")
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=28, pady=(20, 6))
        label(head, "تطبيقاتي", 26, True).pack(fill="x")
        label(head, "اختار التطبيق اللي بدك إياه واكبس تثبيت — وبتلاقيه على سطح المكتب", 13,
              color=C.MUTED).pack(fill="x")
        self.grid_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=20, pady=(8, 16))
        for i in range(2):
            self.grid_frame.grid_columnconfigure(i, weight=1, uniform="c")
        self.render()
        cards = [w for w in self.grid_frame.winfo_children() if isinstance(w, AppCard)]
        bg(self.ensure_shortcuts, cards)

    def ensure_shortcuts(self, cards):
        """صيانة التطبيقات المثبّتة كل ما يفتح المتجر:
        - إذا في إصدار أجدد → بيحدّثه بالخلفية (ما بيستنى صاحبه يفتحه).
        - إذا الأيقونة ناقصة أو التطبيق تحدّث → بيعمل أيقونة سطح المكتب من جديد.
        - بيحدّث كاش أيقونات الويندوز عشان تبين الأيقونة الصح."""
        changed = False
        for card in cards:
            a = card.app
            if not card.installed():
                continue
            updated = False
            url = self.asset_url(a["exe"])
            if url and self.release and updater.ver(card.installed_version()) < updater.ver(self.release["version"]):
                ui(card.state_lbl.configure, text="⬆ بنحدّث...", text_color=C.ORANGE)
                try:
                    new = card.exe.with_suffix(".new")
                    tools.download_file(url, new)
                    old = card.exe.with_suffix(".old")
                    old.unlink(missing_ok=True)
                    card.exe.rename(old)  # بيزبط حتى لو التطبيق مفتوح
                    new.rename(card.exe)
                    try:
                        old.unlink()
                    except Exception:
                        pass  # التطبيق مفتوح — بينمسح لحاله المرة الجاية
                    (card.dir / "version.txt").write_text(self.release["version"], encoding="utf-8")
                    updated = True
                    log.info("hub updated %s to %s", a["id"], self.release["version"])
                except Exception as e:
                    log.warning("hub update %s failed: %s", a["id"], e)
                ui(card.refresh)
            if updated or not shortcut_exists(card.shortcut):
                card.shortcut.unlink(missing_ok=True)
                make_shortcut(card.shortcut, card.exe, a.get("desc", ""))
                changed = True
        if changed:
            refresh_icon_cache()

    def render(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        for i, app in enumerate(self.apps):
            # من اليمين لليسار
            AppCard(self.grid_frame, self, app).grid(row=i // 2, column=1 - i % 2, sticky="nsew", padx=8, pady=8)


def main():
    run(HubWindow, "hub")


if __name__ == "__main__":
    main()
