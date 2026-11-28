"""فحص صحة الهاردات (SSD / HDD) والمساحات."""
import json

import customtkinter as ctk
import psutil

from .. import config as C
from .. import tools
from ..ui import bg, button, card, header, human_size, label, ui

PS = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Get-PhysicalDisk | ForEach-Object {
  $r = $null
  try { $r = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
  [pscustomobject]@{
    Name = $_.FriendlyName; Media = [string]$_.MediaType; Bus = [string]$_.BusType; Size = $_.Size
    Health = [string]$_.HealthStatus; Op = ($_.OperationalStatus -join ', ')
    Temp = $r.Temperature; Wear = $r.Wear; Hours = $r.PowerOnHours
  }
} | ConvertTo-Json -Compress
"""
HEALTH = {"Healthy": ("✅ سليم", C.GREEN), "Warning": ("⚠️ تحذير — خذ نسخة احتياطية", C.YELLOW),
          "Unhealthy": ("❌ خطر — انقل ملفاتك فوراً", C.RED)}
MEDIA = {"SSD": "SSD", "HDD": "HDD (ميكانيكي)", "Unspecified": "غير معروف", "SCM": "SCM"}


class DiskTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))
        self.btn = button(top, "🔍 افحص", self.scan)
        self.btn.pack(side="left", anchor="s")
        header(top, "💽  فحص الهاردات", "صحة كل هارد بالجهاز + المساحة الفاضية بكل قرص").pack(side="right")
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        label(self.body, "اكبس (افحص) عشان نبلش", 14, color=C.MUTED).pack(fill="x", pady=20)

    def scan(self):
        self.btn.configure(state="disabled", text="بنفحص...")
        bg(self._scan, on_error=lambda e: self._show([], [], str(e)))

    def _scan(self):
        disks, err = [], ""
        if C.IS_WINDOWS:
            try:
                r = tools.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", PS], timeout=60)
                out = (r.stdout or b"").decode("utf-8", "replace").strip()
                if out:
                    data = json.loads(out)
                    disks = data if isinstance(data, list) else [data]
            except Exception as e:
                err = f"ما قدرت أقرأ معلومات الهارد: {e}"
        parts = []
        for p in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(p.mountpoint)
                parts.append((p.mountpoint, p.fstype, u))
            except Exception:
                pass
        ui(self._show, disks, parts, err)

    def _show(self, disks, parts, err):
        self.btn.configure(state="normal", text="🔍 افحص")
        for w in self.body.winfo_children():
            w.destroy()
        if err:
            label(self.body, err, 13, color=C.RED).pack(fill="x", pady=4)
        if disks:
            label(self.body, "الهاردات", 17, True).pack(fill="x", pady=(4, 6))
        for d in disks:
            c = card(self.body)
            c.pack(fill="x", pady=5)
            health, color = HEALTH.get(d.get("Health") or "", (d.get("Health") or "غير معروف", C.MUTED))
            row = ctk.CTkFrame(c, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(12, 4))
            label(row, health, 14, True, color=color).pack(side="left")
            label(row, d.get("Name") or "هارد", 15, True).pack(side="right")
            info = [f"النوع: {MEDIA.get(d.get('Media'), d.get('Media') or '—')}",
                    f"المنفذ: {d.get('Bus') or '—'}",
                    f"الحجم: {human_size(d.get('Size') or 0)}"]
            if d.get("Temp"):
                info.append(f"الحرارة: {d['Temp']}°C")
            if d.get("Wear") is not None:
                info.append(f"الاستهلاك: {d['Wear']}%")
            if d.get("Hours"):
                info.append(f"ساعات التشغيل: {d['Hours']}")
            label(c, "   •   ".join(info), 13, color=C.MUTED, wraplength=640).pack(fill="x", padx=16, pady=(0, 12))
        if disks and not any(d.get("Temp") for d in disks):
            label(self.body, "💡 الحرارة وساعات التشغيل بتبين إذا شغّلت التطبيق كمسؤول (Run as administrator)",
                  12, color=C.MUTED).pack(fill="x", pady=(2, 8))

        if parts:
            label(self.body, "الأقراص والمساحة", 17, True).pack(fill="x", pady=(10, 6))
        for mount, fs, u in parts:
            c = card(self.body)
            c.pack(fill="x", pady=5)
            row = ctk.CTkFrame(c, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(12, 4))
            label(row, f"فاضي {human_size(u.free)} من {human_size(u.total)}", 13, color=C.MUTED).pack(side="left")
            label(row, f"{mount}  ({fs})", 15, True).pack(side="right")
            bar = ctk.CTkProgressBar(c, height=12, corner_radius=6, fg_color=C.PANEL_2,
                                     progress_color=C.RED if u.percent > 90 else C.YELLOW if u.percent > 75 else C.ORANGE)
            bar.set(u.percent / 100)
            bar.pack(fill="x", padx=16, pady=(0, 6))
            label(c, f"مستخدم {u.percent:.0f}%" + ("  — القرص قرّب يتعبى!" if u.percent > 90 else ""), 12,
                  color=C.MUTED).pack(fill="x", padx=16, pady=(0, 12))
