"""إدارة الأدوات الخارجية: ffmpeg / ffprobe / ffplay / yt-dlp.

نسخة وحدة بس من ffmpeg: بتنزل أول مرة على مجلد بيانات التطبيق وبتضل هناك
(مش مدموجة جوا الـ exe)، فالـ exe بيضل خفيف والتحديثات صغيرة.
"""
import os
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from .config import IS_WINDOWS, bin_dir
from .logger import log

EXE = ".exe" if IS_WINDOWS else ""
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0  # CREATE_NO_WINDOW

FFMPEG_URLS = [
    "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
]
YTDLP_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe"
UA = {"User-Agent": "ABOHMEDAPP"}


def find(name: str):
    """دوّر على الأداة: مجلد التطبيق، بعدين PATH."""
    local = bin_dir() / f"{name}{EXE}"
    if local.exists():
        return str(local)
    return shutil.which(name)


def ffmpeg():
    return find("ffmpeg")


def ffprobe():
    return find("ffprobe")


def ffplay():
    return find("ffplay")


def ytdlp():
    return find("yt-dlp")


def missing() -> list:
    m = []
    if not (ffmpeg() and ffprobe() and ffplay()):
        m.append("ffmpeg")
    if not ytdlp():
        m.append("yt-dlp")
    return m


def popen(args, **kw):
    """تشغيل أمر بدون ما تطلع شاشة سودا."""
    kw.setdefault("stdout", subprocess.PIPE)
    kw.setdefault("stderr", subprocess.STDOUT)
    kw.setdefault("stdin", subprocess.DEVNULL)
    if IS_WINDOWS:
        kw["creationflags"] = kw.get("creationflags", 0) | NO_WINDOW
    log.info("RUN %s", " ".join(str(a) for a in args))
    return subprocess.Popen([str(a) for a in args], **kw)


def run(args, timeout=None) -> subprocess.CompletedProcess:
    kw = {"capture_output": True, "stdin": subprocess.DEVNULL, "timeout": timeout}
    if IS_WINDOWS:
        kw["creationflags"] = NO_WINDOW
    return subprocess.run([str(a) for a in args], **kw)


def download_file(url: str, dest: Path, progress=None) -> None:
    """تنزيل ملف مع نسبة التقدم. progress(done_bytes, total_bytes)"""
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    os.replace(tmp, dest)


def install_ffmpeg(progress=None) -> None:
    last = None
    for url in FFMPEG_URLS:
        try:
            with tempfile.TemporaryDirectory() as td:
                z = Path(td) / "ffmpeg.zip"
                download_file(url, z, progress)
                with zipfile.ZipFile(z) as zf:
                    for member in zf.namelist():
                        base = member.rsplit("/", 1)[-1].lower()
                        if base in ("ffmpeg.exe", "ffprobe.exe", "ffplay.exe"):
                            with zf.open(member) as src, open(bin_dir() / base, "wb") as dst:
                                shutil.copyfileobj(src, dst)
            if ffmpeg() and ffprobe():
                log.info("ffmpeg installed from %s", url)
                return
        except Exception as e:  # جرّب الرابط الثاني
            last = e
            log.warning("ffmpeg download failed from %s: %s", url, e)
    raise RuntimeError(f"ما قدرت أنزّل ffmpeg: {last}")


def install_ytdlp(progress=None) -> None:
    download_file(YTDLP_URL, bin_dir() / f"yt-dlp{EXE}", progress)


def update_ytdlp() -> str:
    """yt-dlp بيخرب مع الوقت لأن المواقع بتتغير — بنحدثه كل ما يفتح التطبيق."""
    exe = ytdlp()
    if not exe:
        return "yt-dlp مش موجود"
    try:
        r = run([exe, "-U"], timeout=120)
        out = (r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
        msg = out[-1] if out else "تمام"
        log.info("yt-dlp -U: %s", msg)
        return msg
    except Exception as e:
        log.warning("yt-dlp update failed: %s", e)
        return str(e)


def probe(path: str) -> dict:
    """معلومات الفيديو: المدة، فيه صوت ولا لأ، الأبعاد."""
    import json
    r = run([ffprobe(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path], timeout=60)
    data = json.loads(r.stdout or b"{}")
    dur = float(data.get("format", {}).get("duration") or 0)
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fps = 30.0
    try:
        n, d = (v.get("avg_frame_rate") or "30/1").split("/")
        fps = float(n) / float(d) if float(d) else 30.0
    except Exception:
        pass
    return {"duration": dur, "has_audio": a is not None,
            "width": int(v.get("width") or 0), "height": int(v.get("height") or 0), "fps": fps}


def play_fullscreen(video: Path, timeout=20) -> None:
    """يشغّل فيديو (المقدمة/الخاتمة) شاشة كاملة مع الصوت. Esc للتخطي."""
    exe = ffplay()
    if not exe or not Path(video).exists():
        return
    try:
        p = popen([exe, "-autoexit", "-fs", "-noborder", "-alwaysontop", "-loglevel", "quiet",
                   "-window_title", "ABOHMED STUDIO", str(video)],
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
    except Exception as e:
        log.warning("video play failed: %s", e)
