"""Động cơ Dọn Nhanh thông minh v5.2 — 18 nhóm quy tắc chuẩn byte vật lý trên ổ (0% GB ảo Sparse/WOF/Cloud/Hardlink), soi chi tiết từng tệp & bỏ chọn lẻ."""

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
    CLOUD_PLACEHOLDER_ATTRS,
    FILE_ATTR_REPARSE,
    LOCAL_APP,
    NO_WINDOW,
    PROG_DATA,
    ROAM_APP,
    SYS_DRIVE,
    USER_HOME,
    WIN_DIR,
    CleanItem,
    RequestStream,
    dedupe_paths,
    dir_size_details,
    empty_recycle_bin,
    enumerate_recycle_bin_items,
    format_size,
    get_running_processes_info,
    is_reparse_point,
    long_path,
    norm_key,
    on_rmtree_error,
    physical_file_size,
    query_recycle_bin,
    short_path,
)
from .shield import is_protected_path, is_safe_quick_target

_VER_DIR_RE = re.compile(r"^(app-|Zalo-)?\d+\.\d+(\.\d+)*$", re.IGNORECASE)
_COPY_RE = re.compile(r"(\s*\(\d+\)|\s*-\s*(copy|bản sao)(\s*\(\d+\))?)$", re.I)
_TEMP_EXT = (".tmp", ".temp", ".part", ".partial", ".crdownload", ".download")
_DUP_SKIP_DIRS = {"node_modules", "target", "venv", ".venv", "__pycache__", "site-packages", "build", "dist"}
_DUP_MIN_BYTES = 1024 ** 2
_DUP_SAMPLE = 64 * 1024
_UPDATER_MIN_BYTES = 32 * 1024  # Bỏ qua tệp trạng thái vài chục byte không đáng kể

_BROWSER_PROFILE_CACHES = [
    os.path.join("Cache", "Cache_Data"),
    "Cache",
    "Code Cache",
    "GPUCache",
    "DawnCache",
    "DawnWebGPUCache",
    "DawnGraphiteCache",
    os.path.join("Service Worker", "CacheStorage"),
    os.path.join("Service Worker", "ScriptCache"),
]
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
    check_hardlinks: bool = False


@dataclass
class QuickCategoryResult:
    rule: QuickRule
    total_size: int = 0       # Exact PHYSICAL freeable bytes on disk
    logical_size: int = 0     # Nominal EOF bytes before Sparse/Compression/Hardlink deduction
    phantom_bytes: int = 0    # Excluded phantom bytes (Sparse holes + external shared Hardlinks)
    file_count: int = 0
    items: List[CleanItem] = field(default_factory=list)
    allowed_bases: List[str] = field(default_factory=list)
    shield_blocked: int = 0
    done: bool = False
    error: str = ""


QUICK_RULES: List[QuickRule] = [
    QuickRule("duplicates", "File trùng trong Downloads & Desktop (giữ bản ngăn nắp)", "File trùng", True,
              "Xác thực 3 lớp SHA-256 + so từng byte trước khi xóa · đo đúng byte vật lý"),
    QuickRule("app_old_versions", "Phiên bản phần mềm cũ (Chrome, Edge, CapCut, Discord, Zalo...)", "Bản cập nhật & Bộ cài cũ", True,
              "Chỉ xóa bản cũ hơn khi tiến trình phiên bản đó KHÔNG đang chạy"),
    QuickRule("app_updaters", "Bộ cài cập nhật bỏ quên (GoogleUpdater crx_cache, EdgeUpdate, .nupkg)", "Bản cập nhật & Bộ cài cũ", True,
              "Tự động khóa bảo vệ tuyệt đối các bộ cập nhật công cụ AI/IDE"),
    QuickRule("capcut_junk", "Bộ đệm & tài nguyên tải thừa CapCut (giữ 100% Projects)", "Bản cập nhật & Bộ cài cũ", True),
    QuickRule("browser_cache", "Cache trình duyệt & CRX/Dawn (giữ 100% Cookie, mật khẩu, lịch sử)", "Trình duyệt", True,
              "Tự bỏ qua trình duyệt đang mở để tránh lỗi phiên làm việc"),
    QuickRule("desktop_app_cache", "Cache ứng dụng Desktop (Discord, Teams, Slack, Spotify, Steam...)", "Trình duyệt", True,
              "Tự bỏ qua ứng dụng đang mở · giữ nguyên đăng nhập & cài đặt"),
    QuickRule("zalo_cache", "Cache Zalo PC & gói cập nhật đã cài (an toàn)", "Zalo PC", False),
    QuickRule("zalo_media", "Ảnh, video đã xem trong chat Zalo (mở lại sẽ tải lại, tin quá cũ có thể mất)", "Zalo PC", False),
    QuickRule("user_temp", "Tệp tạm người dùng (%TEMP%, lọc AI/DB/*.md & > 6 giờ)", "Hệ thống Windows", True, min_age_hours=6.0),
    QuickRule("windows_temp", "Tệp tạm hệ thống (Windows\\Temp, > 6 giờ)", "Hệ thống Windows", True, min_age_hours=6.0),
    QuickRule("recycle_bin", "Thùng rác Windows (Recycle Bin — soi từng tệp gốc)", "Hệ thống Windows", True, is_special=True),
    QuickRule("crash_dumps", "Báo cáo lỗi CrashDumps, LiveKernelReports & WER", "Hệ thống Windows", True),
    QuickRule("delivery_opt", "Bộ đệm Windows Update & Delivery Optimization (đo thực chiếm Sparse)", "Hệ thống Windows", True,
              "Khử sạch dung lượng ảo của tệp tải dở Sparse content.bin"),
    QuickRule("rdp_shader", "Remote Desktop Bitmap Cache & DirectX Shader Cache cũ", "Hệ thống Windows", True),
    QuickRule("gpu_driver_cache", "Bộ cài Driver giải nén & GPU Cache cũ (NVIDIA / AMD / Intel)", "Hệ thống Windows", True,
              "Tự bỏ qua khi đang mở Game / OBS / Premiere / Blender"),
    QuickRule("dev_pkg_cache", "Cache tải gói lập trình (NPM, PIP, NuGet, Go, UV — lọc Hardlink)", "Lập trình & AI", False,
              "Tự trừ các tệp Hardlink đang dùng chung với .venv / dự án để không báo GB ảo", check_hardlinks=True),
    QuickRule("docker_cache", "Rác Docker (Build cache, Container tắt, Volume vô danh)", "Lập trình & AI", False, is_special=True),
    QuickRule("huggingface_cache", "Model AI đã tải về (HuggingFace Hub — hiện tên model)", "Lập trình & AI", False, check_hardlinks=True),
]


