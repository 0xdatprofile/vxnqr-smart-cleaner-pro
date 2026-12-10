"""Tiện ích Win32 chuẩn, chuẩn hóa đường dẫn dài (chống lỗi đếm trùng 8.3), Recycle Bin & Live Request Logger."""

import ctypes
import os
import stat
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Set, Tuple

IS_WIN = sys.platform == "win32"
NO_WINDOW = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)} if IS_WIN else {}

USER_HOME = os.path.expanduser("~")
LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.join(USER_HOME, "AppData", "Local"))
ROAM_APP = os.environ.get("APPDATA", os.path.join(USER_HOME, "AppData", "Roaming"))
LOCAL_LOW = os.path.join(USER_HOME, "AppData", "LocalLow")
PROG_DATA = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
WIN_DIR = os.environ.get("WINDIR", r"C:\Windows")
SYS_DRIVE = os.environ.get("SystemDrive", "C:").rstrip("\\") + "\\"

APP_DATA_DIR = os.path.join(LOCAL_APP, "VXNQR-Cleaner")
LOG_DIR = os.path.join(APP_DATA_DIR, "logs")
BACKUP_DIR = os.path.join(APP_DATA_DIR, "backups")
TWEAK_BACKUP_FILE = os.path.join(BACKUP_DIR, "registry-default-backup.json")
STARTUP_VAULT_FILE = os.path.join(BACKUP_DIR, "startup-vault.json")
STARTUP_LINKS_VAULT = os.path.join(BACKUP_DIR, "startup-disabled-links")
SETTINGS_FILE = os.path.join(APP_DATA_DIR, "studio-settings.json")

for _d in (LOG_DIR, BACKUP_DIR, STARTUP_LINKS_VAULT):
    os.makedirs(_d, exist_ok=True)


class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("i64Size", ctypes.c_int64),
        ("i64NumItems", ctypes.c_int64),
    ]


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", ctypes.c_uint16),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


SHERB_SILENT_FLAGS = 0x00000001 | 0x00000002 | 0x00000004
_FO_DELETE = 0x0003
_FOF_SILENT = 0x0004
_FOF_NOCONFIRMATION = 0x0010
_FOF_ALLOWUNDO = 0x0040
_FOF_NOERRORUI = 0x0400


def long_path(path: str) -> str:
    """Chuẩn hóa đường dẫn 8.3 (ADMINI~1 -> Administrator) để tuyệt đối không đếm trùng thư mục."""
    if not path:
        return ""
    p = os.path.abspath(path)
    if IS_WIN:
        try:
            buf = ctypes.create_unicode_buffer(4096)
            n = ctypes.windll.kernel32.GetLongPathNameW(p, buf, 4096)
            if 0 < n < 4096:
                p = buf.value
        except Exception:
            pass
    return os.path.normpath(p)


def norm_key(path: str) -> str:
    return os.path.normcase(long_path(path))


def dedupe_paths(paths: List[str]) -> List[str]:
    """Loại bỏ mọi đường dẫn trùng lặp (kể cả trùng giữa 8.3 short path và full path)."""
    seen: Set[str] = set()
    out: List[str] = []
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        lp = long_path(p)
        k = os.path.normcase(lp)
        if k not in seen:
            seen.add(k)
            out.append(lp)
    return out


def is_admin() -> bool:
    if not IS_WIN:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def format_size(size_bytes: int) -> str:
    b = max(0, int(size_bytes))
    if b < 1024:
        return f"{b} B"
    if b < 1024 ** 2:
        return f"{b / 1024:.1f} KB"
    if b < 1024 ** 3:
        return f"{b / (1024 ** 2):.1f} MB"
    return f"{b / (1024 ** 3):.2f} GB"


def short_path(path: str) -> str:
    lp = long_path(path)
    lh = long_path(USER_HOME)
    if lp.lower().startswith(lh.lower() + "\\"):
        return "~" + lp[len(lh):]
    return lp


def is_reparse_point(path: str) -> bool:
    try:
        st = os.lstat(path)
        if os.path.islink(path):
            return True
        attrs = getattr(st, "st_file_attributes", 0)
        return bool(attrs & 0x400)
    except OSError:
        return False


def dir_size(path: str, max_entries: int = 250000) -> int:
    """Tính dung lượng thư mục an toàn, không đi xuyên qua Junction/Symlink và bỏ file đám mây chưa tải."""
    total = 0
    seen = 0
    stack = [path]
    skip_attr = 0x400 | 0x1000 | 0x400000
    while stack and seen < max_entries:
        cur = stack.pop()
        if is_reparse_point(cur):
            continue
        try:
            with os.scandir(cur) as it:
                for e in it:
                    seen += 1
                    try:
                        st = e.stat(follow_symlinks=False)
                        attrs = getattr(st, "st_file_attributes", 0)
                        if attrs & skip_attr:
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += st.st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def on_rmtree_error(func, path, exc_info):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass


