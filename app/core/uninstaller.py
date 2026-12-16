"""VXNQR Flagship 9-Scope Deep Uninstaller & Smart Path Hunter + UserAssist Last-Used + Win32 GDI App Icons."""

import base64
import codecs
import ctypes
import os
import re
import shutil
import struct
import subprocess
import time
import winreg
import zlib
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from .common import (
    BACKUP_DIR,
    LOCAL_APP,
    LOCAL_LOW,
    NO_WINDOW,
    PROG_DATA,
    ROAM_APP,
    USER_HOME,
    RequestStream,
    dir_size,
    format_size,
    is_reparse_point,
    long_path,
    norm_key,
    on_rmtree_error,
    physical_file_size,
)
from .shield import (
    GENERIC_SOFTWARE_TOKENS,
    extract_safe_app_tokens,
    is_protected_core_software,
    is_protected_path,
    is_safe_specific_app_dir,
)

_KNOWN_FOLDERS = {
    "{6D809377-6AF0-444B-8957-A3773F02200E}": os.environ.get("ProgramW6432", os.environ.get("ProgramFiles", "")),
    "{7C5A40EF-A0FB-4BFC-874A-C0F2E0B9FA8E}": os.environ.get("ProgramFiles(x86)", ""),
    "{F38BF404-1D43-42F2-9305-67DE0B28FC23}": os.environ.get("WINDIR", ""),
    "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}": os.path.join(os.environ.get("WINDIR", ""), "System32"),
}
_SHARED_HOSTS = {"msiexec.exe", "rundll32.exe", "cmd.exe", "powershell.exe", "pwsh.exe", "steam.exe", "explorer.exe", "wscript.exe", "cscript.exe"}
_NOISE_SUB_RE = re.compile(
    r"(^python \d+\.\d+.*(core|doc|dev|exe|lib|pip|tcltk|test|tools|launcher|path)|"
    r"windows driver package|security update for|hotfix for|kb\d{6,}|"
    r"targeting pack|sdk arm|app certification kit|clickonce bootstrapper)",
    re.I,
)
_VER_CLEAN_RE = re.compile(r"[\s\-_]*\(?v?\d+(\.\d+)+[\w\.\-]*\)?|\s*\((x64|x86|64-bit|32-bit)\)", re.I)


def _norm_app_name(s: str) -> str:
    return _VER_CLEAN_RE.sub("", s or "").strip().lower()


def _extract_exe_from_cmd(cmd: str) -> str:
    if not cmd:
        return ""
    s = os.path.expandvars(cmd.strip())
    # Cắt chỉ số icon ",0" / ",-101"
    s = re.sub(r",\s*-?\d+\s*$", "", s).strip()
    if s.startswith('"'):
        end = s.find('"', 1)
        if end > 1:
            return long_path(s[1:end])
    m = re.search(r"([A-Za-z]:\\[^\"*?<>|]+?\.exe)", s, re.I)
    if m:
        return long_path(m.group(1))
    m2 = re.search(r"([A-Za-z]:\\[^\"*?<>|]+?\.ico)", s, re.I)
    if m2:
        return long_path(m2.group(1))
    return ""


def _read_reg_dict(key) -> Dict[str, object]:
    out: Dict[str, object] = {}
    i = 0
    while True:
        try:
            n, v, _ = winreg.EnumValue(key, i)
            out[n] = v
            i += 1
        except OSError:
            break
    return out


def _read_user_assist() -> List[Tuple[str, float]]:
    """Giải mã ROT13 từ Windows Explorer UserAssist để biết chính xác ngày mở cuối của mọi phần mềm."""
    out: List[Tuple[str, float]] = []
    base = r"Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist"
    try:
        root = winreg.OpenKey(winreg.HKEY_CURRENT_USER, base)
        n_sub = winreg.QueryInfoKey(root)[0]
    except OSError:
        return out
    for i in range(n_sub):
        try:
            sub_name = winreg.EnumKey(root, i)
            cnt_key = winreg.OpenKey(root, sub_name + r"\Count")
        except OSError:
            continue
        for name, data in _read_reg_dict(cnt_key).items():
            if not isinstance(data, bytes) or len(data) < 68:
                continue
            ft = struct.unpack_from("<Q", data, 60)[0]
            if not ft:
                continue
            ts = ft / 1e7 - 11644473600
            if ts <= 0:
                continue
            path = codecs.decode(name, "rot13")
            for guid, real in _KNOWN_FOLDERS.items():
                if path.startswith(guid) and real:
                    path = real + path[len(guid):]
            out.append((path.lower(), ts))
    return out


def _encode_png(w: int, h: int, rgba: bytes) -> bytes:
    raw = b"".join(b"\0" + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))

    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )


