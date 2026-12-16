"""Tiện ích Win32 chuẩn, đo byte vật lý thực chiếm trên ổ (chống GB ảo Sparse/WOF/Cloud/Hardlink), Recycle Bin & Live Request Logger."""

import ctypes
import os
import stat
import struct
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

# Win32 File Attribute Flags
FILE_ATTR_SPARSE = 0x0200
FILE_ATTR_REPARSE = 0x0400
FILE_ATTR_COMPRESSED = 0x0800
# Tệp đám mây chưa tải về máy (OneDrive / iCloud / Dropbox Files On-Demand) -> thực chiếm 0 B trên ổ cứng!
# Lưu ý kỹ thuật NTFS: KHÔNG gộp 0x40000 vì trong $STANDARD_INFORMATION thô của NTFS, 0x40000 là FILE_ATTRIBUTE_EA (Extended Attributes trên các tệp .dll/.exe Windows)!
CLOUD_PLACEHOLDER_ATTRS = 0x1000 | 0x400000

_K32_LASTERR = ctypes.WinDLL("kernel32", use_last_error=True) if IS_WIN else None
if _K32_LASTERR is not None:
    _K32_LASTERR.GetCompressedFileSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    _K32_LASTERR.GetCompressedFileSizeW.restype = wintypes.DWORD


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
    """Loại bỏ mọi đường dẫn trùng lặp VÀ loại bỏ thư mục con nằm lồng bên trong thư mục cha đã có."""
    seen: Set[str] = set()
    canon: List[str] = []
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        lp = long_path(p)
        k = os.path.normcase(lp)
        if k not in seen:
            seen.add(k)
            canon.append(lp)
    canon.sort(key=len)
    out: List[str] = []
    for lp in canon:
        low = os.path.normcase(lp)
        if not any(low == os.path.normcase(parent) or low.startswith(os.path.normcase(parent).rstrip("\\") + "\\") for parent in out):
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
    if b < 1024 ** 4:
        return f"{b / (1024 ** 3):.2f} GB"
    return f"{b / (1024 ** 4):.2f} TB"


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
        return bool(attrs & FILE_ATTR_REPARSE)
    except OSError:
        return False


def physical_file_size(path: str, st: Optional[os.stat_result] = None) -> int:
    """
    Đo chính xác số byte VẬT LÝ thực chiếm trên ổ cứng (khớp 'Size on disk' của Windows):
    - Tệp đám mây chưa tải (OneDrive/iCloud Offline): trả 0 B.
    - Tệp Sparse / Nén NTFS / Nén hệ thống WOF LZX (hoặc tệp >= 64 KB): gọi GetCompressedFileSizeW chuẩn Win32.
    """
    try:
        if st is None:
            st = os.lstat(path)
    except OSError:
        return 0
    attrs = getattr(st, "st_file_attributes", 0)
    if attrs & CLOUD_PLACEHOLDER_ATTRS:
        return 0
    logical = int(st.st_size)
    if logical <= 0:
        return 0
    if not IS_WIN or _K32_LASTERR is None:
        return logical
    if (attrs & (FILE_ATTR_SPARSE | FILE_ATTR_COMPRESSED | FILE_ATTR_REPARSE)) or logical >= 65536:
        wpath = path if path.startswith("\\\\?\\") else ("\\\\?\\" + os.path.abspath(path))
        ctypes.set_last_error(0)
        high = wintypes.DWORD(0)
        low = _K32_LASTERR.GetCompressedFileSizeW(wpath, ctypes.byref(high))
        if low == 0xFFFFFFFF and ctypes.get_last_error() != 0:
            return 0 if (attrs & FILE_ATTR_REPARSE) else logical
        return (int(high.value) << 32) | int(low)
    return logical


def dir_size_details(
    path: str,
    max_entries: int = 250000,
    seen_inodes: Optional[Set[Tuple[int, int]]] = None,
    check_external_hardlinks: bool = False,
) -> Tuple[int, int, int, int]:
    """
    Đo thư mục chính xác theo byte vật lý trên ổ cứng (không đi xuyên Junction/Symlink, không đếm trùng Hardlink).
    Trả về: (physical_freeable_bytes, logical_bytes, file_count, shared_hardlink_bytes)
    """
    if not path or not os.path.exists(path) or is_reparse_point(path):
        return 0, 0, 0, 0
    local_inodes: Dict[Tuple[int, int], Tuple[int, int, int]] = {}  # key -> (phys, nlink, count_seen)
    ext_seen = seen_inodes if seen_inodes is not None else set()
    phys_non_hl = 0
    logical_total = 0
    file_count = 0
    seen_entries = 0
    stack = [path]

    while stack and seen_entries < max_entries:
        cur = stack.pop()
        if is_reparse_point(cur):
            continue
        try:
            with os.scandir(cur) as it:
                for e in it:
                    seen_entries += 1
                    try:
                        st = e.stat(follow_symlinks=False)
                        attrs = getattr(st, "st_file_attributes", 0)
                        if attrs & CLOUD_PLACEHOLDER_ATTRS:
                            continue
                        if e.is_dir(follow_symlinks=False):
                            if not (attrs & FILE_ATTR_REPARSE) and not e.is_symlink():
                                stack.append(e.path)
                            continue
                        if (attrs & FILE_ATTR_REPARSE) or e.is_symlink():
                            continue
                        lsz = int(st.st_size)
                        psz = physical_file_size(e.path, st)
                        if check_external_hardlinks or lsz >= 65536:
                            try:
                                lst = os.lstat(e.path)
                                ino_key = (lst.st_dev, lst.st_ino) if lst.st_ino else None
                                nlink = int(lst.st_nlink or 1)
                            except OSError:
                                ino_key, nlink = None, 1
                        else:
                            ino_key, nlink = None, 1

                        if ino_key and ino_key in ext_seen:
                            continue
                        file_count += 1
                        logical_total += lsz
                        if ino_key and nlink > 1:
                            prev = local_inodes.get(ino_key)
                            if prev is None:
                                local_inodes[ino_key] = (psz, nlink, 1)
                            else:
                                local_inodes[ino_key] = (prev[0], prev[1], prev[2] + 1)
                        else:
                            if ino_key:
                                ext_seen.add(ino_key)
                            phys_non_hl += psz
                    except OSError:
                        pass
        except OSError:
            pass

    hl_freeable = 0
    hl_shared_outside = 0
    for ino_key, (psz, nlink, cnt_inside) in local_inodes.items():
        ext_seen.add(ino_key)
        if check_external_hardlinks and cnt_inside < nlink:
            # Còn liên kết cứng ở thư mục khác bên ngoài -> xóa thư mục này chưa giải phóng cluster đó trên ổ!
            hl_shared_outside += psz
        else:
            hl_freeable += psz

    return phys_non_hl + hl_freeable, logical_total, file_count, hl_shared_outside


