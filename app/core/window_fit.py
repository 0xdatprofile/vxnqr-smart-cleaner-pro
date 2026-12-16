"""Cơ chế tự động nhận diện màn hình, DPI & vùng làm việc Windows để căn chỉnh cửa sổ thông minh 100%."""

import ctypes
from ctypes import wintypes
from typing import Dict, Optional, Tuple

from .common import IS_WIN


class _RECT(ctypes.Structure):
    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG), ("right", wintypes.LONG), ("bottom", wintypes.LONG)]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", _RECT),
        ("rcWork", _RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class _POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def enable_per_monitor_dpi():
    """Bật Per-Monitor V2 DPI Awareness để đọc chính xác số đo màn hình & độ nét WebView2."""
    if not IS_WIN:
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def get_active_monitor_info(hwnd: Optional[int] = None) -> Dict[str, int | float | str]:
    """Đọc chính xác màn hình đang chứa cửa sổ (hoặc con trỏ chuột), trừ thanh Taskbar ở mọi cạnh."""
    if not IS_WIN:
        return {
            "mon_w": 1920, "mon_h": 1080,
            "work_x": 0, "work_y": 0, "work_w": 1920, "work_h": 1040,
            "dpi": 96, "scale": 1.0,
            "logical_w": 1920, "logical_h": 1040,
            "sig": "1920x1040@96",
        }
    u32 = ctypes.windll.user32
    hmon = None
    try:
        if hwnd:
            # MONITOR_DEFAULTTONEAREST = 2
            hmon = u32.MonitorFromWindow(wintypes.HWND(hwnd), 2)
        if not hmon:
            pt = _POINT()
            if u32.GetCursorPos(ctypes.byref(pt)):
                hmon = u32.MonitorFromPoint(pt, 2)
        if not hmon:
            hmon = u32.MonitorFromPoint(_POINT(0, 0), 1)
    except Exception:
        hmon = None

    mi = _MONITORINFO()
    mi.cbSize = ctypes.sizeof(_MONITORINFO)
    if hmon and u32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        mon_w = max(800, mi.rcMonitor.right - mi.rcMonitor.left)
        mon_h = max(600, mi.rcMonitor.bottom - mi.rcMonitor.top)
        work_x = int(mi.rcWork.left)
        work_y = int(mi.rcWork.top)
        work_w = max(800, mi.rcWork.right - mi.rcWork.left)
        work_h = max(540, mi.rcWork.bottom - mi.rcWork.top)
    else:
        mon_w = work_w = max(1024, int(u32.GetSystemMetrics(0)))
        mon_h = max(720, int(u32.GetSystemMetrics(1)))
        work_x, work_y, work_h = 0, 0, max(600, mon_h - 48)

    dpi = 96
    try:
        if hmon:
            dx = wintypes.UINT()
            dy = wintypes.UINT()
            # MDT_EFFECTIVE_DPI = 0
            if ctypes.windll.shcore.GetDpiForMonitor(hmon, 0, ctypes.byref(dx), ctypes.byref(dy)) == 0 and dx.value >= 72:
                dpi = int(dx.value)
        else:
            d = int(u32.GetDpiForSystem())
            if d >= 72:
                dpi = d
    except Exception:
        dpi = 96

    scale = round(dpi / 96.0, 4)
    logical_w = max(640, int(round(work_w / scale)))
    logical_h = max(480, int(round(work_h / scale)))
    return {
        "mon_w": int(mon_w),
        "mon_h": int(mon_h),
        "work_x": int(work_x),
        "work_y": int(work_y),
        "work_w": int(work_w),
        "work_h": int(work_h),
        "dpi": dpi,
        "scale": scale,
        "logical_w": logical_w,
        "logical_h": logical_h,
        "sig": f"{mon_w}x{mon_h}@{dpi}",
    }


def _clamp(v: int, lo: int, hi: int) -> int:
    if hi < lo:
        return hi
    return max(lo, min(hi, v))


def compute_smart_window_geometry(mon: Dict[str, int | float | str]) -> Dict[str, int | float | str]:
    """Tính kích thước & tọa độ căn giữa tối ưu theo tỉ lệ màn hình + DPI (hỗ trợ 1366×768 đến 4K & Ultrawide 21:9)."""
    lw = int(mon["logical_w"])
    lh = int(mon["logical_h"])
    scale = float(mon["scale"])
    work_x = int(mon["work_x"])
    work_y = int(mon["work_y"])
    work_w = int(mon["work_w"])
    work_h = int(mon["work_h"])
    aspect = lw / max(1, lh)

    # Phân tầng mật độ thông minh theo kích thước vùng làm việc logic (DIP)
    if lw <= 1366 or lh <= 740:
        # Laptop nhỏ (1366×768 @ 100%, 1920×1080 @ 150% = 1280×672, 1280×720)
        target_lw = _clamp(int(round(lw * 0.90)), min(880, lw - 24), min(1180, lw - 32))
        target_lh = _clamp(int(round(lh * 0.90)), min(560, lh - 20), min(700, lh - 24))
        profile = "compact"
    elif lw <= 2048:
        # Full HD / 16:10 / 1920×1080 @ 100%-125% (1536×824 .. 1920×1040)
        target_lw = _clamp(int(round(lw * 0.78)), min(1100, lw - 48), min(1420, lw - 64))
        target_lh = _clamp(int(round(lh * 0.84)), min(680, lh - 40), min(900, lh - 52))
        profile = "standard"
    else:
        # QHD / Ultrawide 21:9 (3440×1440) / 4K (3840×2160 @ 100-150%)
        w_ratio = 0.47 if aspect >= 2.1 else (0.58 if aspect >= 1.85 else 0.66)
        target_lw = _clamp(int(round(lw * w_ratio)), 1360, min(1620, lw - 120))
        target_lh = _clamp(int(round(lh * 0.76)), 820, min(1020, lh - 88))
        profile = "wide"

    # Đổi về tọa độ vật lý (px) của Win32 để luôn khớp khít màn hình và trừ sạch Taskbar
    phys_w = _clamp(int(round(target_lw * scale)), 640, max(640, work_w - 16))
    phys_h = _clamp(int(round(target_lh * scale)), 480, max(480, work_h - 16))
    phys_x = work_x + max(0, (work_w - phys_w) // 2)
    phys_y = work_y + max(0, (work_h - phys_h) // 2)

    min_lw = _clamp(820, 640, max(640, lw - 32))
    min_lh = _clamp(520, 440, max(440, lh - 32))

    return {
        "width": target_lw,
        "height": target_lh,
        "phys_w": phys_w,
        "phys_h": phys_h,
        "x": phys_x,
        "y": phys_y,
        "min_w": min_lw,
        "min_h": min_lh,
        "profile": profile,
        "scale": scale,
        "dpi": int(mon["dpi"]),
        "mon_w": int(mon["mon_w"]),
        "mon_h": int(mon["mon_h"]),
        "work_w": work_w,
        "work_h": work_h,
        "logical_w": lw,
        "logical_h": lh,
        "sig": str(mon["sig"]),
    }


def apply_win32_window_rect(hwnd: int, x: int, y: int, width: int, height: int) -> bool:
    """Đặt chính xác vị trí và kích thước cửa sổ Win32 (khớp từng pixel kể cả đa màn hình khác DPI)."""
    if not IS_WIN or not hwnd:
        return False
    try:
        u32 = ctypes.windll.user32
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        # Nếu cửa sổ đang phóng to (maximized), trả về trạng thái bình thường trước khi căn giữa
        if u32.IsZoomed(wintypes.HWND(hwnd)):
            u32.ShowWindow(wintypes.HWND(hwnd), 9)  # SW_RESTORE
        return bool(u32.SetWindowPos(wintypes.HWND(hwnd), 0, int(x), int(y), int(width), int(height), SWP_NOZORDER | SWP_NOACTIVATE))
    except Exception:
        return False


def get_win32_window_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    if not IS_WIN or not hwnd:
        return None
    try:
        rc = _RECT()
        if ctypes.windll.user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rc)):
            return int(rc.left), int(rc.top), int(rc.right - rc.left), int(rc.bottom - rc.top)
    except Exception:
        return None
    return None
