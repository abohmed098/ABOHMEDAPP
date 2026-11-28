"""تشغيل أي تطبيق من تطبيقات المتجر: python -m abohmed.programs <id>

كل تطبيق = نافذة لحالها فيها أداة وحدة. القائمة الأساسية بـ apps.json.
لإضافة تطبيق جديد: زيده بـ apps.json + زيد دالة بـ BUILDERS تحت.
"""
import json
import sys

import customtkinter as ctk

from . import config as C
from .shell import AppWindow, run


def catalog() -> list:
    try:
        return json.loads(C.resource_path("apps.json").read_text(encoding="utf-8"))["apps"]
    except Exception:
        return []


def _downloader(m):
    from .tabs.downloader import DownloaderTab
    return DownloaderTab(m)


def _compressor(m):
    from .tabs.compressor import CompressorTab
    return CompressorTab(m)


def _audio(m):
    from .tabs.audio import AudioTab
    return AudioTab(m)


def _pccheck(m):
    """فحص الجهاز = مراقب الجهاز + فحص الهاردات بنفس النافذة."""
    from .tabs.disk import DiskTab
    from .tabs.monitor import MonitorTab
    f = ctk.CTkFrame(m, fg_color="transparent")
    pages = {}
    holder = ctk.CTkFrame(f, fg_color="transparent")

    def switch(v):
        for p in pages.values():
            p.pack_forget()
        if v not in pages:
            pages[v] = MonitorTab(holder) if v == "📊 مراقب الجهاز" else DiskTab(holder)
        pages[v].pack(fill="both", expand=True)

    seg = ctk.CTkSegmentedButton(f, values=["💽 فحص الهاردات", "📊 مراقب الجهاز"], command=switch,
                                 selected_color=C.ORANGE, selected_hover_color=C.ORANGE_HOVER,
                                 unselected_color=C.PANEL_2, fg_color=C.PANEL_2, height=36)
    seg.pack(anchor="e", pady=(0, 12))
    holder.pack(fill="both", expand=True)
    seg.set("📊 مراقب الجهاز")
    switch("📊 مراقب الجهاز")
    return f


# id → (دالة الواجهة، الأدوات اللي بيحتاجها)
BUILDERS = {
    "downloader": (_downloader, ("ffmpeg", "yt-dlp")),
    "compressor": (_compressor, ("ffmpeg",)),
    "audio": (_audio, ("ffmpeg",)),
    "pccheck": (_pccheck, ()),
}


def make_window(app_id: str):
    info = next((a for a in catalog() if a["id"] == app_id), {"name": app_id, "exe": f"ABOHMED_{app_id}.exe"})
    builder, needs = BUILDERS[app_id]

    class ToolWindow(AppWindow):
        TITLE = info["name"]
        EXE = info["exe"]
        NEEDS = needs
        ICON = f"apps/{app_id}"

        def build(self):
            self.topbar("تطبيقات أبوحميد · ABOHMED STUDIO")
            body = ctk.CTkFrame(self, fg_color="transparent")
            body.pack(fill="both", expand=True, padx=24, pady=18)
            builder(body).pack(fill="both", expand=True)

    return ToolWindow


def main(app_id=None):
    app_id = app_id or (sys.argv[1] if len(sys.argv) > 1 else "downloader")
    run(make_window(app_id), app_id)


if __name__ == "__main__":
    main()