def dir_size(path: str, max_entries: int = 250000) -> int:
    """Tính dung lượng vật lý thực chiếm trên ổ cứng của thư mục (tương thích toàn bộ module gọi dir_size)."""
    return dir_size_details(path, max_entries=max_entries)[0]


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


def enumerate_recycle_bin_items(max_items: int = 400) -> List[dict]:
    """
    Đọc trực tiếp cấu trúc $Recycle.Bin ($I* metadata + $R* dữ liệu thật) trên mọi ổ đĩa
    để hiển thị chính xác tên tệp gốc, đường dẫn gốc và số GB/MB vật lý từng tệp trong Thùng rác!
    """
    if not IS_WIN:
        return []
    out: List[dict] = []
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i in range(26):
        if not (mask >> i & 1):
            continue
        drv = f"{chr(65 + i)}:\\"
        if ctypes.windll.kernel32.GetDriveTypeW(drv) != 3:
            continue
        rb_root = os.path.join(drv, "$Recycle.Bin")
        if not os.path.isdir(rb_root):
            continue
        try:
            sid_dirs = [e.path for e in os.scandir(rb_root) if e.is_dir(follow_symlinks=False)]
        except OSError:
            continue
        for sdir in sid_dirs:
            try:
                entries = list(os.scandir(sdir))
            except OSError:
                continue
            by_name = {e.name: e for e in entries}
            for e in entries:
                if not e.name.startswith("$I") or not e.is_file(follow_symlinks=False):
                    continue
                r_ent = by_name.get("$R" + e.name[2:])
                if not r_ent:
                    continue
                orig_path = ""
                orig_sz = 0
                del_ts = 0.0
                try:
                    with open(e.path, "rb") as fh:
                        raw = fh.read(4096)
                    if len(raw) >= 28:
                        ver, orig_sz, ft = struct.unpack_from("<QQQ", raw, 0)
                        if ft > 116444736000000000:
                            del_ts = (ft - 116444736000000000) / 1e7
                        if ver == 2:
                            plen = struct.unpack_from("<I", raw, 24)[0]
                            orig_path = raw[28:28 + plen * 2].decode("utf-16-le", "replace").rstrip("\x00")
                        else:
                            orig_path = raw[24:].decode("utf-16-le", "replace").split("\x00", 1)[0]
                except OSError:
                    continue
                try:
                    is_d = r_ent.is_dir(follow_symlinks=False)
                    if is_d:
                        psz, lsz, fcnt, _ = dir_size_details(r_ent.path, max_entries=25000)
                        if psz == 0 and orig_sz > 0:
                            psz = lsz = int(orig_sz)
                    else:
                        st_r = r_ent.stat(follow_symlinks=False)
                        lsz = int(st_r.st_size)
                        psz = physical_file_size(r_ent.path, st_r)
                        fcnt = 1
                except OSError:
                    psz = lsz = int(orig_sz)
                    is_d = False
                    fcnt = 1
                disp_name = os.path.basename(orig_path.rstrip("\\")) if orig_path else r_ent.name
                out.append({
                    "r_path": r_ent.path,
                    "i_path": e.path,
                    "orig_path": orig_path or r_ent.path,
                    "name": disp_name or r_ent.name,
                    "size": psz,
                    "logical_size": max(psz, lsz, int(orig_sz)),
                    "is_dir": is_d,
                    "files": max(1, fcnt),
                    "mtime": del_ts,
                })
    out.sort(key=lambda x: -x["size"])
    return out[:max_items]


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
    size: int  # Exact PHYSICAL freeable bytes on disk
    category_id: str
    is_dir: bool = False
    display_name: str = ""
    keep: str = ""
    logical_size: int = 0
    file_count: int = 1
    source_label: str = ""
    mtime: float = 0.0
    aux_path: str = ""  # Optional paired metadata path (e.g. Recycle Bin $I file)

    def __post_init__(self):
        if not self.display_name:
            self.display_name = os.path.basename(self.path.rstrip("\\")) or self.path
        if self.logical_size <= 0:
            self.logical_size = self.size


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

    def recent(self, limit: int = 250) -> List[dict]:
        with self._lock:
            return list(self._history[-limit:])

    def clear(self):
        with self._lock:
            self._history.clear()
