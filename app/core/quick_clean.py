"""Động cơ Dọn Nhanh thông minh v5.0 — 16 nhóm quy tắc chuẩn xác, 0% đếm trùng Temp, khóa cứng AI & tiến trình đang mở."""

import filecmp
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

from .common import (
    LOCAL_APP,
    NO_WINDOW,
    PROG_DATA,
    ROAM_APP,
    USER_HOME,
    WIN_DIR,
    CleanItem,
    RequestStream,
    dedupe_paths,
    dir_size,
    empty_recycle_bin,
    format_size,
    get_running_processes_info,
    is_reparse_point,
    long_path,
    norm_key,
    on_rmtree_error,
    query_recycle_bin,
)
from .shield import is_protected_path, is_safe_quick_target

_VER_DIR_RE = re.compile(r"^(app-|Zalo-)?\d+\.\d+(\.\d+)*$", re.IGNORECASE)
_COPY_RE = re.compile(r"(\s*\(\d+\)|\s*-\s*(copy|bản sao)(\s*\(\d+\))?)$", re.I)
_TEMP_EXT = (".tmp", ".temp", ".part", ".partial", ".crdownload", ".download")
_DUP_SKIP_DIRS = {"node_modules", "target", "venv", ".venv", "__pycache__", "site-packages", "build", "dist"}
_DUP_MIN_BYTES = 1024 ** 2
_DUP_SAMPLE = 64 * 1024

_BROWSER_PROFILE_CACHES = ["Cache", "Code Cache", "GPUCache", "DawnCache", "DawnWebGPUCache", "DawnGraphiteCache"]
_BROWSER_ROOT_CACHES = ["ShaderCache", "GrShaderCache", "GraphiteDawnCache", "component_crx_cache", "extensions_crx_cache"]


@dataclass
class QuickRule:
    id: str
    name: str
    group: str
    default_selected: bool
    description: str = ""
    min_age_hours: float = 0.0
    file_patterns: Optional[List[str]] = None
    is_special: bool = False


@dataclass
class QuickCategoryResult:
    rule: QuickRule
    total_size: int = 0
    file_count: int = 0
    items: List[CleanItem] = field(default_factory=list)
    allowed_bases: List[str] = field(default_factory=list)
    shield_blocked: int = 0
    done: bool = False
    error: str = ""


QUICK_RULES: List[QuickRule] = [
    QuickRule("duplicates", "File trùng trong Downloads & Desktop (giữ bản ngăn nắp)", "File trùng", True,
              "Xác thực 3 lớp (Dung lượng → 64KB mẫu → Full SHA-256 → So từng byte trước khi xóa)"),
    QuickRule("app_old_versions", "Phiên bản phần mềm cũ (Chrome, Edge, CapCut, Discord, Zalo...)", "Bản cập nhật & Bộ cài cũ", True,
              "Chỉ xóa bản cũ hơn khi tiến trình phiên bản đó KHÔNG đang chạy"),
    QuickRule("app_updaters", "Bộ cài cập nhật bỏ quên (GoogleUpdater crx_cache, EdgeUpdate, .nupkg)", "Bản cập nhật & Bộ cài cũ", True,
              "Tự động khóa bảo vệ tuyệt đối các bộ cập nhật công cụ AI/IDE"),
    QuickRule("capcut_junk", "Bộ đệm & tài nguyên tải thừa CapCut (giữ 100% Projects)", "Bản cập nhật & Bộ cài cũ", True),
    QuickRule("browser_cache", "Cache trình duyệt & CRX/Dawn (giữ 100% Cookie, mật khẩu, lịch sử)", "Trình duyệt", True,
              "Tự bỏ qua trình duyệt đang mở để tránh lỗi tab"),
    QuickRule("zalo_cache", "Cache Zalo PC & gói cập nhật đã cài (an toàn)", "Zalo PC", False),
    QuickRule("zalo_media", "Ảnh, video đã xem trong chat Zalo (mở lại sẽ tải lại, tin quá cũ có thể mất)", "Zalo PC", False),
    QuickRule("user_temp", "Tệp tạm người dùng (%TEMP%, lọc AI/DB/*.md & > 6 giờ)", "Hệ thống Windows", True, min_age_hours=6.0),
    QuickRule("windows_temp", "Tệp tạm hệ thống (Windows\\Temp, > 6 giờ)", "Hệ thống Windows", True, min_age_hours=6.0),
    QuickRule("recycle_bin", "Thùng rác Windows (Recycle Bin)", "Hệ thống Windows", True, is_special=True),
    QuickRule("crash_dumps", "Báo cáo lỗi CrashDumps, LiveKernelReports & WER", "Hệ thống Windows", True),
    QuickRule("delivery_opt", "Bộ đệm Windows Update & Delivery Optimization", "Hệ thống Windows", True),
    QuickRule("rdp_shader", "Remote Desktop Bitmap Cache & DirectX Shader Cache cũ", "Hệ thống Windows", True),
    QuickRule("dev_pkg_cache", "Cache tải gói lập trình (NPM, PIP, NuGet, Go, UV)", "Lập trình & AI", False),
    QuickRule("docker_cache", "Rác Docker (Build cache, Container tắt, Volume vô danh)", "Lập trình & AI", False, is_special=True),
    QuickRule("huggingface_cache", "Model AI đã tải về (HuggingFace Hub — hiện tên model)", "Lập trình & AI", False),
]


