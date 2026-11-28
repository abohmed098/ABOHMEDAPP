"""مراقب الجهاز: المعالج، الرام، كرت الشاشة، النت، وأكثر البرامج استهلاكاً."""
import shutil
import threading
import time

import customtkinter as ctk
import psutil

from .. import config as C
from .. import tools
from ..ui import card, header, human_size, label, ui


class Meter(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master, fg_color=C.PANEL, corner_radius=14)
        label(self, title, 14, True, color=C.MUTED).pack(fill="x", padx=14, pady=(12, 0))
        self.value = label(self, "—", 26, True)
        self.value.pack(fill="x", padx=14)
        self.bar = ctk.CTkProgressBar(self, height=10, corner_radius=5, fg_color=C.PANEL_2, progress_color=C.ORANGE)
        self.bar.set(0)
        self.bar.pack(fill="x", padx=14, pady=4)
        self.sub = label(self, "", 12, color=C.MUTED)
        self.sub.pack(fill="x", padx=14, pady=(0, 12))

    def set(self, pct, value, sub=""):
        if pct is not None:
            self.bar.set(max(0, min(pct / 100, 1)))
            self.bar.configure(progress_color=C.RED if pct > 90 else C.YELLOW if pct > 75 else C.ORANGE)
        self.value.configure(text=value)
        self.sub.configure(text=sub)


class MonitorTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        header(self, "📊  مراقب الجهاز", "قراءات مباشرة كل ثانية").pack(fill="x", pady=(0, 12))
        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="x")
        for i in range(2):
            grid.grid_columnconfigure(i, weight=1, uniform="m")
        self.cpu, self.ram = Meter(grid, "المعالج CPU"), Meter(grid, "الرام RAM")
        self.gpu, self.net = Meter(grid, "كرت الشاشة GPU"), Meter(grid, "الإنترنت")
        self.cpu.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=6)
        self.ram.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=6)
        self.gpu.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=6)
        self.net.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=6)

        top = card(self)
        top.pack(fill="both", expand=True, pady=(8, 0))
        label(top, "أكثر 6 برامج بتاكل رام", 14, True, color=C.MUTED).pack(fill="x", padx=14, pady=(12, 4))
        self.procs = label(top, "", 13, justify="right", anchor="ne")
        self.procs.pack(fill="both", padx=14, pady=(0, 12))

        self.cpu_name = self._cpu_name()
        self.has_nvidia = shutil.which("nvidia-smi") is not None
        threading.Thread(target=self._loop, daemon=True).start()

    @staticmethod
    def _cpu_name():
        if C.IS_WINDOWS:
            try:
                import winreg
                k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
                return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
            except Exception:
                pass
        return f"{psutil.cpu_count()} أنوية"

    def _gpu(self):
        if not self.has_nvidia:
            return None
        try:
            r = tools.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
                           "--format=csv,noheader,nounits"], timeout=5)
            name, util, temp, used, total = [x.strip() for x in r.stdout.decode().splitlines()[0].split(",")]
            return name, float(util), temp, float(used), float(total)
        except Exception:
            return None

    def _loop(self):
        psutil.cpu_percent(None)
        net0 = psutil.net_io_counters()
        t0 = time.time()
        tick = 0
        gpu = None
        while True:
            time.sleep(1)
            try:
                cpu = psutil.cpu_percent(None)
                freq = psutil.cpu_freq()
                vm = psutil.virtual_memory()
                net1, t1 = psutil.net_io_counters(), time.time()
                dt = max(t1 - t0, 0.001)
                down = (net1.bytes_recv - net0.bytes_recv) / dt
                up = (net1.bytes_sent - net0.bytes_sent) / dt
                net0, t0 = net1, t1
                if tick % 2 == 0:
                    gpu = self._gpu()
                if tick % 3 == 0:
                    procs = []
                    for p in psutil.process_iter(["name", "memory_info"]):
                        try:
                            procs.append((p.info["memory_info"].rss, p.info["name"] or "?"))
                        except Exception:
                            pass
                    procs.sort(reverse=True)
                    text = "\n".join(f"{name}  —  {human_size(rss)}" for rss, name in procs[:6])
                    ui(self.procs.configure, text=text)
                tick += 1
                ui(self.cpu.set, cpu, f"{cpu:.0f}%",
                   self.cpu_name + (f"  •  {freq.current / 1000:.2f} GHz" if freq else ""))
                ui(self.ram.set, vm.percent, f"{vm.percent:.0f}%",
                   f"{human_size(vm.used)} من {human_size(vm.total)}")
                if gpu:
                    name, util, temp, used, total = gpu
                    ui(self.gpu.set, util, f"{util:.0f}%  •  {temp}°C",
                       f"{name}  •  VRAM {used / 1024:.1f}/{total / 1024:.1f} GB")
                else:
                    ui(self.gpu.set, 0, "—", "ما لقينا كرت NVIDIA")
                ui(self.net.set, None, f"⬇ {human_size(down)}/s", f"⬆ رفع {human_size(up)}/s")
            except Exception:
                pass
