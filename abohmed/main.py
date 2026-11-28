"""تطبيق أبوحميد — النافذة الرئيسية وتسلسل التشغيل.

التسلسل:
1) فحص تحديث من GitHub → إذا في جديد: تحديث إجباري وإعادة تشغيل.
2) أول مرة: تنزيل ffmpeg و yt-dlp (مرة وحدة بس).
3) مقدمة AboHmed (فيديو بالصوت، Esc للتخطي) → الواجهة.
4) عند الإغلاق: خاتمة AboHmed → خروج.
"""
import sys
import traceback
import webbrowser

import customtkinter as ctk

from . import config as C
from . import tools, updater
from .logger import log, setup as setup_log
from .ui import bg, button, font, label, msg, progress, pump, ui
from .version import VERSION

try:
    from tkinterdnd2 import TkinterDnD
    _DnD = TkinterDnD.DnDWrapper
except Exception:  # بدون سحب وإفلات إذا المكتبة مش موجودة
    TkinterDnD, _DnD = None, object


class App(ctk.CTk, _DnD):
    def __init__(self):
        super().__init__(fg_color=C.DARK)
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception as e:
                log.info("tkdnd load failed: %s", e)
        ctk.set_appearance_mode("dark")
        self.title(f"{C.APP_TITLE}  v{VERSION}")
        self.geometry("1040x700")
        self.minsize(900, 620)
        self._set_icon(self)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.report_callback_exception = self._tk_error
        self.closing = False
        self._built = False

    # ---------- أيقونة ----------
    @staticmethod
    def _set_icon(win):
        try:
            if C.IS_WINDOWS:
                win.iconbitmap(str(C.resource_path("assets/icon.ico")))
            else:
                from tkinter import PhotoImage
                win._icon = PhotoImage(file=str(C.resource_path("assets/icon.png")))
                win.iconphoto(True, win._icon)
        except Exception:
            pass

    def _tk_error(self, exc, val, tb):
        log.error("UI error\n%s", "".join(traceback.format_exception(exc, val, tb)))
        msg("خطأ", f"صار خطأ غير متوقع:\n{val}\n\nتفاصيله محفوظة بملف الأخطاء (حول التطبيق ← ملف الأخطاء).", "error")

    # ---------- الواجهة ----------
    def build(self):
        if self._built:
            return
        self._built = True
        from .tabs.about import AboutTab
        from .tabs.audio import AudioTab
        from .tabs.compressor import CompressorTab
        from .tabs.disk import DiskTab
        from .tabs.downloader import DownloaderTab
        from .tabs.monitor import MonitorTab

        side = ctk.CTkFrame(self, fg_color=C.PANEL, corner_radius=0, width=230)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(side="left", fill="both", expand=True, padx=24, pady=20)

        # اللوقو
        logo = ctk.CTkFrame(side, fg_color="transparent")
        logo.pack(fill="x", padx=16, pady=(22, 18))
        try:
            from PIL import Image
            img = ctk.CTkImage(Image.open(C.resource_path("assets/icon.png")), size=(52, 52))
            ctk.CTkLabel(logo, image=img, text="").pack(side="right")
        except Exception:
            pass
        names = ctk.CTkFrame(logo, fg_color="transparent")
        names.pack(side="right", padx=10)
        label(names, "أبوحميد", 20, True).pack(fill="x")
        label(names, "ABOHMED STUDIO", 10, True, color=C.MUTED).pack(fill="x")

        self.pages, self.navs = {}, {}
        items = [
            ("downloader", "⬇️  تنزيل فيديو", lambda m: DownloaderTab(m)),
            ("compressor", "🗜️  ضاغط ديسكورد", lambda m: CompressorTab(m)),
            ("audio", "🎵  أداة الصوت", lambda m: AudioTab(m)),
            ("disk", "💽  فحص الهاردات", lambda m: DiskTab(m)),
            ("monitor", "📊  مراقب الجهاز", lambda m: MonitorTab(m)),
            ("about", "ℹ️  حول التطبيق", lambda m: AboutTab(m, self)),
        ]
        self._factories = {k: f for k, _, f in items}
        for key, text, _ in items:
            b = ctk.CTkButton(side, text=text, anchor="e", height=44, corner_radius=10, font=font(15, True),
                              fg_color="transparent", hover_color=C.PANEL_2, text_color=C.TEXT,
                              command=lambda k=key: self.show(k))
            b.pack(fill="x", padx=12, pady=3)
            self.navs[key] = b
        label(side, f"v{VERSION}", 11, color=C.MUTED, anchor="center", justify="center").pack(side="bottom", pady=12)
        self.show("downloader")

    def show(self, key):
        for k, b in self.navs.items():
            b.configure(fg_color=C.ORANGE if k == key else "transparent",
                        hover_color=C.ORANGE_HOVER if k == key else C.PANEL_2)
        for p in self.pages.values():
            p.pack_forget()
        if key not in self.pages:
            self.pages[key] = self._factories[key](self.content)
        self.pages[key].pack(fill="both", expand=True)

    # ---------- التشغيل ----------
    def boot(self):
        bg(lambda: ui(self._after_update_check, updater.check()))

    def _after_update_check(self, info):
        if info and C.IS_FROZEN:
            self.start_update(info, mandatory=True)
            return
        if tools.missing():
            SetupDialog(self, self._play_intro)
        else:
            self._play_intro()

    def _play_intro(self):
        bg(tools.update_ytdlp)  # yt-dlp بيضل محدّث

        def work():
            tools.play_fullscreen(C.resource_path("assets/intro.mp4"))
            ui(self._show_main)
        bg(work, on_error=lambda e: self._show_main())

    def _show_main(self):
        self.build()
        self.deiconify()
        self.lift()
        self.focus_force()

    def start_update(self, info, mandatory=False):
        if not C.IS_FROZEN:
            msg("تحديث", f"في إصدار جديد {info['version']} على GitHub.\n(أنت شغّال من الكود، اسحب آخر نسخة.)")
            return
        UpdateDialog(self, info, mandatory)

    def on_close(self):
        if self.closing:
            return
        self.closing = True
        self.withdraw()

        def work():
            tools.play_fullscreen(C.resource_path("assets/outro.mp4"), timeout=12)
            ui(self.destroy)
        bg(work, on_error=lambda e: self.destroy())


