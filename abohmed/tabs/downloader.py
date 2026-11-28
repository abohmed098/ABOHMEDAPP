"""تنزيل فيديوهات من يوتيوب، تيك توك، انستا، تويتر وغيرها (yt-dlp)."""
import re

import customtkinter as ctk

from .. import config as C
from .. import tools
from ..ui import bg, button, card, header, label, msg, progress, ui

FORMATS = {
    "فيديو — أعلى جودة (MP4)": ["-f", "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b", "--merge-output-format", "mp4"],
    "فيديو — 1080p": ["-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b",
                      "--merge-output-format", "mp4"],
    "فيديو — 720p": ["-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/bv*[height<=720]+ba/b[height<=720]/b",
                     "--merge-output-format", "mp4"],
    "صوت بس — MP3": ["-f", "ba/b", "-x", "--audio-format", "mp3", "--audio-quality", "0"],
}
PCT = re.compile(r"(\d{1,3}(?:\.\d+)?)%")


class DownloaderTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.proc = None
        self.cancelled = False
        header(self, "⬇️  تنزيل فيديو", "حط رابط الفيديو من أي موقع (يوتيوب، تيك توك، انستا، X، فيسبوك...)").pack(
            fill="x", pady=(0, 16))

        c = card(self)
        c.pack(fill="x")
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(16, 8))
        button(row, "📋 لصق", self.paste, primary=False, width=90).pack(side="left")
        self.url = ctk.CTkEntry(row, placeholder_text="https://...", height=38, font=("Segoe UI", 14),
                                fg_color=C.PANEL_2, border_color="#3A352F")
        self.url.pack(side="left", fill="x", expand=True, padx=(8, 0))

        opts = ctk.CTkFrame(c, fg_color="transparent")
        opts.pack(fill="x", padx=16, pady=8)
        self.fmt = ctk.CTkOptionMenu(opts, values=list(FORMATS), width=240, fg_color=C.PANEL_2,
                                     button_color=C.ORANGE, button_hover_color=C.ORANGE_HOVER)
        self.fmt.pack(side="right")
        label(opts, "النوع:").pack(side="right", padx=8)
        self.playlist = ctk.CTkCheckBox(opts, text="نزّل البلاي ليست كاملة", fg_color=C.ORANGE,
                                        hover_color=C.ORANGE_HOVER)
        self.playlist.pack(side="left")

        btns = ctk.CTkFrame(c, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(8, 16))
        self.go = button(btns, "تنزيل", self.start)
        self.go.pack(side="right")
        self.cancel_btn = button(btns, "إلغاء", self.cancel, primary=False, width=90, state="disabled")
        self.cancel_btn.pack(side="right", padx=8)
        button(btns, "📁 فتح المجلد", lambda: C.open_folder(C.output_dir("تنزيلات")), primary=False).pack(side="left")

        s = card(self)
        s.pack(fill="x", pady=16)
        self.bar = progress(s)
        self.bar.pack(fill="x", padx=16, pady=(16, 8))
        self.status = label(s, "جاهز", 13, color=C.MUTED)
        self.status.pack(fill="x", padx=16, pady=(0, 16))

    def paste(self):
        try:
            self.url.delete(0, "end")
            self.url.insert(0, self.clipboard_get().strip())
        except Exception:
            pass

    def start(self):
        url = self.url.get().strip()
        if not url.startswith("http"):
            msg("تنزيل", "حط رابط صحيح بيبلش بـ http", "warn")
            return
        if not tools.ytdlp() or not tools.ffmpeg():
            msg("تنزيل", "الأدوات لسا مش جاهزة (yt-dlp / ffmpeg). تأكد إنك متصل بالنت وأعد فتح التطبيق.", "error")
            return
        out = C.output_dir("تنزيلات")
        args = [tools.ytdlp(), "--newline", "--encoding", "utf-8", "--no-mtime",
                "--ffmpeg-location", str(tools.ffmpeg()), "-P", str(out),
                "-o", "%(title).150B [%(id)s].%(ext)s",
                "--progress-template", "download:PROG %(progress._percent_str)s | %(progress._speed_str)s | باقي %(progress._eta_str)s"]
        args += ["--yes-playlist"] if self.playlist.get() else ["--no-playlist"]
        args += FORMATS[self.fmt.get()] + [url]
        self.cancelled = False
        self.go.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.bar.set(0)
        self.status.configure(text="بلّشنا...", text_color=C.MUTED)
        bg(self._run, args, out, on_error=self._fail)

    def _run(self, args, out):
        self.proc = tools.popen(args)
        last_err = ""
        for raw in self.proc.stdout:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            if line.startswith("PROG"):
                m = PCT.search(line)
                if m:
                    ui(self.bar.set, min(float(m.group(1)) / 100, 1))
                ui(self.status.configure, text="⬇️ " + line[5:].strip())
            elif "[Merger]" in line or "[ExtractAudio]" in line or "[VideoConvertor]" in line:
                ui(self.status.configure, text="🔧 بنجهّز الملف النهائي...")
            elif "ERROR" in line:
                last_err = line
        code = self.proc.wait()
        self.proc = None
        ui(self._done, code, last_err, out)

    def _done(self, code, err, out):
        self.go.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        if self.cancelled:
            self.status.configure(text="تم الإلغاء", text_color=C.YELLOW)
        elif code == 0:
            self.bar.set(1)
            self.status.configure(text="✅ خلص التنزيل! الملف بمجلد التنزيلات", text_color=C.GREEN)
            C.open_folder(out)
        else:
            self.status.configure(text="❌ صار خطأ: " + (err[:160] or f"رمز {code}") +
                                  "\nإذا تكرر، روح على (حول التطبيق) واكبس تحديث yt-dlp", text_color=C.RED)

    def _fail(self, e):
        self.go.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.status.configure(text=f"❌ {e}", text_color=C.RED)

    def cancel(self):
        self.cancelled = True
        if self.proc:
            self.proc.kill()