def extract_app_icon_data_url(icon_spec: str, install_dir: str = "") -> str:
    """Trích xuất Icon thật của ứng dụng ra PNG base64 Data URL bằng Win32 GDI (không cần Pillow)."""
    try:
        target = _extract_exe_from_cmd(icon_spec)
        idx = 0
        m = re.search(r",\s*(-?\d+)\s*$", (icon_spec or "").strip())
        if m:
            idx = int(m.group(1))
        if (not target or not os.path.isfile(target)) and install_dir and os.path.isdir(install_dir):
            exes = [
                e for e in os.scandir(install_dir)
                if e.is_file(follow_symlinks=False)
                and e.name.lower().endswith(".exe")
                and not re.match(r"^(unins|uninstall|setup|update|crash)", e.name, re.I)
            ]
            if exes:
                target = max(exes, key=lambda e: e.stat().st_size).path
                idx = 0
        if not target or not os.path.isfile(target):
            return ""

        u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
        g.CreateCompatibleDC.restype = g.CreateDIBSection.restype = g.SelectObject.restype = ctypes.c_void_p
        g.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        g.DeleteObject.argtypes = [ctypes.c_void_p]
        g.DeleteDC.argtypes = [ctypes.c_void_p]
        g.CreateDIBSection.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
        u.DrawIconEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, wintypes.HICON, ctypes.c_int, ctypes.c_int, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]

        s = 32
        hicon, iid = wintypes.HICON(), wintypes.UINT()
        if u.PrivateExtractIconsW(target, idx, s, s, ctypes.byref(hicon), ctypes.byref(iid), 1, 0) != 1 or not hicon:
            return ""
        n = s * s * 4
        bih = (wintypes.DWORD * 10)(40, s, (-s) & 0xFFFFFFFF, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)

        def draw(fill: int) -> bytes:
            bits = ctypes.c_void_p()
            dc = g.CreateCompatibleDC(None)
            bm = g.CreateDIBSection(dc, bih, 0, ctypes.byref(bits), None, 0)
            old = g.SelectObject(dc, bm)
            ctypes.memset(bits, fill, n)
            u.DrawIconEx(dc, 0, 0, hicon, s, s, 0, None, 3)
            g.GdiFlush()
            data = ctypes.string_at(bits, n)
            g.SelectObject(dc, old)
            g.DeleteObject(bm)
            g.DeleteDC(dc)
            return data

        black, white = draw(0), draw(255)
        u.DestroyIcon(hicon)
        rgba = bytearray(n)
        for i in range(0, n, 4):
            a = max(0, min(255, 255 - (white[i + 1] - black[i + 1])))
            if a:
                rgba[i:i + 4] = bytes((
                    min(255, black[i + 2] * 255 // a),
                    min(255, black[i + 1] * 255 // a),
                    min(255, black[i] * 255 // a),
                    a,
                ))
        return "data:image/png;base64," + base64.b64encode(_encode_png(s, s, bytes(rgba))).decode("ascii")
    except Exception:
        return ""


def _build_shortcut_index() -> List[dict]:
    """Đọc toàn bộ Shortcut (.lnk) trên Desktop & Start Menu bằng 1 lệnh PowerShell COM siêu nhanh."""
    ps = r"""
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$ws = New-Object -ComObject WScript.Shell
$roots = @(
  [Environment]::GetFolderPath('Desktop'),
  [Environment]::GetFolderPath('CommonDesktopDirectory'),
  [Environment]::GetFolderPath('Programs'),
  [Environment]::GetFolderPath('CommonPrograms')
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique
$out = foreach ($r in $roots) {
  Get-ChildItem -LiteralPath $r -Filter '*.lnk' -Recurse -Force -ErrorAction SilentlyContinue | Select-Object -First 350 | ForEach-Object {
    try {
      $sc = $ws.CreateShortcut($_.FullName)
      if ($sc.TargetPath) {
        [pscustomobject]@{ lnk=$_.FullName; base=$_.BaseName; target=$sc.TargetPath }
      }
    } catch {}
  }
}
ConvertTo-Json @($out) -Compress
"""
    try:
        raw = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=12, **NO_WINDOW).stdout.decode("utf-8", "replace").strip()
        import json
        data = json.loads(raw or "[]")
        return data if isinstance(data, list) else [data]
    except Exception:
        return []


def _get_pe_metadata(exe_path: str) -> Tuple[str, str, str]:
    """Đọc ProductName, CompanyName, ProductVersion của tệp .exe (dùng cho Tool Portable)."""
    if not exe_path or not os.path.isfile(exe_path):
        return "", "", ""
    ps = (
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
        "$f=[System.Diagnostics.FileVersionInfo]::GetVersionInfo($env:VX_EXE);"
        "\"$($f.ProductName)|$($f.CompanyName)|$($f.ProductVersion)\""
    )
    env = dict(os.environ, VX_EXE=exe_path)
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=5, env=env, **NO_WINDOW).stdout.decode("utf-8", "replace").strip()
        if "|" in out:
            a, b, c = (out.split("|") + ["", "", ""])[:3]
            return a.strip(), b.strip(), c.strip()
    except Exception:
        pass
    return "", "", ""


def _resolve_smart_install_location(
    display_name: str,
    install_location: str,
    display_icon: str,
    uninstall_str: str,
    shortcuts: List[dict],
) -> str:
    """Smart Path Hunter: tự khôi phục thư mục gốc ngay cả khi InstallLocation bị bỏ trống."""
    cands: List[str] = []
    if install_location:
        cands.append(long_path(install_location.strip('" ')))
    for raw in (display_icon, uninstall_str):
        exe = _extract_exe_from_cmd(raw)
        if exe and os.path.basename(exe).lower() not in _SHARED_HOSTS:
            cands.append(os.path.dirname(exe))
    for c in cands:
        if c and is_safe_specific_app_dir(c):
            return c.rstrip("\\")
    # Suy ngược từ chỉ mục Shortcut .lnk toàn máy
    nm = _norm_app_name(display_name)
    if nm and len(nm) >= 3:
        for sc in shortcuts:
            bn = _norm_app_name(sc.get("base", ""))
            tp = sc.get("target", "")
            if bn and (bn == nm or nm in bn) and tp:
                if os.path.basename(tp).lower() not in _SHARED_HOSTS:
                    d = os.path.dirname(long_path(tp))
                    if is_safe_specific_app_dir(d):
                        return d.rstrip("\\")
    return ""


@dataclass
class AppCatalogItem:
    id: str
    name: str
    version: str
    publisher: str
    status_tag: str
    install_dir: str
    raw_install_dir: str
    uninstall_string: str
    reg_hive: str
    reg_subkey: str
    reg_display: str
    display_icon: str
    size_bytes: int
    last_used: Optional[float]
    installed_ts: Optional[float]
    is_protected: bool
    is_orphaned: bool
    is_portable: bool
    size_estimated: bool = False
    exe_hints: List[str] = field(default_factory=list)


@dataclass
class RemnantItem:
    id: str
    kind: str  # Dir | File | Shortcut | RegKey | RegValue | Task | Service
    scope: str
    confidence: str
    size_bytes: int
    target_path: str
    reg_hive: str = ""
    reg_subkey: str = ""
    reg_value_name: str = ""
    display_path: str = ""
    selected: bool = True


class DeepUninstallerEngine:
    def __init__(self, stream: Optional[RequestStream] = None):
        self.stream = stream or RequestStream()
        self.catalog: Dict[str, AppCatalogItem] = {}
        self.shortcuts: List[dict] = []
        self.active_remnants: Dict[str, List[RemnantItem]] = {}

    def load_catalog(self, hide_noise: bool = True) -> List[dict]:
        t0 = time.perf_counter()
        self.shortcuts = _build_shortcut_index()
        ua = _read_user_assist()
        ua_names = [(os.path.basename(p), ts) for p, ts in ua]

        roots = [
            ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            ("HKCU", winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        items: List[AppCatalogItem] = []
        seen_dedup: Set[str] = set()
        seen_dirs: Set[str] = set()

        for hive_name, hive, base_sub in roots:
            try:
                root_k = winreg.OpenKey(hive, base_sub)
                n_sub = winreg.QueryInfoKey(root_k)[0]
            except OSError:
                continue
            for i in range(n_sub):
                try:
                    sk_name = winreg.EnumKey(root_k, i)
                    sub_path = base_sub + "\\" + sk_name
                    sk = winreg.OpenKey(hive, sub_path)
                    v = _read_reg_dict(sk)
                except OSError:
                    continue
                d_name = str(v.get("DisplayName") or "").strip()
                if not d_name or v.get("SystemComponent") == 1 or v.get("ParentKeyName"):
                    continue
                u_str = str(v.get("UninstallString") or v.get("QuietUninstallString") or "").strip()
                pub = str(v.get("Publisher") or "").strip()
                ver = str(v.get("DisplayVersion") or "").strip()
                if hide_noise and _NOISE_SUB_RE.search(d_name):
                    continue
                dedup = f"{d_name.lower()}|{ver}|{u_str.lower()}"
                if dedup in seen_dedup:
                    continue
                seen_dedup.add(dedup)

                d_icon = str(v.get("DisplayIcon") or "").strip()
                raw_dir = _resolve_smart_install_location(d_name, str(v.get("InstallLocation") or ""), d_icon, u_str, self.shortcuts)
                if raw_dir:
                    seen_dirs.add(norm_key(raw_dir))

                uninst_exe = _extract_exe_from_cmd(u_str)
                icon_exe = _extract_exe_from_cmd(d_icon)
                is_msi = "msiexec" in u_str.lower()
                is_steam = "steam://uninstall" in u_str.lower()
                dir_exists = bool(raw_dir and os.path.exists(raw_dir))
                uninst_missing = (not is_msi) and (not is_steam) and bool(uninst_exe) and (not os.path.exists(uninst_exe))
                is_orphan = bool(uninst_missing and not dir_exists)
                is_prot = is_protected_core_software(d_name, pub, raw_dir)

                # Ghép UserAssist để biết lần mở gần nhất!
                last_used: Optional[float] = None
                nm = _norm_app_name(d_name)
                exe_leaf = os.path.basename(icon_exe).lower() if icon_exe.lower().endswith(".exe") else ""
                loc_low = (raw_dir.lower() + "\\") if len(raw_dir) > 3 else ""
                for up, ts in ua:
                    if (loc_low and up.startswith(loc_low)) or (exe_leaf and up.endswith("\\" + exe_leaf)):
                        last_used = max(last_used or 0.0, ts)
                for bn, ts in ua_names:
                    if bn.endswith(".lnk") and _norm_app_name(bn[:-4]) == nm:
                        last_used = max(last_used or 0.0, ts)

                inst_ts = None
                inst_raw = str(v.get("InstallDate") or "")
                if len(inst_raw) == 8 and inst_raw.isdigit():
                    try:
                        inst_ts = time.mktime(time.strptime(inst_raw, "%Y%m%d"))
                    except Exception:
                        pass

                est_sz = int(v.get("EstimatedSize") or 0) * 1024
                # Chống báo MB/GB ảo: App mồ côi (đã mất thư mục gốc) phải hiện 0 B thay vì đọc EstimatedSize cũ trong Registry!
                init_sz = 0 if is_orphan else (0 if dir_exists else est_sz)
                is_est = bool((not is_orphan) and (not dir_exists) and init_sz > 0)
                tag = "HỆ THỐNG" if is_prot else ("TÀN DƯ MỒ CÔI" if is_orphan else "ĐÃ CÀI ĐẶT")
                hints = [os.path.basename(x) for x in (uninst_exe, icon_exe) if x and x.lower().endswith(".exe")]
                app_id = f"{hive_name}:{sk_name}:{len(items)}"
                items.append(AppCatalogItem(
                    id=app_id,
                    name=d_name,
                    version=ver or "—",
                    publisher=pub or "—",
                    status_tag=tag,
                    install_dir=raw_dir if dir_exists else (f"(Đã mất) {raw_dir}" if (is_orphan and raw_dir) else "(Tự dò khi quét sâu)"),
                    raw_install_dir=raw_dir if dir_exists else "",
                    uninstall_string=u_str,
                    reg_hive=hive_name,
                    reg_subkey=sub_path,
                    reg_display=f"{hive_name}:\\{sub_path}",
                    display_icon=d_icon or u_str,
                    size_bytes=init_sz,
                    last_used=last_used,
                    installed_ts=inst_ts,
                    is_protected=is_prot,
                    is_orphaned=is_orphan,
                    is_portable=False,
                    size_estimated=is_est,
                    exe_hints=hints,
                ))

        # Tự phát hiện thêm Tool Portable từ Shortcut Desktop / StartMenu không có trong Registry!
        for sc in self.shortcuts:
            tp = long_path(sc.get("target", ""))
            if not tp or not os.path.isfile(tp) or not tp.lower().endswith(".exe"):
                continue
            if os.path.basename(tp).lower() in _SHARED_HOSTS:
                continue
            tdir = os.path.dirname(tp)
            if not is_safe_specific_app_dir(tdir) or norm_key(tdir) in seen_dirs:
                continue
            seen_dirs.add(norm_key(tdir))
            p_name = sc.get("base", "") or os.path.basename(tdir)
            is_prot = is_protected_core_software(p_name, "Portable Tool", tdir)
            app_id = f"PORT:{len(items)}"
            items.append(AppCatalogItem(
                id=app_id,
                name=p_name,
                version="Portable",
                publisher="Tool Portable",
                status_tag="HỆ THỐNG" if is_prot else "PORTABLE",
                install_dir=tdir,
                raw_install_dir=tdir,
                uninstall_string="",
                reg_hive="",
                reg_subkey="",
                reg_display="",
                display_icon=tp,
                size_bytes=0,
                last_used=None,
                installed_ts=None,
                is_protected=is_prot,
                is_orphaned=False,
                is_portable=True,
                size_estimated=False,
                exe_hints=[os.path.basename(tp)],
            ))

        # Đo song song dung lượng vật lý THẬT trên ổ cứng cho tất cả ứng dụng & Portable có thư mục thực!
        measurable = [a for a in items if a.raw_install_dir and os.path.isdir(a.raw_install_dir) and not a.is_orphaned]
        if measurable:
            def _measure_one(app_obj: AppCatalogItem):
                real_b = dir_size(app_obj.raw_install_dir, max_entries=22000)
                if real_b > 0:
                    app_obj.size_bytes = real_b
                    app_obj.size_estimated = False

            with ThreadPoolExecutor(max_workers=6) as pool:
                list(pool.map(_measure_one, measurable))

        items.sort(key=lambda a: (not a.is_orphaned, a.is_protected, a.name.lower()))
        self.catalog = {a.id: a for a in items}
        ms = int((time.perf_counter() - t0) * 1000)
        orph = sum(1 for a in items if a.is_orphaned)
        port = sum(1 for a in items if a.is_portable)
        self.stream.log("PATH HUNTER", f"Tổng hợp {len(items)} phần mềm ({orph} mồ côi · {port} Portable)", f"{ms}ms", "info")
        return [self._serialize_app(a) for a in items]

    def _serialize_app(self, a: AppCatalogItem) -> dict:
        cutoff = time.time() - 60 * 86400
        unused60 = bool(
            (not a.is_protected)
            and ((a.last_used and a.last_used < cutoff) or (not a.last_used and a.installed_ts and a.installed_ts < cutoff))
        )
        return {
            "id": a.id,
            "name": a.name,
            "version": a.version,
            "publisher": a.publisher,
            "status_tag": a.status_tag,
            "install_dir": a.install_dir,
            "size": a.size_bytes,
            "size_estimated": a.size_estimated,
            "last_used": a.last_used,
            "unused60": unused60,
            "is_protected": a.is_protected,
            "is_orphaned": a.is_orphaned,
            "is_portable": a.is_portable,
        }

    def get_icons_batch(self, app_ids: List[str]) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for aid in app_ids:
            a = self.catalog.get(aid)
            if a:
                url = extract_app_icon_data_url(a.display_icon, a.raw_install_dir)
                if url:
                    out[aid] = url
        return out

    def trace_custom_target(self, target_path: str) -> Optional[dict]:
        """Trỏ trực tiếp .EXE / .LNK / Thư mục Tool bất kỳ -> tự đọc PE Metadata, khớp ngược Registry & quét 9 tầng."""
        if not target_path or not os.path.exists(target_path):
            return None
        lp = long_path(target_path)
        exe_file = ""
        app_dir = ""
        if os.path.isfile(lp):
            if lp.lower().endswith(".lnk"):
                ps = f"$ws=New-Object -ComObject WScript.Shell; $ws.CreateShortcut($env:VX_LNK).TargetPath"
                res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=6, env=dict(os.environ, VX_LNK=lp), **NO_WINDOW).stdout.decode("utf-8", "replace").strip()
                if res and os.path.exists(res):
                    exe_file = long_path(res)
                    app_dir = os.path.dirname(exe_file)
            else:
                exe_file = lp
                app_dir = os.path.dirname(lp)
        else:
            app_dir = lp
            exes = [
                e for e in os.scandir(app_dir)
                if e.is_file(follow_symlinks=False) and e.name.lower().endswith(".exe")
                and not re.match(r"^(unins|uninstall|setup|update|crash)", e.name, re.I)
            ]
            if exes:
                exe_file = max(exes, key=lambda e: e.stat().st_size).path

        if not is_safe_specific_app_dir(app_dir):
            self.stream.log("KHIÊN", f"Từ chối trỏ thư mục hệ thống/chung: {app_dir}", "ĐÃ KHÓA", "shield")
            return None

        p_name, p_pub, p_ver = _get_pe_metadata(exe_file)
        app_name = p_name or os.path.basename(app_dir)
        pub_name = p_pub or "Custom / Portable"
        ver_str = p_ver or "Portable"

        # Khớp ngược Registry nếu phần mềm đã cài
        matched: Optional[AppCatalogItem] = None
        for c in self.catalog.values():
            if c.raw_install_dir and norm_key(c.raw_install_dir) == norm_key(app_dir):
                matched = c
                break

        is_prot = is_protected_core_software(app_name, pub_name, app_dir)
        aid = f"TRACE:{int(time.time() * 1000)}"
        entry = AppCatalogItem(
            id=aid,
            name=matched.name if matched else app_name,
            version=matched.version if matched else ver_str,
            publisher=matched.publisher if matched else pub_name,
            status_tag="HỆ THỐNG" if is_prot else ("ĐÃ KHỚP GỐC" if matched else "PORTABLE"),
            install_dir=app_dir,
            raw_install_dir=app_dir,
            uninstall_string=matched.uninstall_string if matched else "",
            reg_hive=matched.reg_hive if matched else "",
            reg_subkey=matched.reg_subkey if matched else "",
            reg_display=matched.reg_display if matched else "",
            display_icon=exe_file or (matched.display_icon if matched else ""),
            size_bytes=dir_size(app_dir),
            last_used=matched.last_used if matched else None,
            installed_ts=matched.installed_ts if matched else None,
            is_protected=is_prot,
            is_orphaned=False,
            is_portable=matched is None,
            exe_hints=[os.path.basename(exe_file)] if exe_file else [],
        )
        self.catalog[aid] = entry
        rems = [] if is_prot else self.scan_remnants(aid)
        return {"app": self._serialize_app(entry), "icon": extract_app_icon_data_url(entry.display_icon, app_dir), "remnants": rems}

    def scan_remnants(self, app_id: str) -> List[dict]:
        """Truy vết đủ 9 tầng dấu vết tàn dư kèm điểm tin cậy (90%–99%), 0% xóa."""
        app = self.catalog.get(app_id)
        if not app:
            return []
        if app.is_protected:
            self.stream.log("KHIÊN", f"Khóa cứng thành phần cốt lõi: {app.name}", "ĐÃ KHÓA", "shield")
            return []

        remnants: List[RemnantItem] = []
        seen: Set[str] = set()
        install_dir = app.raw_install_dir if is_safe_specific_app_dir(app.raw_install_dir) else ""
        tokens, safe_vendor = extract_safe_app_tokens(app.name, app.publisher, install_dir)

        _generic_exes = re.compile(
            r"^(unins\d*|uninst|uninstall|uninstaller|setup|install|installer|update|updater|launcher|start|main|app|client|helper|service|daemon|runner|vc_redist.*|msiexec|steam|cmd|powershell|pwsh|rundll32|regsvr32)\.exe$",
            re.I,
        )
        exe_names: Set[str] = set()
        for eh in app.exe_hints:
            if eh and not _generic_exes.match(eh):
                exe_names.add(eh.lower())
        if install_dir and os.path.isdir(install_dir):
            cnt_exe = 0
            for dp, _, fns in os.walk(install_dir):
                for fn in fns:
                    if fn.lower().endswith(".exe") and not _generic_exes.match(fn):
                        exe_names.add(fn.lower())
                        cnt_exe += 1
                if cnt_exe >= 25:
                    break

        def add_rem(kind: str, scope: str, conf: str, target: str, sz: int = 0, hive: str = "", subk: str = "", val: str = "", disp: str = ""):
            dk = f"{kind}|{target.lower()}|{val.lower()}"
            if dk in seen:
                return
            if kind in ("Dir", "File") and is_protected_path(target):
                return
            seen.add(dk)
            remnants.append(RemnantItem(
                id=f"R{len(remnants)}",
                kind=kind,
                scope=scope,
                confidence=conf,
                size_bytes=sz,
                target_path=target,
                reg_hive=hive,
                reg_subkey=subk,
                reg_value_name=val,
                display_path=disp or (f"{target}  →  [{val}]" if val else target),
            ))

        # [TẦNG 1] Thư mục cài đặt gốc
        if install_dir and os.path.isdir(install_dir):
            add_rem("Dir", "1. Thư mục gốc", "99% CHÍNH XÁC", install_dir, dir_size(install_dir))

        # [TẦNG 2] AppData (Local, Roaming, LocalLow, Local\Programs) & ProgramData
        for scope_lbl, base in (
            ("2. AppData\\Local", LOCAL_APP),
            ("2. AppData\\Roaming", ROAM_APP),
            ("2. AppData\\LocalLow", LOCAL_LOW),
            ("2. Local\\Programs", os.path.join(LOCAL_APP, "Programs")),
            ("2. ProgramData", PROG_DATA),
        ):
            if not base or not os.path.isdir(base):
                continue
            for tk in tokens:
                cand = os.path.join(base, tk)
                if os.path.isdir(cand) and not is_reparse_point(cand) and is_safe_specific_app_dir(cand):
                    add_rem("Dir", scope_lbl, "95% TRÙNG KHỚP", long_path(cand), dir_size(cand))
                for suf in ("-updater", "_updater"):
                    cu = os.path.join(base, tk + suf)
                    if os.path.isdir(cu) and not is_reparse_point(cu) and is_safe_specific_app_dir(cu):
                        add_rem("Dir", scope_lbl, "92% UPDATER", long_path(cu), dir_size(cu))
            if safe_vendor:
                vdir = os.path.join(base, safe_vendor)
                if os.path.isdir(vdir) and not is_reparse_point(vdir):
                    try:
                        subs = [e for e in os.scandir(vdir) if e.is_dir(follow_symlinks=False)]
                    except OSError:
                        subs = []
                    if not subs and is_safe_specific_app_dir(vdir):
                        add_rem("Dir", scope_lbl, "90% HÃNG PHÁT HÀNH", long_path(vdir), dir_size(vdir))
                    else:
                        for sd in subs:
                            if any(sd.name.lower() == tk.lower() for tk in tokens) and is_safe_specific_app_dir(sd.path):
                                add_rem("Dir", scope_lbl, "96% HÃNG\\SẢN PHẨM", long_path(sd.path), dir_size(sd.path))

        # [TẦNG 3] Thư mục cấu hình ẩn .dotfolder trong UserHome
        for tk in tokens:
            slug = re.sub(r"\s+", "", tk).lower()
            if len(slug) >= 5 and slug not in GENERIC_SOFTWARE_TOKENS:
                dc = os.path.join(USER_HOME, "." + slug)
                if os.path.isdir(dc) and not is_protected_path(dc) and not is_reparse_point(dc):
                    add_rem("Dir", "3. Cấu hình ẩn (~)", "90% DOTFOLDER", long_path(dc), dir_size(dc))

        # [TẦNG 4] Lối tắt .LNK mồ côi trên Desktop & Start Menu
        if not self.shortcuts:
            self.shortcuts = _build_shortcut_index()
        for sc in self.shortcuts:
            lnk = sc.get("lnk", "")
            tp = sc.get("target", "")
            if not lnk or not os.path.isfile(lnk) or not tp:
                continue
            hit = False
            if install_dir and tp.lower().startswith(install_dir.lower() + "\\"):
                hit = True
            elif not install_dir and exe_names and os.path.basename(tp).lower() in exe_names:
                hit = True
            if hit:
                sz = os.path.getsize(lnk)
                dk = f"Shortcut|{lnk.lower()}|"
                if dk not in seen:
                    seen.add(dk)
                    remnants.append(RemnantItem(
                        id=f"R{len(remnants)}",
                        kind="Shortcut",
                        scope="4. Lối tắt (.LNK)",
                        confidence="99% ĐÍCH TRỎ",
                        size_bytes=sz,
                        target_path=lnk,
                        display_path=f"{lnk}  →  {tp}",
                    ))

        # [TẦNG 5] Mục Startup Run trỏ vào thư mục cài đặt
        if install_dir:
            for hn, hv, sub in (
                ("HKCU", winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
                ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
                ("HKLM", winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"),
            ):
                try:
                    k = winreg.OpenKey(hv, sub)
                    for vn, vv in _read_reg_dict(k).items():
                        if install_dir.lower() in str(vv).lower():
                            add_rem("RegValue", "5. Startup Run", "99% ĐƯỜNG DẪN", f"{hn}:\\{sub}", 0, hn, sub, vn)
                except OSError:
                    pass

        # [TẦNG 6 & 7] Scheduled Tasks & Windows Services trỏ vào thư mục cài đặt
        if install_dir:
            ps_ts = r"""
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$dir = $env:VX_DIR.TrimEnd('\') + '\'
$tasks = @()
try {
  foreach ($t in (Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskPath -notlike '\Microsoft\*' })) {
    foreach ($a in $t.Actions) {
      if (("$($a.Execute) $($a.Arguments)").IndexOf($dir, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
        $tasks += ($t.TaskPath + $t.TaskName); break
      }
    }
  }
} catch {}
$svcs = @()
try {
  foreach ($s in (Get-CimInstance Win32_Service -ErrorAction SilentlyContinue)) {
    if ($s.PathName -and $s.PathName.IndexOf($dir, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
      $svcs += "$($s.Name)|$($s.PathName)"
    }
  }
} catch {}
@{ tasks=$tasks; svcs=$svcs } | ConvertTo-Json -Compress
"""
            try:
                import json
                raw = subprocess.run(["powershell", "-NoProfile", "-Command", ps_ts], capture_output=True, timeout=10, env=dict(os.environ, VX_DIR=install_dir), **NO_WINDOW).stdout.decode("utf-8", "replace").strip()
                info = json.loads(raw or "{}")
                for tname in (info.get("tasks") or []):
                    add_rem("Task", "6. Task Scheduler", "99% ĐƯỜNG DẪN", tname)
                for srow in (info.get("svcs") or []):
                    if "|" in srow:
                        sn, sp = srow.split("|", 1)
                        add_rem("Service", "7. Windows Service", "99% ĐƯỜNG DẪN", sn, 0, val=sp)
            except Exception:
                pass

        # [TẦNG 8] CrashDumps riêng của các tệp .exe thuộc ứng dụng
        cd_dir = os.path.join(LOCAL_APP, "CrashDumps")
        if exe_names and os.path.isdir(cd_dir):
            try:
                for e in os.scandir(cd_dir):
                    if e.is_file(follow_symlinks=False) and any(e.name.lower().startswith(en) for en in exe_names):
                        add_rem("File", "8. CrashDump riêng", "98% TÊN EXE", long_path(e.path), physical_file_size(e.path, e.stat(follow_symlinks=False)))
            except OSError:
                pass

        # [TẦNG 9] Khóa Registry tàn dư (Uninstall Key, App Paths, Software)
        if app.reg_hive and app.reg_subkey:
            hv = winreg.HKEY_LOCAL_MACHINE if app.reg_hive == "HKLM" else winreg.HKEY_CURRENT_USER
            try:
                winreg.OpenKey(hv, app.reg_subkey).Close()
                add_rem("RegKey", "9. Khóa Uninstall", "99% GỐC", app.reg_display, 0, app.reg_hive, app.reg_subkey)
            except OSError:
                pass

        for hn, hv in (("HKLM", winreg.HKEY_LOCAL_MACHINE), ("HKCU", winreg.HKEY_CURRENT_USER)):
            for en in exe_names:
                sub = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{en}"
                try:
                    winreg.OpenKey(hv, sub).Close()
                    add_rem("RegKey", "9. App Paths", "98% TÊN EXE", f"{hn}:\\{sub}", 0, hn, sub)
                except OSError:
                    pass
            for sw_base in (("Software",) if hn == "HKCU" else ("SOFTWARE", r"SOFTWARE\WOW6432Node")):
                for tk in tokens:
                    sub = f"{sw_base}\\{tk}"
                    try:
                        winreg.OpenKey(hv, sub).Close()
                        add_rem("RegKey", "9. Registry Software", "94% TRÙNG KHỚP", f"{hn}:\\{sub}", 0, hn, sub)
                    except OSError:
                        pass
                if safe_vendor:
                    vsub = f"{sw_base}\\{safe_vendor}"
                    try:
                        vk = winreg.OpenKey(hv, vsub)
                        n_s = winreg.QueryInfoKey(vk)[0]
                        if n_s == 0:
                            add_rem("RegKey", "9. Registry Hãng", "90% HÃNG PHÁT HÀNH", f"{hn}:\\{vsub}", 0, hn, vsub)
                        else:
                            for idx_s in range(n_s):
                                sname = winreg.EnumKey(vk, idx_s)
                                if any(sname.lower() == tk.lower() for tk in tokens):
                                    fsub = f"{vsub}\\{sname}"
                                    add_rem("RegKey", "9. Registry Hãng\\App", "96% HÃNG\\SẢN PHẨM", f"{hn}:\\{fsub}", 0, hn, fsub)
                    except OSError:
                        pass

        self.active_remnants[app_id] = remnants
        tot_b = sum(r.size_bytes for r in remnants)
        app.size_bytes = tot_b
        app.size_estimated = False
        self.stream.log("TRUY VẾT", f"Quét 9 tầng: {app.name}", f"{len(remnants)} dấu vết ({format_size(tot_b)} thực chiếm)", "info")
        return [
            {
                "id": r.id,
                "kind": r.kind,
                "scope": r.scope,
                "confidence": r.confidence,
                "size": r.size_bytes,
                "size_text": format_size(r.size_bytes) if r.kind in ("Dir", "File", "Shortcut") else "Registry/OS",
                "display_path": r.display_path,
                "selected": r.selected,
            }
            for r in remnants
        ]

    def _stop_procs_under_dir(self, folder: str):
        if not folder or not is_safe_specific_app_dir(folder):
            return
        ps = (
            "$pre = $env:VX_DIR.TrimEnd('\\') + '\\';"
            "Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith($pre,[StringComparison]::OrdinalIgnoreCase) } | ForEach-Object {"
            " if ($_.ProcessId -ne $PID) { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }"
        )
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=8, env=dict(os.environ, VX_DIR=folder), **NO_WINDOW)
        except Exception:
            pass

    def run_native_uninstall_then_scan(self, app_id: str) -> dict:
        app = self.catalog.get(app_id)
        if not app or app.is_protected:
            return {"ok": False, "msg": "Ứng dụng được Khiên hệ thống khóa cứng bảo vệ.", "remnants": []}
        if app.raw_install_dir:
            self._stop_procs_under_dir(app.raw_install_dir)
        u_str = app.uninstall_string.strip()
        if u_str:
            try:
                m_guid = re.search(r"(\{[0-9A-Fa-f\-]{36}\})", u_str)
                if "msiexec" in u_str.lower() and m_guid:
                    subprocess.run(["msiexec.exe", "/x", m_guid.group(1)], timeout=600)
                else:
                    exe = _extract_exe_from_cmd(u_str)
                    if exe and os.path.isfile(exe):
                        rest = u_str
                        if u_str.startswith('"'):
                            idx = u_str.find('"', 1)
                            rest = u_str[idx + 1:].strip() if idx > 0 else ""
                        else:
                            pos = u_str.lower().find(".exe")
                            rest = u_str[pos + 4:].strip() if pos > 0 else ""
                        cmd = f'"{exe}" {rest}'.strip()
                        subprocess.run(cmd, shell=True, timeout=600)
                time.sleep(0.8)
            except Exception as e:
                self.stream.log("LƯU Ý", f"Bộ gỡ gốc không phản hồi ({e}) -> chuyển quét tàn dư", "", "warn")
        rems = self.scan_remnants(app_id)
        return {"ok": True, "msg": f"Hoàn tất gỡ gốc & tìm thấy {len(rems)} tàn dư còn sót.", "remnants": rems}

    def _export_reg_backup(self, items: List[RemnantItem], app_name: str) -> str:
        reg_items = [r for r in items if r.kind in ("RegKey", "RegValue") and r.reg_hive and r.reg_subkey]
        if not reg_items:
            return ""
        slug = re.sub(r"[^A-Za-z0-9\-_]+", "_", app_name).strip("_") or "app"
        out_reg = os.path.join(BACKUP_DIR, f"uninstall-{slug}-{time.strftime('%Y%m%d-%H%M%S')}.reg")
        lines = ["Windows Registry Editor Version 5.00", f"; VXNQR Smart Cleaner Pro v5.2 Backup: {app_name}", ""]
        seen_k: Set[str] = set()
        for r in reg_items:
            full = ("HKEY_LOCAL_MACHINE\\" if r.reg_hive == "HKLM" else "HKEY_CURRENT_USER\\") + r.reg_subkey
            if full.lower() in seen_k:
                continue
            seen_k.add(full.lower())
            tmp = os.path.join(os.environ.get("TEMP", BACKUP_DIR), f"vx_reg_{os.getpid()}_{len(seen_k)}.reg")
            try:
                subprocess.run(["reg.exe", "export", full, tmp, "/y"], capture_output=True, timeout=10, **NO_WINDOW)
                if os.path.isfile(tmp):
                    with open(tmp, "r", encoding="utf-16", errors="ignore") as fh:
                        for ln in fh:
                            if not ln.startswith("Windows Registry Editor"):
                                lines.append(ln.rstrip("\r\n"))
            except Exception:
                pass
            finally:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
        with open(out_reg, "w", encoding="utf-16") as fh:
            fh.write("\r\n".join(lines) + "\r\n")
        return out_reg

    def wipe_selected_remnants(self, app_id: str, remnant_ids: List[str]) -> dict:
        app = self.catalog.get(app_id)
        if not app or app.is_protected:
            return {"ok": False, "freed": 0, "deleted": 0, "backup": ""}
        all_r = self.active_remnants.get(app_id, [])
        sel_set = set(remnant_ids)
        chosen = [r for r in all_r if r.id in sel_set]
        if not chosen:
            return {"ok": True, "freed": 0, "deleted": 0, "backup": ""}

        bk_file = self._export_reg_backup(chosen, app.name)
        if bk_file:
            self.stream.log("SAO LƯU", "Đã xuất bản sao lưu Registry (.REG) trước khi xóa", os.path.basename(bk_file), "ok")

        freed = 0
        deleted = 0
        for r in chosen:
            try:
                if r.kind == "Dir" and is_safe_specific_app_dir(r.target_path) and os.path.exists(r.target_path):
                    self._stop_procs_under_dir(r.target_path)
                    sz_before = dir_size(r.target_path)
                    if is_reparse_point(r.target_path):
                        os.rmdir(r.target_path)
                    else:
                        shutil.rmtree(r.target_path, onerror=on_rmtree_error)
                    sz_after = dir_size(r.target_path) if os.path.exists(r.target_path) else 0
                    gained = max(0, sz_before - sz_after)
                    freed += gained
                    if not os.path.exists(r.target_path) or gained > 0:
                        deleted += 1
                    self.stream.log("ĐÃ DIỆT", r.target_path, format_size(gained), "ok")
                elif r.kind == "File" and not is_protected_path(r.target_path) and os.path.isfile(r.target_path):
                    sz = physical_file_size(r.target_path)
                    os.remove(r.target_path)
                    if not os.path.exists(r.target_path):
                        freed += sz
                        deleted += 1
                elif r.kind == "Shortcut" and r.target_path.lower().endswith(".lnk") and os.path.isfile(r.target_path):
                    sz = physical_file_size(r.target_path)
                    os.remove(r.target_path)
                    if not os.path.exists(r.target_path):
                        freed += sz
                        deleted += 1
                elif r.kind == "RegKey" and r.reg_hive and r.reg_subkey:
                    full = ("HKLM\\" if r.reg_hive == "HKLM" else "HKCU\\") + r.reg_subkey
                    subprocess.run(["reg.exe", "delete", full, "/f"], capture_output=True, timeout=10, **NO_WINDOW)
                    deleted += 1
                    self.stream.log("ĐÃ DIỆT", f"RegKey: {r.display_path}", "ĐÃ XÓA", "ok")
                elif r.kind == "RegValue" and r.reg_hive and r.reg_subkey and r.reg_value_name:
                    full = ("HKLM\\" if r.reg_hive == "HKLM" else "HKCU\\") + r.reg_subkey
                    subprocess.run(["reg.exe", "delete", full, "/v", r.reg_value_name, "/f"], capture_output=True, timeout=10, **NO_WINDOW)
                    deleted += 1
                elif r.kind == "Task":
                    subprocess.run(["schtasks.exe", "/Delete", "/TN", r.target_path, "/F"], capture_output=True, timeout=10, **NO_WINDOW)
                    deleted += 1
                elif r.kind == "Service":
                    subprocess.run(["sc.exe", "stop", r.target_path], capture_output=True, timeout=10, **NO_WINDOW)
                    subprocess.run(["sc.exe", "delete", r.target_path], capture_output=True, timeout=10, **NO_WINDOW)
                    deleted += 1
            except Exception:
                self.stream.log("BỎ QUA", r.display_path, "Đang khóa", "warn")

        self.active_remnants[app_id] = []
        return {"ok": True, "freed": freed, "deleted": deleted, "backup": bk_file}
