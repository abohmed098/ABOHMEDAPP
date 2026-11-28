"""يبني كل exe من apps.json + المتجر. بيشتغل على GitHub Actions (ويندوز).

python build.py  →  dist/ABOHMEDAPP.exe + dist/<exe لكل تطبيق>
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SEP = ";" if sys.platform == "win32" else ":"
apps = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))["apps"]
entries = ROOT / "build" / "entries"
entries.mkdir(parents=True, exist_ok=True)

targets = [("ABOHMEDAPP", "from abohmed.hub import main\nmain()\n", ROOT / "assets" / "icon.ico")]
for a in apps:
    ico = ROOT / "assets" / "apps" / f"{a['id']}.ico"
    targets.append((Path(a["exe"]).stem, f'from abohmed.programs import main\nmain("{a["id"]}")\n',
                    ico if ico.exists() else ROOT / "assets" / "icon.ico"))

for name, code, icon in targets:
    script = entries / f"{name}.py"
    script.write_text(code, encoding="utf-8")
    cmd = [sys.executable, "-m", "PyInstaller", str(script), "--noconfirm", "--onefile", "--windowed",
           "--name", name, "--icon", str(icon),
           "--paths", str(ROOT),
           "--add-data", f"{ROOT / 'assets'}{SEP}assets",
           "--add-data", f"{ROOT / 'apps.json'}{SEP}.",
           "--collect-data", "customtkinter", "--collect-all", "tkinterdnd2",
           "--hidden-import", "abohmed.hub", "--hidden-import", "abohmed.programs",
           "--workpath", str(ROOT / "build" / "work"), "--specpath", str(ROOT / "build"),
           "--distpath", str(ROOT / "dist")]
    print(">>", name, flush=True)
    subprocess.check_call(cmd)
print("built:", [t[0] for t in targets])
