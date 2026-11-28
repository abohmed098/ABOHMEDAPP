"""الإطار المشترك لكل تطبيقات أبوحميد (المتجر + كل أداة).

تسلسل الفتح:
1) فحص تحديث من GitHub → إذا في جديد: تحديث إجباري وإعادة تشغيل.
2) إذا التطبيق بيحتاج ffmpeg / yt-dlp ومش موجودين: تنزيلهم مرة وحدة.
3) الواجهة.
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


def set_icon(win, name="icon"):
    """name = icon (ح) أو apps/<id> لأيقونة التطبيق."""
    ico = C.resource_path(f"assets/{name}.ico")
    if not ico.exists():
        name, ico = "icon", C.resource_path("assets/icon.ico")
    try:
        if C.IS_WINDOWS:
            win.iconbitmap(str(ico))
        else:
            from tkinter import PhotoImage
            win._icon = PhotoImage(file=str(C.resource_path(f"assets/{name}.png")))
            win.iconphoto(True, win._icon)
    except Exception:
        pass


def logo_image(size, name="icon"):
    from PIL import Image
    p = C.resource_path(f"assets/{name}.png")
    if not p.exists():
        p = C.resource_path("assets/icon.png")
    return ctk.CTkImage(Image.open(p), size=(size, size))


class AppWindow(ctk.CTk, _DnD):
    """نافذة أساسية: أيقونة، شريط علوي بالشعار، تحديث، تجهيز أدوات."""

    TITLE = C.APP_TITLE
    EXE = C.HUB_EXE
    NEEDS: tuple = ()
    SIZE = "980x680"
    ICON = "icon"

    def __init__(self):
        super().__init__(fg_color=C.DARK)
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception as e:
                log.info("tkdnd load failed: %s", e)
        ctk.set_appearance_mode("dark")
        self.title(f"{self.TITLE}  —  أبوحميد  v{VERSION}")
        self.geometry(self.SIZE)
        self.minsize(860, 600)
        set_icon(self, self.ICON)
        self.report_callback_exception = self._tk_error
        self._built = False

    def _tk_error(self, exc, val, tb):
        log.error("UI error\n%s", "".join(traceback.format_exception(exc, val, tb)))
        msg("خطأ", f"صار خطأ غير متوقع:\n{val}\n\nتفاصيله محفوظة بملف الأخطاء.", "error")

    # ---------- الشريط العلوي ----------
    def topbar(self, subtitle=""):
        bar = ctk.CTkFrame(self, fg_color=C.PANEL, corner_radius=0, height=74)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        try:
            ctk.CTkLabel(bar, image=logo_image(46, self.ICON), text="").pack(side="right", padx=(10, 18))
        except Exception:
            pass
        names = ctk.CTkFrame(bar, fg_color="transparent")
        names.pack(side="right")
        label(names, self.TITLE, 19, True).pack(fill="x")
        label(names, subtitle or "ABOHMED STUDIO", 10, True, color=C.MUTED).pack(fill="x")
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="left", padx=14)
        button(right, "GitHub", lambda: webbrowser.open(C.GITHUB_URL), primary=False, width=80).pack(side="left")
        button(right, "📄 الأخطاء", lambda: C.open_folder(C.logs_dir()), primary=False, width=90).pack(
            side="left", padx=6)
        label(right, f"v{VERSION}", 11, color=C.MUTED).pack(side="left", padx=6)
        return bar

    def build(self):
        raise NotImplementedError

    # ---------- التشغيل ----------
    def boot(self):
        bg(lambda: ui(self._after_update_check, updater.check(self.EXE)))

    def _after_update_check(self, info):
        if info and C.IS_FROZEN:
            UpdateDialog(self, info)
            return
        if tools.missing(self.NEEDS):
            SetupDialog(self, self.NEEDS, self.show_main)
        else:
            self.show_main()

    def show_main(self):
        if not self._built:
            self._built = True
            self.build()
            if "yt-dlp" in self.NEEDS:
                bg(tools.update_ytdlp)  # yt-dlp بيضل محدّث
        self.deiconify()
        self.lift()
        self.focus_force()


class _Dialog(ctk.CTkToplevel):
    def __init__(self, app, title, height=260):
        super().__init__(app, fg_color=C.DARK)
        self.app = app
        self.title(title)
        self.geometry(f"520x{height}")
        self.resizable(False, False)
        self.after(250, lambda: set_icon(self, app.ICON))
        self.protocol("WM_DELETE_WINDOW", self.on_x)
        self.lift()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def on_x(self):
        self.app.destroy()


class SetupDialog(_Dialog):
    """أول تشغيل: تنزيل ffmpeg و/أو yt-dlp (مشتركين بين كل تطبيقات أبوحميد)."""

    def __init__(self, app, needs, on_done):
        super().__init__(app, "تجهيز التطبيق")
        self.needs, self.on_done = needs, on_done
        label(self, "🔧 بنجهّز التطبيق لأول مرة", 19, True, anchor="center", justify="center").pack(pady=(26, 6))
        label(self, "بننزّل الأدوات اللازمة مرة وحدة بس", 13, color=C.MUTED, anchor="center",
              justify="center").pack()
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
            ui(self.status.configure, text=f"{name}: {done / 1048576:.0f} MB" +
               (f" من {total / 1048576:.0f} MB" if total else ""))
        return f

    def _work(self):
        m = tools.missing(self.needs)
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

    def __init__(self, app, info):
        super().__init__(app, "تحديث جديد", 360)
        self.info = info
        label(self, f"🚀 في تحديث جديد: الإصدار {info['version']}", 19, True, anchor="center",
              justify="center").pack(pady=(24, 4))
        label(self, f"معك هلأ {VERSION} — لازم تحدّث عشان تكمل", 13, color=C.MUTED, anchor="center",
              justify="center").pack()
        box = ctk.CTkTextbox(self, height=110, fg_color=C.PANEL, font=font(13), wrap="word")
        box.pack(fill="x", padx=24, pady=12)
        box.insert("1.0", (info.get("notes") or "").strip() or "تحسينات وإصلاحات")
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

    def go(self):
        self.btn.configure(state="disabled")
        self.status.configure(text="بننزّل التحديث...", text_color=C.MUTED)

        def prog(done, total):
            if total:
                ui(self.bar.set, done / total)
            ui(self.status.configure, text=f"{done / 1048576:.1f} MB" +
               (f" من {total / 1048576:.1f} MB" if total else ""))
        bg(updater.apply, self.info, prog, on_error=self._fail)

    def _fail(self, e):
        self.btn.configure(state="normal")
        self.status.configure(text=f"❌ ما زبط: {e}\nجرّب كمان مرة، أو نزّله من صفحة GitHub.", text_color=C.RED)


def run(window_cls, log_name):
    setup_log(log_name)
    log.info("=== start %s v%s ===", log_name, VERSION)
    sys.excepthook = lambda *a: log.error("crash\n%s", "".join(traceback.format_exception(*a)))
    updater.cleanup_old()
    app = window_cls()
    app.withdraw()
    pump(app)
    app.after(100, app.boot)
    app.mainloop()
