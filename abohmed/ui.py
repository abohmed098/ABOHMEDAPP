"""قطع واجهة مشتركة + طريقة آمنة لتحديث الواجهة من الـ threads.

مشكلة النسخة القديمة: كانت تحدّث الواجهة من thread ثاني فيعلّق البرنامج.
هون كل thread بيبعت التحديث على طابور (queue) والواجهة بتسحبه كل 50ms.
"""
import queue
import threading
import traceback

import customtkinter as ctk

from . import config as C
from .logger import log

_ui_queue: "queue.Queue" = queue.Queue()


def ui(fn, *args, **kw):
    """نادِها من أي thread — الدالة بتتنفذ على الواجهة الرئيسية."""
    _ui_queue.put((fn, args, kw))


def pump(root):
    try:
        while True:
            fn, a, k = _ui_queue.get_nowait()
            try:
                fn(*a, **k)
            except Exception:
                log.error("UI callback error\n%s", traceback.format_exc())
    except queue.Empty:
        pass
    root.after(50, pump, root)


def bg(fn, *args, on_error=None):
    """شغّل شغلة تقيلة بالخلفية."""
    def wrap():
        try:
            fn(*args)
        except Exception as e:
            log.error("background error\n%s", traceback.format_exc())
            if on_error:
                ui(on_error, e)
    t = threading.Thread(target=wrap, daemon=True)
    t.start()
    return t


def font(size=14, bold=False):
    return ctk.CTkFont(family=C.FONT, size=size, weight="bold" if bold else "normal")


def rtl(text):
    """الويندوز بيرتب السطر من الشمال لليمين، فالنص العربي اللي فيه إنجليزي أو أرقام
    بيتلخبط (مثلاً "10MB" بتنط لأول السطر). منغلّفه بعلامة RTL عشان يترتب صح."""
    if isinstance(text, str) and C.IS_WINDOWS and any("\u0600" <= ch <= "\u06ff" for ch in text):
        return "\n".join("\u202b" + line + "\u202c" for line in text.split("\n"))
    return text


class RTLLabel(ctk.CTkLabel):
    def __init__(self, master, text="", **kw):
        super().__init__(master, text=rtl(text), **kw)

    def configure(self, require_redraw=False, **kw):
        if "text" in kw:
            kw["text"] = rtl(kw["text"])
        return super().configure(require_redraw=require_redraw, **kw)


def label(master, text="", size=14, bold=False, color=C.TEXT, **kw):
    kw.setdefault("anchor", "e")
    kw.setdefault("justify", "right")
    return RTLLabel(master, text=text, font=font(size, bold), text_color=color, **kw)


def button(master, text, command, primary=True, width=140, **kw):
    if primary:
        kw.setdefault("fg_color", C.ORANGE)
        kw.setdefault("hover_color", C.ORANGE_HOVER)
        kw.setdefault("text_color", "white")
    else:
        kw.setdefault("fg_color", C.PANEL_2)
        kw.setdefault("hover_color", "#35312C")
        kw.setdefault("text_color", C.TEXT)
    return ctk.CTkButton(master, text=rtl(text), command=command, width=width, height=38,
                         corner_radius=10, font=font(14, True), **kw)


def card(master, **kw):
    kw.setdefault("fg_color", C.PANEL)
    kw.setdefault("corner_radius", 14)
    return ctk.CTkFrame(master, **kw)


def progress(master):
    p = ctk.CTkProgressBar(master, height=14, corner_radius=7, progress_color=C.ORANGE, fg_color=C.PANEL_2)
    p.set(0)
    return p


def header(master, title, subtitle=""):
    f = ctk.CTkFrame(master, fg_color="transparent")
    label(f, title, 24, True).pack(fill="x")
    if subtitle:
        label(f, subtitle, 13, color=C.MUTED, wraplength=640).pack(fill="x", pady=(2, 0))
    return f


def human_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} PB"


def enable_drop(widget, callback):
    """سحب وإفلات ملفات (إذا مكتبة tkinterdnd2 شغالة)."""
    try:
        from tkinterdnd2 import DND_FILES
        widget.drop_target_register(DND_FILES)

        def on_drop(event):
            files = list(widget.tk.splitlist(event.data))
            if files:
                callback(files)
        widget.dnd_bind("<<Drop>>", on_drop)
        return True
    except Exception as e:
        log.info("drag&drop unavailable: %s", e)
        return False


class DropZone(ctk.CTkFrame):
    """مربع "اسحب الملفات هون أو اكبس للاختيار"."""

    def __init__(self, master, on_files, filetypes, multiple=True, text="اسحب الملف هون أو اكبس للاختيار"):
        super().__init__(master, fg_color=C.PANEL_2, corner_radius=14, border_width=2, border_color="#3A352F",
                         height=120)
        self.on_files, self.filetypes, self.multiple = on_files, filetypes, multiple
        self.pack_propagate(False)
        self.lbl = label(self, "📂  " + text, 15, True, color=C.MUTED, anchor="center", justify="center")
        self.lbl.pack(expand=True, fill="both")
        for w in (self, self.lbl):
            w.bind("<Button-1>", lambda e: self.pick())
            w.configure(cursor="hand2")
        enable_drop(self, self.on_files)

    def pick(self):
        from tkinter import filedialog
        if self.multiple:
            files = filedialog.askopenfilenames(filetypes=self.filetypes)
        else:
            f = filedialog.askopenfilename(filetypes=self.filetypes)
            files = [f] if f else []
        if files:
            self.on_files(list(files))

    def set_text(self, text):
        self.lbl.configure(text=text)


def msg(title, text, kind="info"):
    from tkinter import messagebox
    {"info": messagebox.showinfo, "error": messagebox.showerror, "warn": messagebox.showwarning}[kind](title, text)