class _Dialog(ctk.CTkToplevel):
    def __init__(self, app, title, height=260):
        super().__init__(app, fg_color=C.DARK)
        self.app = app
        self.title(title)
        self.geometry(f"520x{height}")
        self.resizable(False, False)
        self.after(250, lambda: App._set_icon(self))
        self.protocol("WM_DELETE_WINDOW", self.on_x)
        self.lift()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def on_x(self):
        self.app.destroy()


class SetupDialog(_Dialog):
    """أول تشغيل: تنزيل ffmpeg و yt-dlp."""

    def __init__(self, app, on_done):
        super().__init__(app, "تجهيز التطبيق")
        self.on_done = on_done
        label(self, "🔧 بنجهّز التطبيق لأول مرة", 19, True, anchor="center", justify="center").pack(pady=(26, 6))
        label(self, "بننزّل الأدوات (ffmpeg و yt-dlp) مرة وحدة بس — حوالي 100MB", 13, color=C.MUTED,
              anchor="center", justify="center").pack()
        self.bar = progress(self)
        self.bar.pack(fill="x", padx=30, pady=20)
        self.status = label(self, "", 13, color=C.MUTED, anchor="center", justify="center", wraplength=460)
        self.status.pack()
        self.retry = button(self, "جرّب كمان مرة", self.start, width=150)
        self.skip = button(self, "كمّل بدونها", self.finish, primary=False, width=150)
        self.start()

    def start(self):
        self.retry.pack_forget()
        self.skip.pack_forget()
        bg(self._work, on_error=self._fail)

    def _prog(self, name):
        def f(done, total):
            if total:
                ui(self.bar.set, done / total)
            ui(self.status.configure, text=f"{name}: {done / 1048576:.0f} MB" + (f" من {total / 1048576:.0f} MB" if total else ""))
        return f

    def _work(self):
        m = tools.missing()
        if "ffmpeg" in m:
            tools.install_ffmpeg(self._prog("ffmpeg"))
        if "yt-dlp" in m:
            ui(self.bar.set, 0)
            tools.install_ytdlp(self._prog("yt-dlp"))
        ui(self.finish)

    def _fail(self, e):
        self.status.configure(text=f"❌ ما زبط التنزيل: {e}\nتأكد إنك متصل بالنت.", text_color=C.RED)
        self.retry.pack(pady=(14, 4))
        self.skip.pack()

    def finish(self):
        self.destroy()
        self.on_done()


class UpdateDialog(_Dialog):
    """تحديث إجباري: لازم يتحدث عشان يكمل."""

    def __init__(self, app, info, mandatory=True):
        super().__init__(app, "تحديث جديد", 360)
        self.info, self.mandatory = info, mandatory
        label(self, f"🚀 في تحديث جديد: الإصدار {info['version']}", 19, True, anchor="center",
              justify="center").pack(pady=(24, 4))
        label(self, f"معك هلأ {VERSION} — لازم تحدّث عشان تكمل", 13, color=C.MUTED, anchor="center",
              justify="center").pack()
        notes = (info.get("notes") or "").strip()
        box = ctk.CTkTextbox(self, height=110, fg_color=C.PANEL, font=font(13), wrap="word")
        box.pack(fill="x", padx=24, pady=12)
        box.insert("1.0", notes or "تحسينات وإصلاحات")
        box.tag_config("r", justify="right")
        box.tag_add("r", "1.0", "end")
        box.configure(state="disabled")
        self.bar = progress(self)
        self.bar.pack(fill="x", padx=24)
        self.status = label(self, "", 13, color=C.MUTED, anchor="center", justify="center", wraplength=470)
        self.status.pack(pady=6)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(pady=4)
        self.btn = button(row, "⬇️ حدّث هلأ", self.go, width=160)
        self.btn.pack(side="right", padx=4)
        button(row, "صفحة GitHub", lambda: webbrowser.open(C.GITHUB_URL + "/releases/latest"),
               primary=False, width=120).pack(side="right", padx=4)
        self.after(300, self.go)  # بيبلش لحاله

    def on_x(self):
        if self.mandatory:
            self.app.destroy()
        else:
            self.destroy()

    def go(self):
        self.btn.configure(state="disabled")
        self.status.configure(text="بننزّل التحديث...", text_color=C.MUTED)

        def prog(done, total):
            if total:
                ui(self.bar.set, done / total)
            ui(self.status.configure, text=f"{done / 1048576:.1f} MB" + (f" من {total / 1048576:.1f} MB" if total else ""))
        bg(updater.apply, self.info, prog, on_error=self._fail)

    def _fail(self, e):
        self.btn.configure(state="normal")
        self.status.configure(text=f"❌ ما زبط: {e}\nجرّب كمان مرة، أو نزّله من صفحة GitHub.", text_color=C.RED)


def main():
    setup_log()
    log.info("=== start v%s ===", VERSION)
    sys.excepthook = lambda *a: log.error("crash\n%s", "".join(traceback.format_exception(*a)))
    updater.cleanup_old()
    app = App()
    app.withdraw()
    pump(app)
    app.after(100, app.boot)
    app.mainloop()


if __name__ == "__main__":
    main()
