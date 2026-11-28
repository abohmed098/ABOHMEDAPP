"""أداة الصوت: استخراج الصوت من فيديو، أو حذف الصوت من فيديو."""
from pathlib import Path

import customtkinter as ctk

from .. import config as C
from .. import tools
from ..ui import label, ui
from .media_base import MediaTab, run_ffmpeg

MODES = {
    "استخراج صوت — MP3 (320k)": (".mp3", ["-vn", "-c:a", "libmp3lame", "-b:a", "320k"]),
    "استخراج صوت — WAV (بدون ضغط)": (".wav", ["-vn", "-c:a", "pcm_s16le"]),
    "استخراج صوت — M4A": (".m4a", ["-vn", "-c:a", "aac", "-b:a", "256k"]),
    "حذف الصوت من الفيديو": (None, ["-an", "-c:v", "copy"]),
}


class AudioTab(MediaTab):
    TITLE = "🎵  أداة الصوت"
    SUBTITLE = "طلّع الصوت من أي فيديو (MP3 / WAV / M4A)، أو شيل الصوت من الفيديو وخلّيه صامت"
    OUT_SUB = "صوتيات"
    BUTTON = "ابدأ"
    FILETYPES = [("فيديو وصوت", "*.mp4 *.mkv *.mov *.avi *.webm *.flv *.wmv *.m4v *.ts *.mp3 *.wav *.m4a *.ogg"),
                 ("كل الملفات", "*.*")]

    def build_options(self, f):
        self.mode = ctk.CTkOptionMenu(f, values=list(MODES), width=260, fg_color=C.PANEL_2,
                                      button_color=C.ORANGE, button_hover_color=C.ORANGE_HOVER)
        self.mode.pack(side="right")
        label(f, "العملية:").pack(side="right", padx=8)

    def process(self, path, index, total):
        ext, args = MODES[self.mode.get()]
        info = tools.probe(path)
        src = Path(path)
        if ext and not info["has_audio"]:
            raise RuntimeError("هاد الملف ما فيه صوت")
        if ext is None:
            ext = src.suffix or ".mp4"
            stem = src.stem + " (بدون صوت)"
        else:
            stem = src.stem
        dst = self.unique(C.output_dir(self.OUT_SUB), stem, ext)
        self.say(f"🎵 شغالين على: {src.name}" + (f"  ({index} من {total})" if total > 1 else ""))
        code, err = run_ffmpeg(self, ["-i", path] + args + [str(dst)], info["duration"],
                               lambda p: ui(self.bar.set, p))
        if code != 0:
            dst.unlink(missing_ok=True)
            raise RuntimeError(err or "فشلت العملية")
        return str(dst)
