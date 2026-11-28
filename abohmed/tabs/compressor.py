"""ضاغط فيديو ديسكورد.

النسخة القديمة كانت تعيد الضغط مرة ورا مرة لحد CRF 50 (بطيء والجودة بتنزل).
هون: بنحسب البت ريت من مدة الفيديو والحجم المطلوب، وبنضغط بطريقة 2-pass
فالحجم بيطلع مضبوط من أول مرة وبأحسن جودة ممكنة.
"""
import shutil
import tempfile
from pathlib import Path

import customtkinter as ctk

from .. import config as C
from .. import tools
from ..ui import label, ui
from .media_base import MediaTab, run_ffmpeg

TARGETS = {
    "ديسكورد عادي — 10MB": 10,
    "ديسكورد قديم — 8MB": 8,
    "نيترو بيسك — 50MB": 50,
    "نيترو — 500MB": 500,
}
NULL = "NUL" if C.IS_WINDOWS else "/dev/null"


class CompressorTab(MediaTab):
    TITLE = "🗜️  ضاغط ديسكورد"
    SUBTITLE = "بيصغّر كليبات الألعاب عشان تنبعت على ديسكورد بدون نيترو — بأحسن جودة ممكنة للحجم"
    OUT_SUB = "مضغوط"
    BUTTON = "اضغط"

    def build_options(self, f):
        self.target = ctk.CTkOptionMenu(f, values=list(TARGETS), width=240, fg_color=C.PANEL_2,
                                        button_color=C.ORANGE, button_hover_color=C.ORANGE_HOVER)
        self.target.pack(side="right")
        label(f, "الحجم المطلوب:").pack(side="right", padx=8)

    def plan(self, info, target_mb, factor=1.0):
        dur = info["duration"]
        if dur <= 0:
            raise RuntimeError("ما قدرت أعرف مدة الفيديو")
        total_kbit = target_mb * 1000 * 1000 * 8 / 1000 * 0.95 * factor  # 5% احتياط للحاوية
        audio_k = 0
        if info["has_audio"]:
            audio_k = 128 if total_kbit / dur > 2000 else 96
        video_k = int(total_kbit / dur - audio_k)
        if video_k < 120:
            raise RuntimeError(f"الفيديو طويل كتير ({int(dur)} ثانية) على {target_mb}MB — قصّه أو اختار حجم أكبر")
        h = info["height"] or 1080
        if video_k < 500:
            h = min(h, 480)
        elif video_k < 1200:
            h = min(h, 720)
        elif video_k < 3500:
            h = min(h, 1080)
        fps = info["fps"]
        fps_cap = 30 if (video_k < 1500 and fps > 31) else None
        return video_k, audio_k, h, fps_cap

    def encode(self, src, dst, info, video_k, audio_k, h, fps_cap, index, total):
        vf = [f"scale=-2:'min({h},ih)'"]
        if fps_cap:
            vf.append(f"fps={fps_cap}")
        common = ["-c:v", "libx264", "-preset", "fast", "-b:v", f"{video_k}k", "-vf", ",".join(vf),
                  "-pix_fmt", "yuv420p"]
        work = Path(tempfile.mkdtemp(prefix="abohmed_"))
        log_prefix = str(work / "pass")
        try:
            label_ = f"ملف {index} من {total}" if total > 1 else ""
            dur = info["duration"]
            self.say(f"🔍 تحليل الفيديو (مرحلة 1 من 2) {label_}")
            code, err = run_ffmpeg(self, ["-i", src] + common + ["-pass", "1", "-passlogfile", log_prefix,
                                                                 "-an", "-f", "mp4", NULL],
                                   dur, lambda p: ui(self.bar.set, p * 0.5))
            if code != 0:
                raise RuntimeError(err or "فشل التحليل")
            self.say(f"🗜️ ضغط (مرحلة 2 من 2) {label_}")
            audio = ["-c:a", "aac", "-b:a", f"{audio_k}k", "-ac", "2"] if audio_k else ["-an"]
            code, err = run_ffmpeg(self, ["-i", src] + common + ["-pass", "2", "-passlogfile", log_prefix]
                                   + audio + ["-movflags", "+faststart", str(dst)],
                                   dur, lambda p: ui(self.bar.set, 0.5 + p * 0.5))
            if code != 0:
                raise RuntimeError(err or "فشل الضغط")
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def process(self, path, index, total):
        target_mb = TARGETS[self.target.get()]
        limit = target_mb * 1000 * 1000
        src_size = Path(path).stat().st_size
        out_dir = C.output_dir(self.OUT_SUB)
        dst = self.unique(out_dir, Path(path).stem + " (ديسكورد)", ".mp4")
        if src_size <= limit * 0.97 and Path(path).suffix.lower() == ".mp4":
            shutil.copy2(path, dst)
            self.say("الفيديو أصلاً أصغر من الحد، نسخته زي ما هو ✅", C.GREEN)
            return str(dst)
        info = tools.probe(path)
        factor = 1.0
        for _ in range(2):  # إذا طلع أكبر بشعرة، محاولة وحدة كمان بـ 85%
            video_k, audio_k, h, fps_cap = self.plan(info, target_mb, factor)
            self.encode(path, dst, info, video_k, audio_k, h, fps_cap, index, total)
            if self.cancelled:
                dst.unlink(missing_ok=True)
                raise RuntimeError("تم الإلغاء")
            if dst.stat().st_size <= limit:
                return str(dst)
            factor *= 0.85
        return str(dst)
