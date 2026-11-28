"""ملف لوق: كل الأخطاء بتنكتب بـ %LOCALAPPDATA%\\ABOHMEDAPP\\logs\\app.log"""
import logging
from logging.handlers import RotatingFileHandler

from .config import logs_dir

log = logging.getLogger("abohmed")


def setup(name: str = "app") -> None:
    if log.handlers:
        return
    log.setLevel(logging.INFO)
    h = RotatingFileHandler(logs_dir() / f"{name}.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    log.addHandler(h)
