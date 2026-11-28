"""متجر تطبيقات أبوحميد — الصفحة الرئيسية اللي بتنفتح بعد التثبيت.

كل تطبيق إله كرت: تثبيت ← (فتح / إزالة).
قائمة التطبيقات بتنقرا من apps.json على GitHub، فأي تطبيق جديد بيطلع لحاله.
"""
import json
import shutil
import urllib.request

import customtkinter as ctk

from . import config as C
from . import tools, updater
from .logger import log
from .programs import catalog as bundled_catalog
from .shell import AppWindow, run
from .ui import bg, button, card, label, progress, ui

PS_SHORTCUT = r"""
$d = [Environment]::GetFolderPath('Desktop')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d $env:AH_NAME))
$s.TargetPath = $env:AH_TARGET
$s.WorkingDirectory = Split-Path $env:AH_TARGET
$s.IconLocation = $env:AH_TARGET + ',0'
$s.Save()
"""
PS_DEL_SHORTCUT = r"""
$p = Join-Path ([Environment]::GetFolderPath('Desktop')) $env:AH_NAME
if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
"""


def _ps(script, env):
    if not C.IS_WINDOWS:
        return
    import os
    e = dict(os.environ)
    e.update(env)
    import subprocess
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                   env=e, creationflags=tools.NO_WINDOW, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)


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
        self.shortcut = f"{app['name']}{C.SHORTCUT_SUFFIX}.lnk"

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(16, 6))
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
            self.state_lbl.configure(text=f"✅ مثبّت" + (f"  •  v{v}" if v else ""), text_color=C.GREEN)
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
        _ps(PS_SHORTCUT, {"AH_NAME": self.shortcut, "AH_TARGET": str(self.exe)})
        log.info("installed %s", self.app["id"])
        ui(self._installed)

    def _installed(self):
        self.refresh()
        self.state_lbl.configure(text="✅ تثبّت! وفي اختصار إله على سطح المكتب", text_color=C.GREEN)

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
        bg(_ps, PS_DEL_SHORTCUT, {"AH_NAME": self.shortcut})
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

    def asset_url(self, name):
        return (self.release or {}).get("assets", {}).get(name)

    def boot(self):
        def work():
            rel = updater.latest()
            cat = remote_catalog()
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