def _ver_tuple(name: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", name))


def _parse_docker_size(s: str) -> int:
    m = re.search(r"([\d\.]+)\s*([a-zA-Z]+)", s.strip())
    if not m:
        return 0
    val, unit = float(m.group(1)), m.group(2).upper()
    # Phân biệt chuẩn GiB/MiB nhị phân và GB/MB thập phân của Docker CLI
    for k, mult in (
        ("TIB", 1024 ** 4), ("TB", 1000 ** 4),
        ("GIB", 1024 ** 3), ("GB", 1000 ** 3),
        ("MIB", 1024 ** 2), ("MB", 1000 ** 2),
        ("KIB", 1024), ("KB", 1000), ("B", 1),
    ):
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
            sz_b = _parse_docker_size(str(d.get("Size", "0B")).split("(")[0])
            rec_b = _parse_docker_size(str(d.get("Reclaimable", "0B")).split("(")[0])
            cnt = int(d.get("TotalCount", 0))
            if rec_b > 0:
                tot_sz += rec_b
                tot_cnt += max(1, cnt)
                # Hiển thị đồng nhất hệ nhị phân Windows (format_size) để không lệch giữa 1.5GB và 1.39 GB!
                lbl = f"Docker {t} (Đang chiếm {format_size(sz_b)} · Dọn được {format_size(rec_b)})"
                items.append(CleanItem(
                    path=f"docker://{t.lower()}",
                    size=rec_b,
                    logical_size=rec_b,
                    category_id="docker_cache",
                    display_name=lbl,
                    file_count=max(1, cnt),
                    source_label="Docker Engine",
                ))
    except Exception:
        pass
    return tot_sz, tot_cnt, items, ""


def _scan_duplicates(global_inodes: Set[Tuple[int, int]]) -> Tuple[List[CleanItem], List[str]]:
    personal = [os.path.join(USER_HOME, d) for d in ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos")]
    bases = dedupe_paths([p for p in personal if os.path.isdir(p)])
    loose_dirs = {norm_key(os.path.join(USER_HOME, d)) for d in ("Downloads", "Desktop")}
    skip_attr = FILE_ATTR_REPARSE | CLOUD_PLACEHOLDER_ATTRS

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
                        files.append((int(st.st_size), long_path(e.path), st.st_mtime))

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
        inode_info: Dict[str, Tuple[int, int, int, float]] = {}
        for _, p, mt in grp:
            try:
                lst = os.lstat(p)
            except OSError:
                continue
            key = (lst.st_dev, lst.st_ino)
            # Hai đường dẫn trỏ cùng 1 Hardlink inode thì xóa 1 bản không giải phóng byte nào -> loại ngay!
            if key in seen_ino or key in global_inodes:
                continue
            seen_ino.add(key)
            psz = physical_file_size(p, lst)
            if psz <= 0:
                continue
            inode_info[p] = (psz, int(lst.st_nlink or 1), int(lst.st_size), mt)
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
                    psz, nlink, lsz, mt = inode_info[p]
                    if nlink > 1:
                        continue
                    src_dir = os.path.basename(os.path.dirname(p)) or "Downloads"
                    items.append(CleanItem(
                        path=p,
                        size=psz,
                        logical_size=lsz,
                        category_id="duplicates",
                        is_dir=False,
                        display_name=f"{os.path.basename(p)}  (giữ bản gốc tại {short_path(keep)})",
                        keep=keep,
                        file_count=1,
                        source_label=f"Thư mục {src_dir}",
                        mtime=mt,
                    ))
    return items, bases


def _scan_old_app_versions(
    running_exes: Set[str],
    global_paths: Set[str],
    global_inodes: Set[Tuple[int, int]],
) -> Tuple[List[CleanItem], List[str], int, int]:
    """Quét phiên bản app cũ — đo đúng byte vật lý, tự kiểm tra tiến trình đang chạy thật & khóa cứng AI/Playwright."""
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
    tot_logical = 0
    tot_phantom = 0

    def _dir_is_in_use(folder: str) -> bool:
        nf = norm_key(folder) + "\\"
        if any(rx.startswith(nf) for rx in running_exes):
            return True
        if "\\google\\chrome\\application\\" in nf and any(rx.endswith("\\chrome.exe") for rx in running_exes):
            return True
        if "\\microsoft\\edge\\application\\" in nf and any(rx.endswith("\\msedge.exe") for rx in running_exes):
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
                        lp = long_path(sub.path)
                        nk = os.path.normcase(lp)
                        if nk in global_paths:
                            continue
                        st = sub.stat(follow_symlinks=False)
                        lsz = int(st.st_size)
                        psz = physical_file_size(lp, st)
                        if psz >= _UPDATER_MIN_BYTES:
                            global_paths.add(nk)
                            tot_logical += lsz
                            tot_phantom += max(0, lsz - psz)
                            items.append(CleanItem(
                                lp, psz, "app_old_versions", False,
                                f"{label} — Tệp bản cũ {sub.name}",
                                logical_size=lsz, file_count=1, source_label=label, mtime=st.st_mtime,
                            ))
                            allowed.append(lp)
        except OSError:
            continue

        if len(ver_dirs) > 1:
            ver_dirs.sort(key=lambda x: (x[0], x[1]))
            newest = ver_dirs[-1][3]
            for _, mt, old_p, old_name in ver_dirs[:-1]:
                nk = os.path.normcase(old_p)
                if nk in global_paths or is_protected_path(old_p) or _dir_is_in_use(old_p):
                    continue
                psz, lsz, fcnt, hl_sh = dir_size_details(old_p, seen_inodes=global_inodes, check_external_hardlinks=True)
                if psz >= 65536:
                    global_paths.add(nk)
                    tot_logical += lsz
                    tot_phantom += max(0, lsz - psz) + hl_sh
                    items.append(CleanItem(
                        old_p, psz, "app_old_versions", True,
                        f"{label} — Bản cũ {old_name} (Giữ {newest})",
                        logical_size=lsz, file_count=max(1, fcnt), source_label=label, mtime=mt,
                    ))
                    allowed.append(old_p)
    return items, allowed, tot_logical, tot_phantom


def _scan_app_updaters(
    global_paths: Set[str],
    global_inodes: Set[Tuple[int, int]],
) -> Tuple[List[CleanItem], List[str], int, int]:
    """Quét bộ cài cập nhật thừa theo byte vật lý, chống đếm trùng với app_old_versions & khóa cứng AI/IDE."""
    prog86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    items: List[CleanItem] = []
    allowed: List[str] = []
    tot_logical = 0
    tot_phantom = 0

    def _is_already_claimed(p: str) -> bool:
        nk = os.path.normcase(p)
        return any(nk == g or nk.startswith(g + "\\") or g.startswith(nk + "\\") for g in global_paths)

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
                lp = long_path(sub.path)
                if _is_already_claimed(lp):
                    continue
                is_d = sub.is_dir(follow_symlinks=False)
                st = sub.stat(follow_symlinks=False)
                if is_d:
                    psz, lsz, fcnt, hl_sh = dir_size_details(lp, seen_inodes=global_inodes, check_external_hardlinks=True)
                else:
                    lsz = int(st.st_size)
                    psz = physical_file_size(lp, st)
                    fcnt, hl_sh = 1, 0
                if psz >= _UPDATER_MIN_BYTES:
                    global_paths.add(os.path.normcase(lp))
                    tot_logical += lsz
                    tot_phantom += max(0, lsz - psz) + hl_sh
                    items.append(CleanItem(
                        lp, psz, "app_updaters", is_d, f"{label} — {sub.name}",
                        logical_size=lsz, file_count=max(1, fcnt), source_label=label, mtime=st.st_mtime,
                    ))
        except OSError:
            pass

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
                        lp = long_path(sub.path)
                        if _is_already_claimed(lp):
                            continue
                        is_d = sub.is_dir(follow_symlinks=False)
                        st = sub.stat(follow_symlinks=False)
                        if is_d:
                            psz, lsz, fcnt, hl_sh = dir_size_details(lp, seen_inodes=global_inodes, check_external_hardlinks=True)
                        else:
                            lsz = int(st.st_size)
                            psz = physical_file_size(lp, st)
                            fcnt, hl_sh = 1, 0
                        if psz >= _UPDATER_MIN_BYTES:
                            global_paths.add(os.path.normcase(lp))
                            tot_logical += lsz
                            tot_phantom += max(0, lsz - psz) + hl_sh
                            items.append(CleanItem(
                                lp, psz, "app_updaters", is_d, f"{e.name} / {sub.name}",
                                logical_size=lsz, file_count=max(1, fcnt), source_label=e.name, mtime=st.st_mtime,
                            ))
                pkg_dir = os.path.join(e.path, "packages")
                if low not in ("packages", "microsoft", "temp", "programs") and os.path.isdir(pkg_dir) and not is_protected_path(pkg_dir):
                    lp_dir = long_path(pkg_dir)
                    allowed.append(lp_dir)
                    try:
                        for sub in os.scandir(lp_dir):
                            if sub.is_file(follow_symlinks=False) and sub.name.lower().endswith(".nupkg"):
                                lp = long_path(sub.path)
                                if _is_already_claimed(lp):
                                    continue
                                st = sub.stat(follow_symlinks=False)
                                lsz = int(st.st_size)
                                psz = physical_file_size(lp, st)
                                if psz >= _UPDATER_MIN_BYTES:
                                    global_paths.add(os.path.normcase(lp))
                                    tot_logical += lsz
                                    tot_phantom += max(0, lsz - psz)
                                    items.append(CleanItem(
                                        lp, psz, "app_updaters", False, f"{e.name} — {sub.name}",
                                        logical_size=lsz, file_count=1, source_label=f"{e.name} (Squirrel)", mtime=st.st_mtime,
                                    ))
                    except OSError:
                        pass
        except OSError:
            pass
    return items, dedupe_paths(allowed), tot_logical, tot_phantom


def _scan_hf_models(global_inodes: Set[Tuple[int, int]]) -> Tuple[List[CleanItem], List[str], int, int]:
    hub = os.path.join(USER_HOME, ".cache", "huggingface", "hub")
    if not os.path.isdir(hub):
        return [], [], 0, 0
    hub = long_path(hub)
    items: List[CleanItem] = []
    tot_logical = 0
    tot_phantom = 0

    def _hf_label(folder: str) -> str:
        kind, sep, rest = folder.partition("--")
        return rest.replace("--", "/") + ("" if kind == "models" else f" ({kind})") if sep else folder

    shared = os.path.join(hub, "blobs")
    try:
        for e in os.scandir(hub):
            if e.is_dir(follow_symlinks=False) and not e.name.startswith(".") and norm_key(e.path) != norm_key(shared):
                lp = long_path(e.path)
                psz, lsz, fcnt, hl_sh = dir_size_details(lp, seen_inodes=global_inodes, check_external_hardlinks=True)
                if psz > 0:
                    tot_logical += lsz
                    tot_phantom += max(0, lsz - psz) + hl_sh
                    try:
                        mt = e.stat(follow_symlinks=False).st_mtime
                    except OSError:
                        mt = 0.0
                    lbl = _hf_label(e.name)
                    items.append(CleanItem(
                        lp, psz, "huggingface_cache", True, lbl,
                        logical_size=lsz, file_count=max(1, fcnt), source_label=f"Model {lbl}", mtime=mt,
                    ))
        if os.path.isdir(shared):
            for r, _, fs in os.walk(shared):
                for f in fs:
                    p = long_path(os.path.join(r, f))
                    try:
                        lst = os.lstat(p)
                    except OSError:
                        continue
                    key = (lst.st_dev, lst.st_ino)
                    if os.path.islink(p) or key in global_inodes:
                        continue
                    global_inodes.add(key)
                    lsz = int(lst.st_size)
                    psz = physical_file_size(p, lst)
                    if psz <= 0:
                        continue
                    tot_logical += lsz
                    tot_phantom += max(0, lsz - psz)
                    owner = ""
                    try:
                        with open(p.removesuffix(".refs") + ".refs", encoding="utf-8") as fh:
                            owner = fh.readline().split("/")[0].strip()
                    except OSError:
                        pass
                    lbl = _hf_label(owner) if owner else "Blob không rõ model"
                    if owner and not os.path.isdir(os.path.join(hub, owner)):
                        lbl += " · model đã gỡ, còn sót"
                    items.append(CleanItem(
                        p, psz, "huggingface_cache", False, lbl,
                        logical_size=lsz, file_count=1, source_label=lbl, mtime=lst.st_mtime,
                    ))
    except OSError:
        pass
    return items, [hub], tot_logical, tot_phantom


def _get_labeled_rule_bases(rule_id: str, running_names: Set[str]) -> List[Tuple[str, str]]:
    """Trả về danh sách (nhãn_thư_mục_nguồn_dễ_hiểu, đường_dẫn_đã_chuẩn_hóa_không_lồng_nhau)."""
    raw_pairs: List[Tuple[str, str]] = []

    if rule_id == "capcut_junk":
        ud = os.path.join(LOCAL_APP, "CapCut", "User Data")
        for s in ("Cache", "Download", "CEF", "Log", "ByteBench"):
            raw_pairs.append((f"CapCut ({s})", os.path.join(ud, s)))

    elif rule_id == "browser_cache":
        browser_map = [
            ("chrome", "Google Chrome", (LOCAL_APP, "Google", "Chrome", "User Data")),
            ("msedge", "Microsoft Edge", (LOCAL_APP, "Microsoft", "Edge", "User Data")),
            ("brave", "Brave Browser", (LOCAL_APP, "BraveSoftware", "Brave-Browser", "User Data")),
            ("browser", "Cốc Cốc", (LOCAL_APP, "CocCoc", "Browser", "User Data")),
            ("chromium", "Chromium", (LOCAL_APP, "Chromium", "User Data")),
            ("vivaldi", "Vivaldi", (LOCAL_APP, "Vivaldi", "User Data")),
            ("opera", "Opera", (LOCAL_APP, "Opera Software", "Opera Stable")),
            ("opera", "Opera GX", (LOCAL_APP, "Opera Software", "Opera GX Stable")),
        ]
        for proc_name, b_label, segs in browser_map:
            if proc_name in running_names:
                continue
            ud = os.path.join(*segs)
            if not os.path.isdir(ud):
                continue
            for c in _BROWSER_ROOT_CACHES:
                raw_pairs.append((f"{b_label} ({c})", os.path.join(ud, c)))
            for c in _BROWSER_PROFILE_CACHES:
                p_direct = os.path.join(ud, c)
                if os.path.isdir(p_direct):
                    raw_pairs.append((f"{b_label}", p_direct))
            try:
                for e in os.scandir(ud):
                    if e.is_dir(follow_symlinks=False) and (e.name in ("Default", "Guest Profile", "System Profile") or e.name.startswith("Profile ")):
                        for c in _BROWSER_PROFILE_CACHES:
                            # Tránh lồng Cache\Cache_Data và Cache cùng lúc
                            if c == "Cache" and os.path.isdir(os.path.join(e.path, "Cache", "Cache_Data")):
                                continue
                            raw_pairs.append((f"{b_label} · {e.name}", os.path.join(e.path, c)))
            except OSError:
                pass
        if "firefox" not in running_names:
            ff = os.path.join(LOCAL_APP, "Mozilla", "Firefox", "Profiles")
            if os.path.isdir(ff):
                try:
                    for e in os.scandir(ff):
                        if e.is_dir(follow_symlinks=False):
                            raw_pairs.append((f"Firefox · {e.name}", os.path.join(e.path, "cache2")))
                except OSError:
                    pass

    elif rule_id == "desktop_app_cache":
        prog86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        app_targets = [
            ("discord", "Discord Cache", os.path.join(ROAM_APP, "discord", "Cache", "Cache_Data")),
            ("discord", "Discord Code/GPU Cache", os.path.join(ROAM_APP, "discord", "Code Cache")),
            ("discord", "Discord Code/GPU Cache", os.path.join(ROAM_APP, "discord", "GPUCache")),
            ("slack", "Slack Cache", os.path.join(ROAM_APP, "Slack", "Cache", "Cache_Data")),
            ("slack", "Slack Code Cache", os.path.join(ROAM_APP, "Slack", "Code Cache")),
            ("ms-teams", "Microsoft Teams Cache", os.path.join(LOCAL_APP, "Packages", "MSTeams_8wekyb3d8bbwe", "LocalCache", "Microsoft", "MSTeams", "EBWebView", "Default", "Cache", "Cache_Data")),
            ("teams", "Teams Classic Cache", os.path.join(ROAM_APP, "Microsoft", "Teams", "Cache")),
            ("spotify", "Spotify Data Cache", os.path.join(LOCAL_APP, "Spotify", "Data")),
            ("steam", "Steam HTTP Cache", os.path.join(prog86, "Steam", "appcache", "httpcache")),
            ("steam", "Steam HTML Cache", os.path.join(LOCAL_APP, "Steam", "htmlcache", "Cache", "Cache_Data")),
            ("tiktok live studio", "TikTok LIVE Cache", os.path.join(ROAM_APP, "TikTok LIVE Studio", "gecko_cache")),
        ]
        for proc, lbl, p in app_targets:
            if proc not in running_names:
                raw_pairs.append((lbl, p))

    elif rule_id == "zalo_cache":
        z = os.path.join(ROAM_APP, "ZaloData")
        for d in ("Cache", "Code Cache", "GPUCache", "DawnCache", "DawnGraphiteCache", "DawnWebGPUCache"):
            raw_pairs.append((f"ZaloData ({d})", os.path.join(z, d)))
        raw_pairs.append(("Zalo Gói cập nhật cũ", os.path.join(z, "media", "update")))
        for gp in glob.glob(os.path.join(glob.escape(z), "Partitions", "*", "*Cache")):
            raw_pairs.append(("Zalo Partition Cache", gp))
        raw_pairs.append(("Zalo Call CrashDumps", os.path.join(LOCAL_APP, "ZaloCallCrashDumps")))

    elif rule_id == "zalo_media":
        z = os.path.join(ROAM_APP, "ZaloData")
        dls = glob.glob(os.path.join(glob.escape(z), "media", "*", "ZaloDownloads"))
        for d in dls:
            for s in ("picture", "video", "voice", "resource", "richThumb", "fileThumb", "Cache"):
                raw_pairs.append((f"ZaloDownloads ({s})", os.path.join(d, s)))

    elif rule_id == "user_temp":
        for p in (os.environ.get("TEMP", ""), tempfile.gettempdir(), os.path.join(LOCAL_APP, "Temp")):
            raw_pairs.append(("User Temp (%TEMP%)", p))

    elif rule_id == "windows_temp":
        raw_pairs.append(("Windows\\Temp", os.path.join(WIN_DIR, "Temp")))
        raw_pairs.append(("Windows\\SystemTemp", os.path.join(WIN_DIR, "SystemTemp")))
        raw_pairs.append(("SYSTEM Profile Temp", os.path.join(WIN_DIR, "System32", "config", "systemprofile", "AppData", "Local", "Temp")))

    elif rule_id == "crash_dumps":
        wer = os.path.join(PROG_DATA, "Microsoft", "Windows", "WER")
        u_wer = os.path.join(LOCAL_APP, "Microsoft", "Windows", "WER")
        raw_pairs += [
            ("User CrashDumps", os.path.join(LOCAL_APP, "CrashDumps")),
            ("Windows LiveKernelReports", os.path.join(WIN_DIR, "LiveKernelReports")),
            ("Windows Minidump", os.path.join(WIN_DIR, "Minidump")),
            ("WER System Archive", os.path.join(wer, "ReportArchive")),
            ("WER System Queue", os.path.join(wer, "ReportQueue")),
            ("WER System Temp", os.path.join(wer, "Temp")),
            ("WER User Archive", os.path.join(u_wer, "ReportArchive")),
            ("WER User Queue", os.path.join(u_wer, "ReportQueue")),
        ]

    elif rule_id == "delivery_opt":
        wu_busy = any(p in running_names for p in ("setuphost", "tiworker", "msiexec", "trustedinstaller"))
        # Kho Delivery Optimization thật sự trên Windows 10/11 (chứa các tệp Sparse content.bin hàng GB!)
        raw_pairs.append((
            "Delivery Optimization Cache (NetworkService)",
            os.path.join(WIN_DIR, "ServiceProfiles", "NetworkService", "AppData", "Local", "Microsoft", "Windows", "DeliveryOptimization", "Cache"),
        ))
        raw_pairs.append((
            "SoftwareDistribution DeliveryOptimization",
            os.path.join(WIN_DIR, "SoftwareDistribution", "DeliveryOptimization"),
        ))
        if not wu_busy:
            raw_pairs.append(("Windows Update Download", os.path.join(WIN_DIR, "SoftwareDistribution", "Download")))
        raw_pairs.append(("Windows CBS Logs", os.path.join(WIN_DIR, "Logs", "CBS")))
        raw_pairs.append(("Windows DISM Logs", os.path.join(WIN_DIR, "Logs", "DISM")))

    elif rule_id == "rdp_shader":
        raw_pairs.append(("Remote Desktop Bitmap Cache", os.path.join(LOCAL_APP, "Microsoft", "Terminal Server Client", "Cache")))
        gpu_busy = any(g in running_names for g in ("blender", "obs64", "premiere", "afterfx", "unreal", "unity", "valorant", "cs2", "dota2", "league of legends"))
        if not gpu_busy:
            raw_pairs.append(("DirectX D3DSCache", os.path.join(LOCAL_APP, "D3DSCache")))

    elif rule_id == "gpu_driver_cache":
        gpu_busy = any(g in running_names for g in ("blender", "obs64", "premiere", "afterfx", "unreal", "unity", "valorant", "cs2", "dota2", "league of legends"))
        raw_pairs.append(("NVIDIA Downloader", os.path.join(PROG_DATA, "NVIDIA Corporation", "Downloader")))
        raw_pairs.append(("NVIDIA Giải nén cũ (C:\\NVIDIA)", os.path.join(SYS_DRIVE, "NVIDIA", "DisplayDriver")))
        raw_pairs.append(("AMD Giải nén cũ (C:\\AMD)", os.path.join(SYS_DRIVE, "AMD")))
        if not gpu_busy:
            raw_pairs.append(("NVIDIA NV_Cache", os.path.join(PROG_DATA, "NVIDIA Corporation", "NV_Cache")))
            raw_pairs.append(("NVIDIA DXCache", os.path.join(LOCAL_APP, "NVIDIA", "DXCache")))
            raw_pairs.append(("NVIDIA GLCache", os.path.join(LOCAL_APP, "NVIDIA", "GLCache")))

    elif rule_id == "dev_pkg_cache":
        raw_pairs += [
            ("npm Cache (Local)", os.path.join(LOCAL_APP, "npm-cache")),
            ("npm Cache (Roaming)", os.path.join(ROAM_APP, "npm-cache")),
            ("Yarn Cache", os.path.join(LOCAL_APP, "Yarn", "Cache")),
            ("Python pip Cache", os.path.join(LOCAL_APP, "pip", "cache")),
            ("Python uv Cache", os.path.join(LOCAL_APP, "uv", "cache")),
            ("NuGet v3 Cache", os.path.join(LOCAL_APP, "NuGet", "v3-cache")),
            ("Go Build Cache", os.path.join(LOCAL_APP, "go-build")),
            ("Electron Zip Cache", os.path.join(LOCAL_APP, "electron", "Cache")),
            ("Composer Cache", os.path.join(LOCAL_APP, "Composer", "cache")),
        ]

    # Chuẩn hóa GetLongPathNameW & khử hoàn toàn các đường dẫn trùng hoặc lồng cha-con!
    label_by_norm: Dict[str, Tuple[str, str]] = {}
    for lbl, p in raw_pairs:
        if not p or not os.path.exists(p):
            continue
        lp = long_path(p)
        nk = os.path.normcase(lp)
        if nk not in label_by_norm:
            label_by_norm[nk] = (lbl, lp)

    deduped = dedupe_paths([lp for _, lp in label_by_norm.values()])
    return [(label_by_norm[os.path.normcase(lp)][0], lp) for lp in deduped]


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
            "logical_size": max(c.total_size, c.logical_size),
            "phantom_bytes": c.phantom_bytes,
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
        # Chống đếm trùng tuyệt đối xuyên suốt cả 18 danh mục (đường dẫn & NTFS Inode)
        global_paths: Set[str] = set()
        global_inodes: Set[Tuple[int, int]] = set()

        self.stream.log(
            "BẮT ĐẦU",
            f"Quét thông minh 18 danh mục chuẩn Byte Vật Lý (Khiên 8 lớp BẬT · {len(running_names)} tiến trình mở)",
            "0% GB ảo",
            "info",
        )

        for rule in QUICK_RULES:
            if self.cancelled:
                break
            t0 = time.perf_counter()
            if on_status:
                on_status(f"Đang đo byte vật lý: {rule.name}")
            cat = QuickCategoryResult(rule)

            try:
                if rule.id == "recycle_bin":
                    sz, cnt = query_recycle_bin()
                    rb_rows = enumerate_recycle_bin_items(400)
                    cat.items = [
                        CleanItem(
                            path=r["r_path"],
                            aux_path=r["i_path"],
                            size=r["size"],
                            logical_size=r["logical_size"],
                            category_id="recycle_bin",
                            is_dir=r["is_dir"],
                            display_name=r["name"],
                            file_count=r["files"],
                            source_label=f"Gốc: {os.path.dirname(r['orig_path']) or 'Thùng rác'}",
                            mtime=r["mtime"],
                        )
                        for r in rb_rows
                    ]
                    enum_sz = sum(i.size for i in cat.items)
                    cat.total_size = max(sz, enum_sz) if cat.items else sz
                    cat.logical_size = max(cat.total_size, sum(i.logical_size for i in cat.items))
                    cat.file_count = max(cnt, len(cat.items))

                elif rule.id == "docker_cache":
                    sz, cnt, items, err = _scan_docker()
                    cat.total_size = cat.logical_size = sz
                    cat.file_count, cat.items, cat.error = cnt, items, err

                elif rule.id == "duplicates":
                    items, bases = _scan_duplicates(global_inodes)
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.logical_size = sum(i.logical_size for i in items)
                    cat.phantom_bytes = max(0, cat.logical_size - cat.total_size)
                    cat.file_count = len(items)
                    for i in items:
                        global_paths.add(os.path.normcase(i.path))

                elif rule.id == "app_old_versions":
                    items, bases, lsz, ph = _scan_old_app_versions(running_exes, global_paths, global_inodes)
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.logical_size = max(cat.total_size, lsz)
                    cat.phantom_bytes = ph
                    cat.file_count = sum(i.file_count for i in items)

                elif rule.id == "app_updaters":
                    items, bases, lsz, ph = _scan_app_updaters(global_paths, global_inodes)
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.logical_size = max(cat.total_size, lsz)
                    cat.phantom_bytes = ph
                    cat.file_count = sum(i.file_count for i in items)

                elif rule.id == "huggingface_cache":
                    items, bases, lsz, ph = _scan_hf_models(global_inodes)
                    cat.items, cat.allowed_bases = items, bases
                    cat.total_size = sum(i.size for i in items)
                    cat.logical_size = max(cat.total_size, lsz)
                    cat.phantom_bytes = ph
                    cat.file_count = len(items)

                else:
                    labeled_bases = _get_labeled_rule_bases(rule.id, running_names)
                    cat.allowed_bases = [lp for _, lp in labeled_bases]
                    now = time.time()
                    min_sec = rule.min_age_hours * 3600.0
                    local_hl: Dict[Tuple[int, int], List[CleanItem]] = {}
                    local_hl_nlink: Dict[Tuple[int, int], int] = {}

                    for src_lbl, b in labeled_bases:
                        if self.cancelled:
                            break
                        self._walk_base(src_lbl, b, rule, cat, now, min_sec, global_paths, global_inodes, local_hl, local_hl_nlink)

                    # Đối soát Hardlink: nếu tệp Hardlink vẫn còn liên kết ngoài tập dọn -> trừ khỏi GB giải phóng để không bao giờ báo ảo!
                    for ino_key, hl_items in local_hl.items():
                        global_inodes.add(ino_key)
                        nlink = local_hl_nlink[ino_key]
                        psz = hl_items[0].size
                        if rule.check_hardlinks and len(hl_items) < nlink:
                            # Có liên kết cứng bên ngoài (.venv / node_modules đang dùng) -> xóa bản cache giải phóng 0 B!
                            cat.phantom_bytes += psz
                            for hi in hl_items:
                                hi.size = 0
                                hi.display_name = f"{hi.display_name} (Hardlink dùng chung · 0 B giải phóng riêng)"
                        else:
                            # Chỉ tính dung lượng vật lý ĐÚNG 1 LẦN cho nhóm hardlink nội bộ
                            cat.total_size += psz
                            for extra_hi in hl_items[1:]:
                                extra_hi.size = 0

                    # Bỏ các mục hardlink 0 B khỏi danh sách xóa nếu cả mục là hardlink ngoài
                    cat.items = [it for it in cat.items if it.size > 0]
                    cat.file_count = len(cat.items)

            except Exception as e:
                cat.error = str(e)

            cat.done = True
            self.results[rule.id] = cat
            ms = int((time.perf_counter() - t0) * 1000)
            badge = "SẠCH 0B" if cat.total_size == 0 else "PHÁT HIỆN"
            tone = "muted" if cat.total_size == 0 else "ok"
            note = f"{format_size(cat.total_size)} ({cat.file_count:,} tệp · {ms}ms)"
            if cat.phantom_bytes >= 1024 ** 2:
                note += f" · lọc {format_size(cat.phantom_bytes)} ảo"
            if cat.shield_blocked > 0:
                note += f" · Khiên chặn {cat.shield_blocked}"
            self.stream.log(badge, rule.name, note, tone)
            if on_category_done:
                on_category_done(self._serialize(cat))

        return self.cancelled

    def _walk_base(
        self,
        source_label: str,
        cur_dir: str,
        rule: QuickRule,
        cat: QuickCategoryResult,
        now: float,
        min_sec: float,
        global_paths: Set[str],
        global_inodes: Set[Tuple[int, int]],
        local_hl: Dict[Tuple[int, int], List[CleanItem]],
        local_hl_nlink: Dict[Tuple[int, int], int],
    ):
        if self.cancelled or is_reparse_point(cur_dir):
            return
        # Bỏ qua thư mục PostProcessing/config của NVIDIA Downloader
        if rule.id == "gpu_driver_cache" and os.path.basename(cur_dir).lower() in ("config", "postprocessing"):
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
                        st = e.stat(follow_symlinks=False)
                        attrs = getattr(st, "st_file_attributes", 0)
                        if attrs & CLOUD_PLACEHOLDER_ATTRS:
                            continue
                        if e.is_file(follow_symlinks=False):
                            if (attrs & FILE_ATTR_REPARSE) or e.is_symlink():
                                continue
                            if rule.file_patterns and not any(fnmatch.fnmatch(e.name.lower(), p.lower()) for p in rule.file_patterns):
                                continue
                            if min_sec and (now - st.st_mtime) < min_sec:
                                continue
                            lp = long_path(ep)
                            nk = os.path.normcase(lp)
                            if nk in global_paths:
                                continue
                            lsz = int(st.st_size)
                            psz = physical_file_size(lp, st)
                            if psz <= 0:
                                continue

                            ino_key = None
                            nlink = 1
                            if rule.check_hardlinks or lsz >= 65536:
                                try:
                                    lst = os.lstat(lp)
                                    if lst.st_ino:
                                        ino_key = (lst.st_dev, lst.st_ino)
                                        nlink = int(lst.st_nlink or 1)
                                except OSError:
                                    pass

                            if ino_key and ino_key in global_inodes:
                                continue

                            global_paths.add(nk)
                            cat.logical_size += lsz
                            if lsz > psz:
                                cat.phantom_bytes += (lsz - psz)

                            item = CleanItem(
                                path=lp,
                                size=psz,
                                logical_size=lsz,
                                category_id=rule.id,
                                is_dir=False,
                                file_count=1,
                                source_label=source_label,
                                mtime=st.st_mtime,
                            )
                            cat.items.append(item)

                            if ino_key and nlink > 1:
                                local_hl.setdefault(ino_key, []).append(item)
                                local_hl_nlink[ino_key] = nlink
                            else:
                                if ino_key:
                                    global_inodes.add(ino_key)
                                cat.total_size += psz
                        elif e.is_dir(follow_symlinks=False) and not (attrs & FILE_ATTR_REPARSE) and not e.is_symlink():
                            self._walk_base(source_label, ep, rule, cat, now, min_sec, global_paths, global_inodes, local_hl, local_hl_nlink)
                    except OSError:
                        continue
        except OSError:
            pass

    def get_category_detail(self, rule_id: str, max_files: int = 500) -> dict:
        """
        Trả về bảng phân tích chi tiết 2 tầng cho hộp thoại 'Chi tiết từng tệp':
        1. files  : Top 500 mục/tệp lớn nhất (có thể tích chọn / bỏ chọn riêng từng mục!).
        2. folders: Bảng gom 100% theo thư mục nguồn — tổng dung lượng KHỚP CHÍNH XÁC 100% với tiêu đề danh mục!
        """
        cat = self.results.get(rule_id)
        if not cat:
            return {"id": rule_id, "total_size": 0, "logical_size": 0, "phantom_bytes": 0, "total_items": 0, "shown_size": 0, "files": [], "folders": []}

        sorted_items = sorted(cat.items, key=lambda x: -x.size)
        top = sorted_items[:max_files]
        files_out = [
            {
                "key": i.path,
                "path": i.path,
                "name": i.display_name,
                "source": i.source_label or os.path.dirname(i.path),
                "size": i.size,
                "logical_size": i.logical_size,
                "is_dir": i.is_dir,
                "n": i.file_count,
                "mtime": i.mtime,
                "openable": not i.path.startswith("docker://") and os.path.exists(i.path),
            }
            for i in top
        ]

        by_folder: Dict[str, dict] = {}
        for i in cat.items:
            grp_lbl = i.source_label or short_path(os.path.dirname(i.path)) or i.display_name
            sample_dir = i.path if i.is_dir else os.path.dirname(i.path)
            row = by_folder.setdefault(grp_lbl, {
                "label": grp_lbl,
                "path": sample_dir if (sample_dir and not sample_dir.startswith("docker://")) else "",
                "size": 0,
                "logical_size": 0,
                "files": 0,
            })
            row["size"] += i.size
            row["logical_size"] += i.logical_size
            row["files"] += max(1, i.file_count)

        folders_out = sorted(by_folder.values(), key=lambda x: -x["size"])
        return {
            "id": rule_id,
            "total_size": cat.total_size,
            "logical_size": max(cat.total_size, cat.logical_size),
            "phantom_bytes": cat.phantom_bytes,
            "total_items": len(cat.items),
            "total_files": cat.file_count,
            "shown_size": sum(x["size"] for x in files_out),
            "files": files_out,
            "folders": folders_out,
        }

    def get_category_items(self, rule_id: str) -> List[dict]:
        """Tương thích API cũ: trả danh sách tệp chi tiết từ get_category_detail."""
        return self.get_category_detail(rule_id)["files"]

    def clean_selected(
        self,
        selected_ids: List[str],
        excluded_paths: Optional[List[str]] = None,
        on_progress: Optional[Callable[[float, str], None]] = None,
    ) -> dict:
        self.cancelled = False
        excl_norm: Set[str] = {os.path.normcase(p) for p in (excluded_paths or []) if p}
        try:
            free_before = shutil.disk_usage(SYS_DRIVE).free
        except OSError:
            free_before = 0

        summary = {
            "freed_bytes": 0,
            "deleted_files": 0,
            "skipped_files": 0,
            "kept_by_user": 0,
            "disk_free_before": free_before,
            "disk_free_after": free_before,
            "disk_free_delta": 0,
        }
        sel_set = set(selected_ids)
        cats = [c for c in self.results.values() if c.rule.id in sel_set]
        total_steps = max(1, sum(max(1, len(c.items)) for c in cats))
        step = 0

        for cat in cats:
            if self.cancelled:
                break
            rid = cat.rule.id

            # 1. Thùng rác Windows (hỗ trợ cả dọn toàn bộ HOẶC giữ lại tệp khách vừa bỏ tích trong Chi tiết!)
            if rid == "recycle_bin":
                rb_excl = [it for it in cat.items if os.path.normcase(it.path) in excl_norm]
                if not rb_excl:
                    if on_progress:
                        on_progress(0.92, "Đang làm sạch toàn bộ Thùng rác Windows...")
                    sz_before = query_recycle_bin()[0] or cat.total_size
                    empty_recycle_bin()
                    sz_after = query_recycle_bin()[0]
                    gained = max(0, sz_before - sz_after)
                    if gained > 0:
                        summary["freed_bytes"] += gained
                        summary["deleted_files"] += max(1, cat.file_count)
                        self.stream.log("ĐÃ DỌN", "Thùng rác Windows (Recycle Bin)", format_size(gained), "ok")
                else:
                    summary["kept_by_user"] += len(rb_excl)
                    rb_freed = 0
                    for it in cat.items:
                        if os.path.normcase(it.path) in excl_norm:
                            continue
                        try:
                            if os.path.exists(it.path):
                                if it.is_dir and os.path.isdir(it.path):
                                    shutil.rmtree(it.path, onerror=on_rmtree_error)
                                else:
                                    os.chmod(it.path, stat.S_IWRITE)
                                    os.remove(it.path)
                            if it.aux_path and os.path.exists(it.aux_path):
                                os.chmod(it.aux_path, stat.S_IWRITE)
                                os.remove(it.aux_path)
                            if not os.path.exists(it.path):
                                rb_freed += it.size
                                summary["freed_bytes"] += it.size
                                summary["deleted_files"] += 1
                            else:
                                summary["skipped_files"] += 1
                        except OSError:
                            summary["skipped_files"] += 1
                    self.stream.log("ĐÃ DỌN", f"Thùng rác Windows (giữ lại {len(rb_excl)} mục)", format_size(rb_freed), "ok")
                continue

            # 2. Docker Prune
            if rid == "docker_cache":
                if any(os.path.normcase(it.path) in excl_norm for it in cat.items) and all(os.path.normcase(it.path) in excl_norm for it in cat.items):
                    summary["kept_by_user"] += len(cat.items)
                    continue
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

            # 3. Delivery Optimization cmdlet chuẩn Microsoft trước khi dọn tệp lẻ
            if rid == "delivery_opt" and not any(os.path.normcase(it.path) in excl_norm for it in cat.items):
                try:
                    subprocess.run(
                        ["powershell", "-NoProfile", "-Command", "if (Get-Command Delete-DeliveryOptimizationCache -ErrorAction SilentlyContinue) { Delete-DeliveryOptimizationCache -Force -ErrorAction SilentlyContinue | Out-Null }"],
                        capture_output=True,
                        timeout=25,
                        **NO_WINDOW,
                    )
                except Exception:
                    pass

            # 4. File trùng 3 tầng + so từng byte
            if rid == "duplicates":
                dup_freed = 0
                for it in cat.items:
                    if self.cancelled:
                        break
                    step += 1
                    if os.path.normcase(it.path) in excl_norm:
                        summary["kept_by_user"] += 1
                        continue
                    if on_progress and step % 5 == 0:
                        on_progress(step / total_steps, f"Xác thực từng byte & xóa trùng: {os.path.basename(it.path)}")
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
                        actual_phys = physical_file_size(it.path)
                        os.remove(it.path)
                        if not os.path.exists(it.path):
                            dup_freed += actual_phys
                            summary["freed_bytes"] += actual_phys
                            summary["deleted_files"] += 1
                    except OSError:
                        summary["skipped_files"] += 1
                self.stream.log("ĐÃ DỌN", cat.rule.name, format_size(dup_freed), "ok")
                continue

            # 5. Xóa tệp & thư mục chuẩn xác — đối soát byte vật lý TRƯỚC & SAU khi xóa (không cộng khống tệp đã mất hoặc đang khóa!)
            cat_freed = 0
            for it in cat.items:
                if self.cancelled:
                    break
                step += 1
                if os.path.normcase(it.path) in excl_norm:
                    summary["kept_by_user"] += 1
                    continue
                if on_progress and (step % 25 == 0 or step == total_steps):
                    on_progress(step / total_steps, f"Đang dọn ({step:,}/{total_steps:,}): {os.path.basename(it.path)}")
                if not is_safe_quick_target(it.path, cat.allowed_bases):
                    summary["skipped_files"] += 1
                    continue
                if not os.path.exists(it.path):
                    # Nếu vừa được dọn bởi Delete-DeliveryOptimizationCache ở bước 3 thì ghi nhận đúng it.size
                    if rid == "delivery_opt":
                        cat_freed += it.size
                        summary["freed_bytes"] += it.size
                        summary["deleted_files"] += 1
                    continue
                try:
                    if it.is_dir and os.path.isdir(it.path):
                        before_dir_sz = it.size or dir_size_details(it.path, max_entries=50000)[0]
                        shutil.rmtree(it.path, onerror=on_rmtree_error)
                        if os.path.exists(it.path):
                            after_dir_sz = dir_size_details(it.path, max_entries=50000)[0]
                            actual_gain = max(0, before_dir_sz - after_dir_sz)
                            if actual_gain > 0:
                                cat_freed += actual_gain
                                summary["freed_bytes"] += actual_gain
                            summary["skipped_files"] += 1
                            continue
                        cat_freed += before_dir_sz
                        summary["freed_bytes"] += before_dir_sz
                        summary["deleted_files"] += max(1, it.file_count)
                    else:
                        actual_phys = physical_file_size(it.path) or it.size
                        try:
                            os.chmod(it.path, stat.S_IWRITE)
                        except OSError:
                            pass
                        os.remove(it.path)
                        if not os.path.exists(it.path):
                            cat_freed += actual_phys
                            summary["freed_bytes"] += actual_phys
                            summary["deleted_files"] += 1
                        else:
                            summary["skipped_files"] += 1
                except OSError:
                    summary["skipped_files"] += 1

            self.stream.log("ĐÃ DỌN", cat.rule.name, format_size(cat_freed), "ok")

        try:
            free_after = shutil.disk_usage(SYS_DRIVE).free
        except OSError:
            free_after = free_before
        summary["disk_free_after"] = free_after
        summary["disk_free_delta"] = max(0, free_after - free_before)
        return summary