def _ver_tuple(name: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", name))


def _parse_docker_size(s: str) -> int:
    m = re.search(r"([\d\.]+)\s*([a-zA-Z]+)", s.strip())
    if not m:
        return 0
    val, unit = float(m.group(1)), m.group(2).upper()
    for k, mult in (("TB", 1000 ** 4), ("GB", 1000 ** 3), ("MB", 1000 ** 2), ("KB", 1000), ("B", 1)):
        if unit.startswith(k):
            return int(val * mult)
    return int(val)


def _scan_docker() -> Tuple[int, int, List[CleanItem], str]:
    try:
        out = subprocess.check_output(
            ["docker", "system", "df", "--format", "{{json .}}"],
            text=True,
            timeout=15,
            stderr=subprocess.DEVNULL,
            **NO_WINDOW,
        )
    except FileNotFoundError:
        return 0, 0, [], ""
    except Exception:
        return 0, 0, [], "Docker Desktop chưa mở (mở Docker rồi quét lại)"
    items: List[CleanItem] = []
    tot_sz = 0
    tot_cnt = 0
    try:
        for line in out.strip().splitlines():
            if not line.strip():
                continue
            d = json.loads(line)
            t = d.get("Type", "")
            sz_s = d.get("Size", "0B")
            rec_s = d.get("Reclaimable", "0B")
            rec_b = _parse_docker_size(rec_s.split("(")[0])
            cnt = int(d.get("TotalCount", 0))
            if rec_b > 0:
                tot_sz += rec_b
                tot_cnt += cnt
                lbl = f"Docker {t} [Đang chiếm: {sz_s} · Có thể dọn: {rec_s}]"
                items.append(CleanItem(path=lbl, size=rec_b, category_id="docker_cache", display_name=lbl))
    except Exception:
        pass
    return tot_sz, tot_cnt, items, ""


def _scan_duplicates() -> Tuple[List[CleanItem], List[str]]:
    personal = [os.path.join(USER_HOME, d) for d in ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos")]
    bases = dedupe_paths([p for p in personal if os.path.isdir(p)])
    loose_dirs = {norm_key(os.path.join(USER_HOME, d)) for d in ("Downloads", "Desktop")}
    skip_attr = 0x400 | 0x1000 | 0x40000 | 0x400000

    files: List[Tuple[int, str, float]] = []
    for base in bases:
        stack = [base]
        while stack:
            cur = stack.pop()
            try:
                with os.scandir(cur) as it:
                    entries = list(it)
            except OSError:
                continue
            if any(e.name == ".git" for e in entries):
                continue
            for e in entries:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if getattr(st, "st_file_attributes", 0) & skip_attr:
                    continue
                if e.is_dir(follow_symlinks=False):
                    if e.name not in _DUP_SKIP_DIRS and not e.name.startswith("."):
                        stack.append(e.path)
                elif st.st_size >= _DUP_MIN_BYTES and not e.name.lower().endswith(_TEMP_EXT):
                    if not re.search(r"\.(md|markdown|sqlite3?|db|vhdx?|ini)$", e.name, re.I):
                        files.append((st.st_size, long_path(e.path), st.st_mtime))

    by_size: Dict[int, List[Tuple[int, str, float]]] = {}
    for f in files:
        by_size.setdefault(f[0], []).append(f)

    def _sample(p: str, sz: int) -> bytes:
        h = hashlib.blake2b(digest_size=16)
        with open(p, "rb") as fh:
            for off in (0, sz // 2, max(0, sz - _DUP_SAMPLE)):
                fh.seek(off)
                h.update(fh.read(_DUP_SAMPLE))
        return h.digest()

    def _sha(p: str) -> bytes:
        with open(p, "rb") as fh:
            return hashlib.file_digest(fh, "sha256").digest()

    def _split(grp, key_fn):
        m: Dict[bytes, list] = {}
        for row in grp:
            try:
                m.setdefault(key_fn(row[2]), []).append(row)
            except OSError:
                continue
        return [g for g in m.values() if len(g) > 1]

    items: List[CleanItem] = []
    for sz, grp in by_size.items():
        if len(grp) < 2:
            continue
        cands, seen_ino = [], set()
        for _, p, mt in grp:
            try:
                st = os.stat(p)
            except OSError:
                continue
            key = (st.st_dev, st.st_ino)
            if key not in seen_ino:
                seen_ino.add(key)
                cands.append((mt, len(p), p))
        for g1 in _split(cands, lambda p: _sample(p, sz)):
            for same in _split(g1, _sha):
                same.sort()
                paths = [p for _, _, p in same]
                drop = [
                    p for p in paths
                    if norm_key(os.path.dirname(p)) in loose_dirs
                    or bool(_COPY_RE.search(os.path.splitext(os.path.basename(p))[0]))
                ]
                keepers = [p for p in paths if p not in drop]
                if not keepers:
                    first_clean = next((p for p in drop if not _COPY_RE.search(os.path.splitext(os.path.basename(p))[0])), drop[0])
                    keepers = [first_clean]
                    drop.remove(first_clean)
                keep = keepers[0]
                for p in drop:
                    items.append(CleanItem(
                        path=p,
                        size=sz,
                        category_id="duplicates",
                        is_dir=False,
                        display_name=f"{os.path.basename(p)}  ← trùng với {os.path.basename(keep)}",
                        keep=keep,
                    ))
    return items, bases


def _scan_old_app_versions(running_exes: Set[str]) -> Tuple[List[CleanItem], List[str]]:
    """Quét phiên bản app cũ — CẢI TIẾN HƠN KLEANER: tự kiểm tra tiến trình đang chạy thật & khóa cứng AI/Playwright!"""
    prog = os.environ.get("ProgramFiles", r"C:\Program Files")
    prog86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    containers: List[Tuple[str, str]] = [
        ("CapCut", os.path.join(LOCAL_APP, "CapCut", "Apps")),
        ("Google Chrome (User)", os.path.join(LOCAL_APP, "Google", "Chrome", "Application")),
        ("Google Chrome", os.path.join(prog, "Google", "Chrome", "Application")),
        ("Google Chrome (x86)", os.path.join(prog86, "Google", "Chrome", "Application")),
        ("Microsoft Edge", os.path.join(prog86, "Microsoft", "Edge", "Application")),
        ("Microsoft Edge (x64)", os.path.join(prog, "Microsoft", "Edge", "Application")),
        ("Google Updater", os.path.join(prog86, "Google", "GoogleUpdater")),
        ("Edge Updater", os.path.join(prog86, "Microsoft", "EdgeUpdate")),
    ]
    for root_dir in (LOCAL_APP, os.path.join(LOCAL_APP, "Programs")):
        if os.path.isdir(root_dir):
            try:
                for e in os.scandir(root_dir):
                    if e.is_dir(follow_symlinks=False) and not is_protected_path(e.path):
                        containers.append((e.name, e.path))
            except OSError:
                pass

    items: List[CleanItem] = []
    allowed: List[str] = []
    seen_c: Set[str] = set()

    def _dir_is_in_use(folder: str) -> bool:
        nf = norm_key(folder) + "\\"
        if any(rx.startswith(nf) for rx in running_exes):
            return True
        # Nếu Chrome/Edge đang mở nhưng chưa khởi động lại để nhận bản mới -> giữ nguyên bản cũ đang chạy!
        low = nf
        if "\\google\\chrome\\application\\" in low and any(rx.endswith("\\chrome.exe") for rx in running_exes):
            return True
        if "\\microsoft\\edge\\application\\" in low and any(rx.endswith("\\msedge.exe") for rx in running_exes):
            return True
        return False

    for label, c_path in containers:
        if not os.path.isdir(c_path) or is_protected_path(c_path):
            continue
        nc = norm_key(c_path)
        if nc in seen_c:
            continue
        seen_c.add(nc)
        ver_dirs = []
        try:
            for sub in os.scandir(c_path):
                if sub.is_dir(follow_symlinks=False) and not is_reparse_point(sub.path) and _VER_DIR_RE.match(sub.name):
                    vt = _ver_tuple(sub.name)
                    if vt:
                        try:
                            mt = sub.stat(follow_symlinks=False).st_mtime
                        except OSError:
                            mt = 0.0
                        ver_dirs.append((vt, mt, long_path(sub.path), sub.name))
                elif sub.is_file(follow_symlinks=False) and sub.name.lower() in ("old_chrome.exe", "old_msedge.exe"):
                    if not _dir_is_in_use(c_path):
                        sz = sub.stat(follow_symlinks=False).st_size
                        lp = long_path(sub.path)
                        items.append(CleanItem(lp, sz, "app_old_versions", False, f"{label} — Tệp bản cũ {sub.name}"))
                        allowed.append(lp)
        except OSError:
            continue

        if len(ver_dirs) > 1:
            ver_dirs.sort(key=lambda x: (x[0], x[1]))
            newest = ver_dirs[-1][3]
            for _, _, old_p, old_name in ver_dirs[:-1]:
                if is_protected_path(old_p) or _dir_is_in_use(old_p):
                    continue
                sz = dir_size(old_p)
                if sz > 0:
                    items.append(CleanItem(old_p, sz, "app_old_versions", True, f"{label} — Bản cũ {old_name} (Giữ {newest})"))
                    allowed.append(old_p)
    return items, allowed


def _scan_app_updaters() -> Tuple[List[CleanItem], List[str]]:
    """Quét bộ cài cập nhật thừa nhưng KHÓA CỨNG tuyệt đối các bộ cập nhật AI/IDE."""
    prog86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    items: List[CleanItem] = []
    allowed: List[str] = []

    # 1. GoogleUpdater crx_cache & EdgeUpdate Download/Install
    update_dirs = [
        ("Google Chrome Updater (crx_cache)", os.path.join(prog86, "Google", "GoogleUpdater", "crx_cache")),
        ("Google Update Download", os.path.join(LOCAL_APP, "Google", "Update", "Download")),
        ("Microsoft Edge Updater (Download)", os.path.join(prog86, "Microsoft", "EdgeUpdate", "Download")),
        ("Microsoft Edge Updater (Install)", os.path.join(prog86, "Microsoft", "EdgeUpdate", "Install")),
        ("Microsoft Edge Updater (Local)", os.path.join(LOCAL_APP, "Microsoft", "EdgeUpdate", "Download")),
    ]
    for label, b_dir in update_dirs:
        if not os.path.isdir(b_dir):
            continue
        lb = long_path(b_dir)
        allowed.append(lb)
        try:
            for sub in os.scandir(lb):
                if is_reparse_point(sub.path) or is_protected_path(sub.path):
                    continue
                is_d = sub.is_dir(follow_symlinks=False)
                sz = dir_size(sub.path) if is_d else sub.stat(follow_symlinks=False).st_size
                if sz > 0:
                    items.append(CleanItem(long_path(sub.path), sz, "app_updaters", is_d, f"{label} — {sub.name}"))
        except OSError:
            pass

    # 2. Non-AI *-updater & Squirrel packages/*.nupkg
    if os.path.isdir(LOCAL_APP):
        try:
            for e in os.scandir(LOCAL_APP):
                if not e.is_dir(follow_symlinks=False) or is_reparse_point(e.path) or is_protected_path(e.path):
                    continue
                low = e.name.lower()
                if low.endswith("-updater") or low.endswith(".update") or low == "squirrel-temp":
                    le = long_path(e.path)
                    allowed.append(le)
                    for sub in os.scandir(le):
                        if is_protected_path(sub.path) or is_reparse_point(sub.path):
                            continue
                        is_d = sub.is_dir(follow_symlinks=False)
                        sz = dir_size(sub.path) if is_d else sub.stat(follow_symlinks=False).st_size
                        if sz > 0:
                            items.append(CleanItem(long_path(sub.path), sz, "app_updaters", is_d, f"{e.name} / {sub.name}"))
                pkg_dir = os.path.join(e.path, "packages")
                if low not in ("packages", "microsoft", "temp", "programs") and os.path.isdir(pkg_dir) and not is_protected_path(pkg_dir):
                    lp_dir = long_path(pkg_dir)
                    allowed.append(lp_dir)
                    try:
                        for sub in os.scandir(lp_dir):
                            if sub.is_file(follow_symlinks=False) and sub.name.lower().endswith(".nupkg"):
                                sz = sub.stat(follow_symlinks=False).st_size
                                if sz > 0:
                                    items.append(CleanItem(long_path(sub.path), sz, "app_updaters", False, f"{e.name} — {sub.name}"))
                    except OSError:
                        pass
        except OSError:
            pass
    return items, dedupe_paths(allowed)


def _scan_hf_models() -> Tuple[List[CleanItem], List[str]]:
    hub = os.path.join(USER_HOME, ".cache", "huggingface", "hub")
    if not os.path.isdir(hub):
        return [], []
    hub = long_path(hub)
    items: List[CleanItem] = []
    seen_ino: Set[Tuple[int, int]] = set()

    def _hf_label(folder: str) -> str:
        kind, sep, rest = folder.partition("--")
        return rest.replace("--", "/") + ("" if kind == "models" else f" ({kind})") if sep else folder

    def _once(p: str) -> int:
        try:
            st = os.stat(p, follow_symlinks=False)
        except OSError:
            return 0
        key = (st.st_dev, st.st_ino)
        if os.path.islink(p) or key in seen_ino:
            return 0
        seen_ino.add(key)
        return st.st_size

    shared = os.path.join(hub, "blobs")
    try:
        for e in os.scandir(hub):
            if e.is_dir(follow_symlinks=False) and not e.name.startswith(".") and norm_key(e.path) != norm_key(shared):
                sz = sum(_once(os.path.join(r, f)) for r, _, fs in os.walk(e.path) for f in fs)
                items.append(CleanItem(long_path(e.path), sz, "huggingface_cache", True, _hf_label(e.name)))
        if os.path.isdir(shared):
            for r, _, fs in os.walk(shared):
                for f in fs:
                    p = long_path(os.path.join(r, f))
                    owner = ""
                    try:
                        with open(p.removesuffix(".refs") + ".refs", encoding="utf-8") as fh:
                            owner = fh.readline().split("/")[0].strip()
                    except OSError:
                        pass
                    lbl = _hf_label(owner) if owner else "Blob không rõ model"
                    if owner and not os.path.isdir(os.path.join(hub, owner)):
                        lbl += " · model đã gỡ, còn sót"
                    sz = _once(p)
                    if sz > 0:
                        items.append(CleanItem(p, sz, "huggingface_cache", False, lbl))
    except OSError:
        pass
    return items, [hub]


def _get_rule_bases(rule_id: str, running_names: Set[str]) -> List[str]:
    if rule_id == "capcut_junk":
        ud = os.path.join(LOCAL_APP, "CapCut", "User Data")
        return dedupe_paths([os.path.join(ud, s) for s in ("Cache", "Download", "CEF", "Log", "ByteBench")])

    if rule_id == "browser_cache":
        # Tự bỏ qua trình duyệt đang mở!
        browser_map = [
            ("chrome", ("Google", "Chrome")),
            ("msedge", ("Microsoft", "Edge")),
            ("brave", ("BraveSoftware", "Brave-Browser")),
            ("browser", ("CocCoc", "Browser")),
            ("chromium", ("Chromium",)),
            ("vivaldi", ("Vivaldi",)),
        ]
        bases: List[str] = []
        for proc_name, rel in browser_map:
            if proc_name in running_names:
                continue
            ud = os.path.join(LOCAL_APP, *rel, "User Data")
            if not os.path.isdir(ud):
                continue
            bases += [os.path.join(ud, c) for c in _BROWSER_ROOT_CACHES]
            try:
                for e in os.scandir(ud):
                    if e.is_dir(follow_symlinks=False) and (e.name in ("Default", "Guest Profile", "System Profile") or e.name.startswith("Profile ")):
                        bases += [os.path.join(e.path, c) for c in _BROWSER_PROFILE_CACHES]
            except OSError:
                pass
        if "firefox" not in running_names:
            ff = os.path.join(LOCAL_APP, "Mozilla", "Firefox", "Profiles")
            if os.path.isdir(ff):
                try:
                    bases += [os.path.join(e.path, "cache2") for e in os.scandir(ff) if e.is_dir(follow_symlinks=False)]
                except OSError:
                    pass
        return dedupe_paths(bases)

    if rule_id == "zalo_cache":
        z = os.path.join(ROAM_APP, "ZaloData")
        t = [os.path.join(z, d) for d in ("Cache", "Code Cache", "GPUCache", "DawnCache", "DawnGraphiteCache", "DawnWebGPUCache", os.path.join("media", "update"))]
        t += glob.glob(os.path.join(glob.escape(z), "Partitions", "*", "*Cache"))
        t.append(os.path.join(LOCAL_APP, "ZaloCallCrashDumps"))
        return dedupe_paths(t)

    if rule_id == "zalo_media":
        z = os.path.join(ROAM_APP, "ZaloData")
        dls = glob.glob(os.path.join(glob.escape(z), "media", "*", "ZaloDownloads"))
        t = [os.path.join(d, s) for d in dls for s in ("resource", "picture", "video", "voice", "richThumb", "fileThumb", "Cache")]
        return dedupe_paths(t)

    if rule_id == "user_temp":
        # FIX BUG KLEANER 2×: dedupe_paths dùng GetLongPathNameW nên ADMINI~1 & Administrator gộp làm 1!
        return dedupe_paths([os.environ.get("TEMP", ""), tempfile.gettempdir(), os.path.join(LOCAL_APP, "Temp")])

    if rule_id == "windows_temp":
        return dedupe_paths([os.path.join(WIN_DIR, "Temp")])

    if rule_id == "crash_dumps":
        wer = os.path.join(PROG_DATA, "Microsoft", "Windows", "WER")
        return dedupe_paths([
            os.path.join(LOCAL_APP, "CrashDumps"),
            os.path.join(WIN_DIR, "LiveKernelReports"),
            os.path.join(wer, "ReportArchive"),
            os.path.join(wer, "ReportQueue"),
            os.path.join(wer, "Temp"),
        ])

    if rule_id == "delivery_opt":
        return dedupe_paths([
            os.path.join(WIN_DIR, "SoftwareDistribution", "DeliveryOptimization"),
            os.path.join(WIN_DIR, "Logs", "CBS"),
            os.path.join(WIN_DIR, "Logs", "DISM"),
        ])

    if rule_id == "rdp_shader":
        cands = [os.path.join(LOCAL_APP, "Microsoft", "Terminal Server Client", "Cache")]
        gpu_busy = any(g in running_names for g in ("blender", "obs64", "premiere", "valorant", "cs2", "dota2", "league of legends"))
        if not gpu_busy:
            cands.append(os.path.join(LOCAL_APP, "D3DSCache"))
        return dedupe_paths(cands)

    if rule_id == "dev_pkg_cache":
        return dedupe_paths([
            os.path.join(LOCAL_APP, "npm-cache"),
            os.path.join(ROAM_APP, "npm-cache"),
            os.path.join(LOCAL_APP, "pip", "cache"),
            os.path.join(LOCAL_APP, "NuGet", "v3-cache"),
            os.path.join(LOCAL_APP, "go-build"),
            os.path.join(LOCAL_APP, "uv", "cache"),
        ])

    return []


class QuickCleanerEngine:
    def __init__(self, stream: Optional[RequestStream] = None):
        self.stream = stream or RequestStream()
        self.cancelled = False
        self.results: Dict[str, QuickCategoryResult] = {r.id: QuickCategoryResult(r) for r in QUICK_RULES}

    def cancel(self):
        self.cancelled = True

    def get_rows_summary(self) -> List[dict]:
        return [self._serialize(c) for c in self.results.values()]

    @staticmethod
    def _serialize(c: QuickCategoryResult) -> dict:
        r = c.rule
        return {
            "id": r.id,
            "name": r.name,
            "group": r.group,
            "description": r.description,
            "def": r.default_selected,
            "size": c.total_size,
            "count": c.file_count,
            "items": len(c.items),
            "shield": c.shield_blocked,
            "done": c.done,
            "error": c.error,
        }

    def scan_all(
        self,
        on_status: Optional[Callable[[str], None]] = None,
        on_category_done: Optional[Callable[[dict], None]] = None,
    ) -> bool:
        self.cancelled = False
        self.stream.reset()
        running_names, running_exes = get_running_processes_info()
        self.stream.log("BẮT ĐẦU", f"Quét thông minh 16 danh mục (Khiên 8 lớp BẬT · {len(running_names)} tiến trình đang mở)", "", "info")

        for rule in QUICK_RULES:
            if self.cancelled:
                break
            t0 = time.perf_counter()
            if on_status:
                on_status(f"Đang quét: {rule.name}")
            cat = QuickCategoryResult(rule)

            try:
                if rule.id == "recycle_bin":
                    sz, cnt = query_recycle_bin()
                    cat.total_size, cat.file_count = sz, cnt
                elif rule.id == "docker_cache":
                    sz, cnt, items, err = _scan_docker()
                    cat.total_size, cat.file_count, cat.items, cat.error = sz, cnt, items, err
                elif rule.id == "duplicates":
                    items, bases = _scan_duplicates()
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.file_count = len(items)
                elif rule.id == "app_old_versions":
                    items, bases = _scan_old_app_versions(running_exes)
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.file_count = len(items)
                elif rule.id == "app_updaters":
                    items, bases = _scan_app_updaters()
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.file_count = len(items)
                elif rule.id == "huggingface_cache":
                    items, bases = _scan_hf_models()
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.file_count = len(items)
                else:
                    bases = _get_rule_bases(rule.id, running_names)
                    cat.allowed_bases = bases
                    now = time.time()
                    min_sec = rule.min_age_hours * 3600.0
                    for b in bases:
                        if self.cancelled:
                            break
                        self._walk_base(b, b, rule, cat, now, min_sec)
            except Exception as e:
                cat.error = str(e)

            cat.done = True
            self.results[rule.id] = cat
            ms = int((time.perf_counter() - t0) * 1000)
            badge = "SẠCH 0B" if cat.total_size == 0 else "PHÁT HIỆN"
            tone = "muted" if cat.total_size == 0 else "ok"
            note = f"{format_size(cat.total_size)} ({cat.file_count} mục · {ms}ms)"
            if cat.shield_blocked > 0:
                note += f" · Khiên chặn {cat.shield_blocked}"
            self.stream.log(badge, rule.name, note, tone)
            if on_category_done:
                on_category_done(self._serialize(cat))

        return self.cancelled

    def _walk_base(self, root_base: str, cur_dir: str, rule: QuickRule, cat: QuickCategoryResult, now: float, min_sec: float):
        if self.cancelled or is_reparse_point(cur_dir):
            return
        try:
            with os.scandir(cur_dir) as it:
                for e in it:
                    if self.cancelled:
                        break
                    ep = e.path
                    if is_protected_path(ep):
                        cat.shield_blocked += 1
                        continue
                    try:
                        if e.is_file(follow_symlinks=False):
                            if rule.file_patterns and not any(fnmatch.fnmatch(e.name.lower(), p.lower()) for p in rule.file_patterns):
                                continue
                            st = e.stat(follow_symlinks=False)
                            if min_sec and (now - st.st_mtime) < min_sec:
                                continue
                            sz = st.st_size
                            cat.total_size += sz
                            cat.file_count += 1
                            cat.items.append(CleanItem(long_path(ep), sz, rule.id, False))
                        elif e.is_dir(follow_symlinks=False) and not is_reparse_point(ep):
                            self._walk_base(root_base, ep, rule, cat, now, min_sec)
                    except OSError:
                        continue
        except OSError:
            pass

    def get_category_items(self, rule_id: str) -> List[dict]:
        cat = self.results.get(rule_id)
        if not cat:
            return []
        grouped: Dict[str, dict] = {}
        for i in cat.items:
            named = i.display_name != os.path.basename(i.path)
            key = i.display_name if named else i.path
            row = grouped.setdefault(key, {"path": i.path, "name": i.display_name, "size": 0, "n": 0})
            row["size"] += i.size
            row["n"] += 1
        out = sorted(grouped.values(), key=lambda x: -x["size"])[:300]
        for x in out:
            if x["n"] > 1:
                x["path"] = f"{x['n']} tệp"
        return out

    def clean_selected(
        self,
        selected_ids: List[str],
        on_progress: Optional[Callable[[float, str], None]] = None,
    ) -> dict:
        self.cancelled = False
        summary = {"freed_bytes": 0, "deleted_files": 0, "skipped_files": 0}
        sel_set = set(selected_ids)
        cats = [c for c in self.results.values() if c.rule.id in sel_set]
        total_steps = sum(len(c.items) for c in cats if c.rule.id not in ("recycle_bin", "docker_cache"))
        step = 0

        for cat in cats:
            if self.cancelled:
                break
            rid = cat.rule.id
            if rid == "recycle_bin":
                if on_progress:
                    on_progress(0.92, "Đang làm sạch Thùng rác Windows...")
                if empty_recycle_bin():
                    summary["freed_bytes"] += cat.total_size
                    summary["deleted_files"] += max(1, cat.file_count)
                    self.stream.log("ĐÃ DỌN", "Thùng rác Windows (Recycle Bin)", format_size(cat.total_size), "ok")
                continue

            if rid == "docker_cache":
                if on_progress:
                    on_progress(0.95, "Đang chạy docker system prune & builder prune...")
                before = _scan_docker()[0]
                for cmd in (["docker", "system", "prune", "--volumes", "-f"], ["docker", "builder", "prune", "-af"]):
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300, **NO_WINDOW)
                after = _scan_docker()[0]
                gained = max(0, before - after)
                summary["freed_bytes"] += gained
                summary["deleted_files"] += 1
                self.stream.log("ĐÃ DỌN", "Dữ liệu rác Docker", format_size(gained), "ok")
                continue

            if rid == "duplicates":
                for it in cat.items:
                    if self.cancelled:
                        break
                    step += 1
                    if on_progress and step % 5 == 0:
                        on_progress(step / max(1, total_steps), f"Xác thực từng byte & xóa trùng: {os.path.basename(it.path)}")
                    try:
                        same = (
                            it.keep
                            and it.keep != it.path
                            and is_safe_quick_target(it.path, cat.allowed_bases, allow_personal_dup=True)
                            and os.path.isfile(it.path)
                            and os.path.isfile(it.keep)
                            and filecmp.cmp(it.path, it.keep, shallow=False)
                        )
                        if not same:
                            summary["skipped_files"] += 1
                            continue
                        os.remove(it.path)
                        summary["freed_bytes"] += it.size
                        summary["deleted_files"] += 1
                    except OSError:
                        summary["skipped_files"] += 1
                self.stream.log("ĐÃ DỌN", cat.rule.name, f"Xóa trùng an toàn", "ok")
                continue

            cat_freed = 0
            for it in cat.items:
                if self.cancelled:
                    break
                step += 1
                if on_progress and (step % 25 == 0 or step == total_steps):
                    on_progress(step / max(1, total_steps), f"Đang dọn ({step:,}/{total_steps:,}): {os.path.basename(it.path)}")
                if not is_safe_quick_target(it.path, cat.allowed_bases):
                    summary["skipped_files"] += 1
                    continue
                try:
                    if os.path.exists(it.path):
                        if it.is_dir and os.path.isdir(it.path):
                            shutil.rmtree(it.path, onerror=on_rmtree_error)
                            if os.path.exists(it.path):
                                summary["skipped_files"] += 1
                                continue
                        else:
                            try:
                                os.chmod(it.path, stat.S_IWRITE)
                            except OSError:
                                pass
                            os.remove(it.path)
                    cat_freed += it.size
                    summary["freed_bytes"] += it.size
                    summary["deleted_files"] += 1
                except OSError:
                    summary["skipped_files"] += 1

            self.stream.log("ĐÃ DỌN", cat.rule.name, format_size(cat_freed), "ok")

        return summary
