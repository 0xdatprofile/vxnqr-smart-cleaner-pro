"""Đọc sức khỏe S.M.A.R.T đa ổ cứng (NVMe/SATA/USB), TRIM, bộ nhớ RAM thời gian thực & toàn bộ phân vùng."""

import ctypes
import json
import os
import shutil
import subprocess
from typing import List

from .common import IS_WIN, NO_WINDOW, SYS_DRIVE, is_admin
from .mft import list_drives


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def get_ram_info() -> dict:
    if not IS_WIN:
        return {"total": 0, "used": 0, "free": 0, "pct": 0}
    st = _MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    tot = int(st.ullTotalPhys)
    free = int(st.ullAvailPhys)
    used = max(0, tot - free)
    pct = round((used / tot) * 100, 1) if tot else 0.0
    return {"total": tot, "used": used, "free": free, "pct": pct}


def get_trim_enabled() -> bool:
    if not IS_WIN:
        return True
    try:
        out = subprocess.run(["fsutil", "behavior", "query", "DisableDeleteNotify"], capture_output=True, timeout=6, **NO_WINDOW).stdout.decode("utf-8", "replace")
        return "= 0" in out
    except Exception:
        return True


def get_physical_disks_health() -> List[dict]:
    if not IS_WIN:
        return []
    ps = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$d = Get-PhysicalDisk | ForEach-Object {
  $r = $null; try { $r = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
  [pscustomobject]@{
    name=[string]$_.FriendlyName; media=[string]$_.MediaType; bus=[string]$_.BusType;
    size=[int64]$_.Size; health=[string]$_.HealthStatus;
    temp=$r.Temperature; temp_max=$r.TemperatureMax; wear=$r.Wear;
    hours=$r.PowerOnHours; read_err=$r.ReadErrorsTotal; write_err=$r.WriteErrorsTotal
  }
}
ConvertTo-Json @($d) -Compress
"""
    try:
        raw = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=18, **NO_WINDOW).stdout.decode("utf-8", "replace").strip()
        arr = json.loads(raw or "[]")
        if isinstance(arr, dict):
            arr = [arr]
    except Exception:
        arr = []

    out: List[dict] = []
    for d in arr:
        wear = d.get("wear")
        pct = max(0, 100 - int(wear)) if wear is not None else None
        temp = d.get("temp")
        tmax = d.get("temp_max")
        hours = d.get("hours")
        rerr = int(d.get("read_err") or 0)
        werr = int(d.get("write_err") or 0)
        tot_err = rerr + werr
        has_smart = any(x is not None for x in (temp, wear, hours))
        health = str(d.get("health") or "")
        issues: List[str] = []
        if health and health != "Healthy":
            issues.append(f"Windows báo trạng thái: {health}")
        if wear is not None and int(wear) >= 80:
            issues.append(f"Tuổi thọ NAND còn {pct}%, nên sao lưu dữ liệu")
        if temp is not None and int(temp) >= 70:
            issues.append(f"Nhiệt độ cao ({temp}°C)")
        if tot_err > 0:
            issues.append(f"Phát hiện {tot_err} lỗi đọc/ghi phần cứng")
        bad = health == "Unhealthy" or (wear is not None and int(wear) >= 90)
        level = "bad" if bad else ("warn" if issues else ("ok" if health else "unknown"))
        out.append({
            "name": d.get("name") or "Ổ cứng hệ thống",
            "media": d.get("media") or "SSD",
            "bus": d.get("bus") or "",
            "size": int(d.get("size") or 0),
            "health": health,
            "pct": pct,
            "temp": int(temp) if temp is not None else None,
            "temp_max": int(tmax) if tmax is not None else None,
            "hours": int(hours) if hours is not None else None,
            "errors": tot_err,
            "smart": has_smart,
            "level": level,
            "issues": issues,
        })
    return out


def get_volumes() -> List[dict]:
    out = []
    for r in list_drives():
        try:
            u = shutil.disk_usage(r)
            out.append({"root": r, "total": u.total, "free": u.free, "used": u.used, "sys": r.lower() == SYS_DRIVE.lower()})
        except OSError:
            pass
    return out


def get_full_hardware_snapshot() -> dict:
    return {
        "disks": get_physical_disks_health(),
        "vols": get_volumes(),
        "ram": get_ram_info(),
        "trim": get_trim_enabled(),
        "admin": is_admin(),
        "pc": os.environ.get("COMPUTERNAME", "WORKSTATION"),
        "user": os.environ.get("USERNAME", "User"),
    }
