"""حول التطبيق: الإصدار، رابط GitHub، التحديثات، اللوق."""
import webbrowser

import customtkinter as ctk

from .. import config as C
from .. import tools, updater
from ..ui import bg, button, card, header, label, ui
from ..version import VERSION


class AboutTab(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        header(self, "ℹ️  حول التطبيق", "استديو أبوحميد — ABOHMED STUDIO").pack(fill="x", pady=(0, 16))

        c = card(self)
        c.pack(fill="x")
        label(c, f"{C.APP_TITLE}  —  الإصدار {VERSION}", 17, True).pack(fill="x", padx=16, pady=(16, 4))
        link = label(c, C.GITHUB_URL, 13, color=C.ORANGE, cursor="hand2")
        link.pack(fill="x", padx=16)
        link.bind("<Button-1>", lambda e: webbrowser.open(C.GITHUB_URL))
        label(c, "التطبيق بيتحدث لحاله: كل ما يفتح بيشيك على GitHub، وإذا في نسخة جديدة بينزلها.", 13,
              color=C.MUTED, wraplength=640).pack(fill="x", padx=16, pady=(8, 16))

        b = card(self)
        b.pack(fill="x", pady=16)
        row = ctk.CTkFrame(b, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=16)
        button(row, "🔄 شيّك على تحديث", self.check, width=170).pack(side="right")
        button(row, "⬆️ تحديث yt-dlp", self.ytdlp, primary=False, width=150).pack(side="right", padx=8)
        button(row, "📄 ملف الأخطاء", lambda: C.open_folder(C.logs_dir()), primary=False, width=130).pack(side="right")
        button(row, "📁 مجلد الملفات", lambda: C.open_folder(C.downloads_dir() / C.APP_TITLE),
               primary=False, width=130).pack(side="right", padx=8)
        self.status = label(b, "", 13, color=C.MUTED, wraplength=640)
        self.status.pack(fill="x", padx=16, pady=(0, 16))

    def check(self):
        self.status.configure(text="بنشيّك...", text_color=C.MUTED)

        def work():
            info = updater.check()
            if info:
                ui(self.app.start_update, info)
            else:
                ui(self.status.configure, text="✅ معك آخر إصدار", text_color=C.GREEN)
        bg(work)

    def ytdlp(self):
        self.status.configure(text="بنحدّث yt-dlp...", text_color=C.MUTED)
        bg(lambda: ui(self.status.configure, text="yt-dlp: " + tools.update_ytdlp(), text_color=C.GREEN))
