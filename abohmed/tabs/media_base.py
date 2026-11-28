"""أساس مشترك لأدوات ffmpeg (ضاغط ديسكورد + الصوت): قائمة ملفات، تقدم، إلغاء."""
from pathlib import Path

import customtkinter as ctk

from .. import config as C
from .. import tools
from ..ui import DropZone, bg, button, card, header, label, msg, progress, ui

VIDEO_TYPES = [("فيديو", "*.mp4 *.mkv *.mov *.avi *.webm *.flv *.wmv *.m4v *.ts"), ("كل الملفات", "*.*")]


def run_ffmpeg(job, args, duration, on_pct):
    """يشغل ffmpeg ويبعت نسبة التقدم 0..1. يرجع (code, آخر خطأ)."""
    full = [tools.ffmpeg(), "-hide_banner", "-y", "-nostats", "-loglevel", "error", "-progress", "pipe:1"] + args
    job.proc = tools.popen(full)
    err = []
    for raw in job.proc.stdout:
        line = raw.decode("utf-8", "replace").strip()
        if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
            try:
                t = int(line.split("=", 1)[1]) / 1_000_000
                if duration > 0:
                    on_pct(max(0.0, min(t / duration, 1.0)))
            except ValueError:
                pass
        elif "=" not in line and line:
            err.append(line)
    code = job.proc.wait()
    job.proc = None
    return code, (err[-1] if err else "")


class MediaTab(ctk.CTkFrame):
    TITLE = ""
    SUBTITLE = ""
    OUT_SUB = ""
    BUTTON = "ابدأ"
    FILETYPES = VIDEO_TYPES

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.files: list[str] = []
        self.proc = None
        self.cancelled = False
        header(self, self.TITLE, self.SUBTITLE).pack(fill="x", pady=(0, 16))
        self.drop = DropZone(self, self.set_files, self.FILETYPES)
        self.drop.pack(fill="x")

        c = card(self)
        c.pack(fill="x", pady=16)
        self.options = ctk.CTkFrame(c, fg_color="transparent")
        self.options.pack(fill="x", padx=16, pady=(16, 8))
        self.build_options(self.options)
        btns = ctk.CTkFrame(c, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(8, 16))
        self.go = button(btns, self.BUTTON, self.start)
        self.go.pack(side="right")
        self.cancel_btn = button(btns, "إلغاء", self.cancel, primary=False, width=90, state="disabled")
        self.cancel_btn.pack(side="right", padx=8)
        button(btns, "📁 فتح المجلد", lambda: C.open_folder(C.output_dir(self.OUT_SUB)), primary=False).pack(
            side="left")

        s = card(self)
        s.pack(fill="x")
        self.bar = progress(s)
        self.bar.pack(fill="x", padx=16, pady=(16, 8))
        self.status = label(s, "جاهز", 13, color=C.MUTED, wraplength=640)
        self.status.pack(fill="x", padx=16, pady=(0, 16))

    # تتعرف بكل أداة
    def build_options(self, frame):
        pass

    def process(self, path: str, index: int, total: int) -> str:
        """يرجع مسار الملف الناتج أو يرمي خطأ."""
        raise NotImplementedError

    def set_files(self, files):
        self.files = [f for f in files if Path(f).is_file()]
        if not self.files:
            return
        names = "، ".join(Path(f).name for f in self.files[:3])
        more = f" و {len(self.files) - 3} كمان" if len(self.files) > 3 else ""
        self.drop.set_text(f"✅  {len(self.files)} ملف: {names}{more}")

    def say(self, text, color=C.MUTED):
        ui(self.status.configure, text=text, text_color=color)

    def start(self):
        if not self.files:
            msg(self.TITLE, "اختار ملف أول", "warn")
            return
        if not tools.ffmpeg():
            msg(self.TITLE, "ffmpeg لسا مش جاهز. تأكد من النت وأعد فتح التطبيق.", "error")
            return
        self.cancelled = False
        self.go.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.bar.set(0)
        bg(self._run_all, list(self.files), on_error=self._fail)

    def _run_all(self, files):
        done, errors = 0, []
        for i, f in enumerate(files, 1):
            if self.cancelled:
                break
            try:
                self.process(f, i, len(files))
                done += 1
            except Exception as e:
                if self.cancelled:
                    break
                errors.append(f"{Path(f).name}: {e}")
        ui(self._finish, done, len(files), errors)

    def _finish(self, done, total, errors):
        self.go.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        if self.cancelled:
            self.status.configure(text="تم الإلغاء", text_color=C.YELLOW)
        elif errors:
            self.status.configure(text=f"خلص {done} من {total}. ❌ مشاكل:\n" + "\n".join(errors[:3]),
                                  text_color=C.RED)
        else:
            self.bar.set(1)
            self.status.configure(text=f"✅ خلصنا! {done} ملف جاهز بمجلد ({self.OUT_SUB})", text_color=C.GREEN)
            C.open_folder(C.output_dir(self.OUT_SUB))

    def _fail(self, e):
        self.go.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.status.configure(text=f"❌ {e}", text_color=C.RED)

    def cancel(self):
        self.cancelled = True
        if self.proc:
            self.proc.kill()

    def unique(self, folder: Path, stem: str, ext: str) -> Path:
        p = folder / f"{stem}{ext}"
        n = 2
        while p.exists():
            p = folder / f"{stem} ({n}){ext}"
            n += 1
        return p