def send_to_recycle_bin(path: str) -> bool:
    """Chuyển tệp hoặc thư mục vào Thùng rác Windows bằng Win32 SHFileOperationW (0 phụ thuộc ngoài)."""
    if not IS_WIN:
        return False
    lp = long_path(path)
    if not os.path.exists(lp):
        return True
    op = _SHFILEOPSTRUCTW()
    op.hwnd = None
    op.wFunc = _FO_DELETE
    op.pFrom = lp + "\0\0"
    op.pTo = None
    op.fFlags = _FOF_ALLOWUNDO | _FOF_NOCONFIRMATION | _FOF_SILENT | _FOF_NOERRORUI
    res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return res == 0 and not op.fAnyOperationsAborted and not os.path.exists(lp)


def query_recycle_bin() -> Tuple[int, int]:
    if not IS_WIN:
        return 0, 0
    try:
        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) == 0:
            return max(0, info.i64Size), max(0, info.i64NumItems)
    except Exception:
        pass
    return 0, 0


def empty_recycle_bin() -> bool:
    if not IS_WIN:
        return False
    try:
        return ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, SHERB_SILENT_FLAGS) == 0
    except Exception:
        return False


def recycle_bin_max_bytes(path: str) -> int:
    """Dung lượng tối đa Thùng rác của ổ chứa path (byte); 0 = đã tắt Thùng rác; -1 = không rõ."""
    if not IS_WIN:
        return -1
    import winreg
    drive = os.path.splitdrive(long_path(path))[0] + "\\"
    buf = ctypes.create_unicode_buffer(64)
    if not ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(drive, buf, 64):
        return -1
    val = buf.value
    s, e = val.find("{"), val.find("}")
    if s < 0 or e < 0:
        return -1
    guid = val[s:e + 1]
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            rf"Software\Microsoft\Windows\CurrentVersion\Explorer\BitBucket\Volume\{guid}",
        ) as k:
            if winreg.QueryValueEx(k, "NukeOnDelete")[0]:
                return 0
            return int(winreg.QueryValueEx(k, "MaxCapacity")[0]) * (1024 ** 2)
    except OSError:
        return -1


def open_path(path: str, select: bool = False):
    if not path:
        return
    lp = long_path(path)
    if IS_WIN:
        if select and os.path.exists(lp):
            subprocess.Popen(["explorer.exe", "/select,", lp], **NO_WINDOW)
        elif os.path.exists(lp):
            os.startfile(lp)


def get_running_processes_info() -> Tuple[Set[str], Set[str]]:
    """Trả (tập tên tiến trình lower không có .exe, tập đường dẫn .exe đang chạy lower)."""
    names: Set[str] = set()
    exe_paths: Set[str] = set()
    if not IS_WIN:
        return names, exe_paths
    try:
        ps_cmd = (
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
            "Get-CimInstance Win32_Process | ForEach-Object { "
            "$n = ($_.Name -replace '\\.exe$','').ToLowerInvariant(); "
            "$p = if($_.ExecutablePath){ $_.ExecutablePath.ToLowerInvariant() } else { '' }; "
            "\"$n|$p\" }"
        )
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            timeout=10,
            **NO_WINDOW,
        ).stdout.decode("utf-8", "replace")
        for line in out.splitlines():
            if "|" not in line:
                continue
            n, p = line.split("|", 1)
            if n:
                names.add(n.strip())
            if p:
                exe_paths.add(p.strip())
    except Exception:
        pass
    return names, exe_paths


def relaunch_as_admin(arg: str = "") -> bool:
    if not IS_WIN:
        return False
    if getattr(sys, "frozen", False):
        exe, params = sys.executable, arg
    else:
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        exe = pyw if os.path.exists(pyw) else sys.executable
        params = f'"{os.path.abspath(sys.argv[0])}" {arg}'.strip()
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, os.getcwd(), 1) > 32


@dataclass
class CleanItem:
    path: str
    size: int
    category_id: str
    is_dir: bool = False
    display_name: str = ""
    keep: str = ""

    def __post_init__(self):
        if not self.display_name:
            self.display_name = os.path.basename(self.path) or self.path


class RequestStream:
    """Bộ phát luồng Live Request Stream (REQ#001...) cho Drawer giao diện & nhật ký tệp."""

    def __init__(self, emit_cb: Optional[Callable[[dict], None]] = None):
        self._lock = threading.Lock()
        self._seq = 0
        self._emit_cb = emit_cb
        self._history: List[dict] = []

    def set_emitter(self, emit_cb: Callable[[dict], None]):
        self._emit_cb = emit_cb

    def reset(self):
        with self._lock:
            self._seq = 0

    def next_req(self) -> str:
        with self._lock:
            self._seq += 1
            return f"REQ#{self._seq:03d}"

    def log(self, badge: str, label: str, metric: str = "", tone: str = "info", req: str = ""):
        if not req:
            req = self.next_req()
        entry = {
            "time": time.strftime("%H:%M:%S"),
            "req": req,
            "badge": badge,
            "label": label,
            "metric": metric,
            "tone": tone,  # ok | info | warn | shield | danger | muted
        }
        with self._lock:
            self._history.append(entry)
            if len(self._history) > 500:
                self._history = self._history[-500:]
        if self._emit_cb:
            try:
                self._emit_cb({"t": "req", "entry": entry})
            except Exception:
                pass
        return entry

    def recent(self, limit: int = 200) -> List[dict]:
        with self._lock:
            return list(self._history[-limit:])

    def clear(self):
        with self._lock:
            self._history.clear()
            self._seq = 0
