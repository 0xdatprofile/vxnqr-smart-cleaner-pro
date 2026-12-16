"""Dọn chuyên sâu & Cây thư mục tương tác (NTFS $MFT) kèm hệ thống cảnh báo rủi ro & kiểm tra tràn Thùng rác."""

import os
import re
import shutil
import time
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Tuple

from .common import (
    CLOUD_PLACEHOLDER_ATTRS,
    FILE_ATTR_REPARSE,
    LOCAL_APP,
    ROAM_APP,
    SYS_DRIVE,
    USER_HOME,
    dir_size_details,
    format_size,
    is_reparse_point,
    long_path,
    norm_key,
    on_rmtree_error,
    physical_file_size,
    recycle_bin_max_bytes,
    send_to_recycle_bin,
    short_path,
)
from .mft import DiskTree, forget_path, top_level_paths
from .shield import is_protected_path

BUILD, CACHE, AI, VM, DL, MEDIA, GAME, SYS = (
    "Build code",
    "Cache lập trình",
    "AI & model",
    "Docker / máy ảo",
    "Tải về & bộ cài",
    "Video",
    "Game",
    "Hệ thống",
)
GROUP_ORDER = [BUILD, CACHE, AI, VM, DL, MEDIA, GAME, SYS]
STALE_DAYS = 30
_BUILD_SKIP = {"node_modules", "target", "build", "dist", ".next", ".turbo", ".parcel-cache", ".dart_tool", ".git", ".venv", "venv", "__pycache__", ".gradle"}


def _find_git_repo(p: str) -> str:
    d = os.path.dirname(p)
    for _ in range(12):
        if os.path.exists(os.path.join(d, ".git")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return ""


@lru_cache(maxsize=512)
def _project_idle_days(root: str) -> int:
    newest, n, stack = 0.0, 0, [(root, 0)]
    for m in ("index", "HEAD", "logs/HEAD"):
        try:
            newest = max(newest, os.stat(os.path.join(root, ".git", m)).st_mtime)
        except OSError:
            pass
    while stack and n < 2500:
        d, depth = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    n += 1
                    if e.name in _BUILD_SKIP or e.is_symlink():
                        continue
                    try:
                        newest = max(newest, e.stat(follow_symlinks=False).st_mtime)
                    except OSError:
                        pass
                    if depth < 3 and e.is_dir(follow_symlinks=False):
                        stack.append((e.path, depth + 1))
        except OSError:
            pass
    return int((time.time() - newest) / 86400) if newest else 0


def _stale_project(p: str) -> Tuple[bool, str]:
    d = _project_idle_days(_find_git_repo(p) or os.path.dirname(p))
    return (True, f"dự án {d} ngày chưa sửa code") if d >= STALE_DAYS else (False, "dự án mới làm gần đây, nên giữ")


def _unused_file_or_dir(p: str) -> Tuple[bool, str]:
    newest = 0.0
    try:
        if not os.path.isdir(p):
            st = os.stat(p)
            newest = max(st.st_atime, st.st_mtime)
        else:
            n = 0
            for dp, _, fns in os.walk(p):
                for fn in fns:
                    n += 1
                    try:
                        st = os.stat(os.path.join(dp, fn))
                        newest = max(newest, st.st_atime, st.st_mtime)
                    except OSError:
                        pass
                if n > 2000:
                    break
    except OSError:
        return False, ""
    if not newest:
        return False, ""
    d = int((time.time() - newest) / 86400)
    return (True, f"{d} ngày chưa dùng") if d >= STALE_DAYS else (False, f"mới dùng {d} ngày trước")


def _near(*rel: str) -> Callable[[str], bool]:
    return lambda p: any(os.path.exists(os.path.join(p, r)) for r in rel)


def _repo_and(*rel: str) -> Callable[[str], bool]:
    near = _near(*rel)
    return lambda p: bool(_find_git_repo(p)) and near(p)


@dataclass
class DeepRule:
    pattern: re.Pattern
    text: str
    group: str
    deletable: bool = False
    default: bool = False
    check: Optional[Callable[[str], bool]] = None
    pick: Optional[Callable[[str], Tuple[bool, str]]] = None


_SHARED_CACHE_NOTE = "Kho thư viện dùng chung nhiều dự án (xóa sẽ tự tải lại khi build)"
_DEEP_RULES: List[DeepRule] = [
    DeepRule(re.compile(p, re.I), *rest)
    for p, *rest in [
        (r"\\node_modules$", "Thư viện npm, tạo lại bằng npm install", BUILD, True, False, _repo_and("../package.json"), _stale_project),
        (r"\\target$", "Build Rust/Maven, tương đương cargo clean", BUILD, True, False, _repo_and("../Cargo.toml", "../pom.xml", "CACHEDIR.TAG"), _stale_project),
        (r"\\build$", "Build Flutter/Gradle, build lại được", BUILD, True, False, _repo_and("../pubspec.yaml", "../build.gradle", "../build.gradle.kts"), _stale_project),
        (r"\\(\.next|\.nuxt|\.turbo|\.parcel-cache|\.dart_tool)$", "Cache build dự án, tạo lại khi build", BUILD, True, False, lambda p: bool(_find_git_repo(p)), _stale_project),
        (r"\\\.?venv[\w\-\.]*$", "Môi trường ảo Python, tạo lại bằng pip install", AI, True, False, _near("pyvenv.cfg"), _stale_project),
        (r"\\(\.gradle|\.nuget\\packages|\.cargo\\registry|go\\pkg\\mod|\.m2\\repository|\.pub-cache|uv\\cache|pip\\cache|yarn\\cache|pnpm\\store|npm-cache)$",
         _SHARED_CACHE_NOTE, CACHE, True, False),
        (r"\\\.cache\\(huggingface|torch|whisper)$|\\ollama\\models$|\\\.lmstudio\\models$",
         "Model AI tải về, có thể tải lại khi cần", AI, True, False, None, _unused_file_or_dir),
        (r"\.(pt|pth|safetensors|gguf|ckpt|onnx)$", "Tệp trọng số Model AI lớn", AI, True, False, None, _unused_file_or_dir),
        (r"\\appdata\\local\\docker$|docker_data\.vhdx$|ext4\.vhdx$", "Ổ ảo Docker/WSL2: nên thu nhỏ thay vì xóa", VM, False, False),
        (r"\.(vhdx?|vmdk|vdi)$", "Ổ đĩa máy ảo", VM, False, False),
        (r"\\\.android\\avd\\[^\\]+\.avd$", "Máy ảo Android (AVD)", VM, True, False),
        (r"\\(steamapps\\common|epic games|riot games)\\[^\\]+$", "Thư mục Game: nên gỡ trong Steam/Launcher", GAME, False, False),
        (r"\\(appdata\\local\\temp|windows\\temp|\$recycle\.bin)$", "Dọn an toàn ở mục Dọn nhanh", SYS, False, False),
        (r"\\windows\\(winsxs|installer)$", "Thành phần hệ thống Windows (bảo vệ)", SYS, False, False),
        (r"\\(hiberfil|pagefile|swapfile)\.sys$", "Tệp bộ nhớ ảo / Ngủ đông Windows", SYS, False, False),
        (r"\\downloads\\[^\\]+$", "Nằm trong thư mục Downloads", DL, True, False),
        (r"\.(iso|msi|exe|zip|rar|7z)$", "Bộ cài đặt / tệp nén dung lượng lớn", DL, True, False),
        (r"\.(mp4|mov|mkv|avi)$", "Tệp video lớn", MEDIA, True, False),
    ]
]


_KEEP_PERSONAL_DIRS = {
    norm_key(os.path.join(USER_HOME, d))
    for d in ("", "Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos", "OneDrive", "AppData")
}


def match_deep_rule(path: str) -> Optional[DeepRule]:
    p = long_path(path)
    # Khóa cứng không gợi ý xóa các thư mục AI/IDE/Skills của người dùng
    if re.search(r"\\(\.gemini|\.claude|\.codex|\.opencode|\.antigravity|\.agents|agentmemory|ms-playwright|puppeteer)(\\|$)", p, re.I):
        return None
    for r in _DEEP_RULES:
        if r.pattern.search(p):
            return r if (r.check is None or r.check(p)) else None
    return None


def hint_for_path(path: str) -> str:
    r = match_deep_rule(path)
    return r.text if r else ""


def can_delete_deep(path: str, manual: bool = False) -> bool:
    """Chốt an toàn kép cho Dọn chuyên sâu & Cây thư mục (khóa tuyệt đối hệ thống & AI/Skills)."""
    lp = long_path(path)
    nk = os.path.normcase(lp)
    if not os.path.exists(lp) or is_reparse_point(lp):
        return False
    # Luôn khóa cứng hệ thống, AI/IDE, *.md, DB-WAL, Cookie!
    if re.search(r"\\(\.gemini|\.claude|\.codex|\.opencode|\.antigravity|\.agents|agentmemory|windows|program files|program files \(x86\)|programdata|appdata\\local\\packages|appdata\\local\\microsoft|appdata\\roaming\\microsoft)(\\|$)", lp, re.I):
        return False
    if re.search(r"\.(md|markdown|sqlite3?|db|ini)(\-wal|\-shm|\-journal)?$", lp, re.I):
        return False
    if nk in _KEEP_PERSONAL_DIRS:
        return False
    if os.path.dirname(nk) == os.path.dirname(norm_key(USER_HOME)):
        return False
    depth = lp.strip("\\").count("\\")
    is_sys = nk.startswith(os.path.normcase(SYS_DRIVE))
    if depth < (2 if is_sys or not manual else 1):
        return False
    if not manual:
        r = match_deep_rule(lp)
        if not r or not r.deletable:
            return False
    return True


def assess_risk(path: str) -> str:
    lp = long_path(path)
    r = match_deep_rule(lp)
    if r and r.deletable and r.group in (BUILD, CACHE):
        return ""
    nk = os.path.normcase(lp)
    for rel_b, msg in (
        (os.path.join(LOCAL_APP, "Google", "Chrome", "User Data"), "Hồ sơ Chrome: có thể mất đăng nhập & dấu trang"),
        (os.path.join(LOCAL_APP, "Microsoft", "Edge", "User Data"), "Hồ sơ Edge: có thể mất đăng nhập & dấu trang"),
        (os.path.join(LOCAL_APP, "Docker"), "Dữ liệu Docker: mất toàn bộ image & volume"),
    ):
        nr = norm_key(rel_b)
        if nk == nr or nk.startswith(nr + "\\") or nr.startswith(nk + "\\"):
            return msg
    if os.path.basename(nk) == ".git" or os.path.isdir(os.path.join(lp, ".git")):
        return "Kho mã nguồn (.git): có thể mất code chưa đẩy lên"
    if r and not r.deletable:
        return "Không khuyến nghị xóa: " + r.text
    if nk.startswith(norm_key(USER_HOME) + "\\"):
        top = nk[len(norm_key(USER_HOME)) + 1:].split("\\")[0].lower()
        if "onedrive" in top or "dropbox" in top or "google drive" in top:
            return "Thư mục đồng bộ đám mây: xóa ở đây có thể xóa cả trên mây"
        if top in ("desktop", "documents", "pictures", "music", "videos"):
            return "Dữ liệu cá nhân quan trọng — kiểm tra kỹ trước khi xóa"
    if nk.startswith(norm_key(LOCAL_APP) + "\\") or nk.startswith(norm_key(ROAM_APP) + "\\"):
        return "Dữ liệu ứng dụng (AppData): kiểm tra kỹ tránh ảnh hưởng app đang dùng"
    return ""


def assess_delete_batch_risks(size_map: Dict[str, int], use_trash: bool) -> Dict[str, str]:
    out: Dict[str, str] = {}
    per_drive: Counter = Counter()
    for p, sz in size_map.items():
        msg = assess_risk(p)
        cap = recycle_bin_max_bytes(p) if use_trash else -1
        drv = os.path.splitdrive(long_path(p))[0]
        per_drive[drv] += sz
        if 0 <= cap < sz:
            warn = (
                f"Lớn hơn dung lượng tối đa Thùng rác ({format_size(cap)}), Windows sẽ xóa vĩnh viễn"
                if cap > 0
                else "Thùng rác ổ này đang tắt, sẽ xóa vĩnh viễn"
            )
            msg = f"{msg} · {warn}" if msg else warn
        if msg:
            out[p] = msg
    for drv, total_sz in per_drive.items():
        cap = recycle_bin_max_bytes(drv + "\\") if use_trash else -1
        if 0 < cap < total_sz:
            out[""] = f"Tổng {format_size(total_sz)} vượt giới hạn Thùng rác ổ {drv} ({format_size(cap)}) — Windows có thể xóa vĩnh viễn phần vượt."
    return out


@dataclass
class DeepSuggestion:
    path: str
    size: int
    logical_size: int
    group: str
    note: str
    is_file: bool
    deletable: bool
    default: bool


def _sparse_or_hl_suffix(tree: DiskTree, path: str, phys_sz: int, is_file: bool) -> Tuple[int, str]:
    log_sz = tree.file_logical.get(path, phys_sz) if is_file else tree.logical_sizes.get(path, phys_sz)
    parts: List[str] = []
    if log_sz > phys_sz + 4 * 1024 ** 2 and log_sz >= int(phys_sz * 1.12):
        parts.append(f"danh nghĩa {format_size(log_sz)} · thực chiếm {format_size(phys_sz)}")
    if not is_file:
        hl_b = tree.hardlinked_dirs.get(path, 0)
        if hl_b >= 16 * 1024 ** 2 and hl_b >= int(phys_sz * 0.25):
            parts.append(f"chứa {format_size(hl_b)} tệp Hardlink dùng chung")
    return max(phys_sz, log_sz), (" · ".join(parts))


def build_suggestions(tree: DiskTree, limit: int = 240) -> List[DeepSuggestion]:
    picked: List[str] = []
    cands = [(s, p, False) for p, s in tree.sizes.items() if p != tree.root and s > 0] + [
        (s, p, True) for s, p, _ in tree.big_files if s > 0
    ]
    out: List[DeepSuggestion] = []
    for sz, path, is_file in sorted(cands, reverse=True):
        lp = path.lower()
        if any(lp == q or lp.startswith(q + "\\") for q in picked):
            continue
        r = match_deep_rule(path)
        if not r:
            continue
        picked.append(lp)
        pick, why = r.pick(path) if r.pick else (r.default, "")
        log_sz, extra = _sparse_or_hl_suffix(tree, path, sz, is_file)
        note_parts = [x for x in (r.text, why, extra) if x]
        note = " · ".join(note_parts)
        can_del = can_delete_deep(path, manual=False)
        out.append(DeepSuggestion(path, sz, log_sz, r.group, note, is_file, can_del, bool(pick and can_del)))
        if len(out) >= limit:
            break
    return out


def serialize_suggestion_groups(suggs: List[DeepSuggestion]) -> List[dict]:
    groups: Dict[str, List[DeepSuggestion]] = {}
    for s in suggs:
        groups.setdefault(s.group, []).append(s)
    out = []
    for g in GROUP_ORDER:
        if g not in groups:
            continue
        rows = groups[g][:40]
        out.append({
            "group": g,
            "total": sum(x.size for x in groups[g]),
            "can": sum(x.size for x in groups[g] if x.deletable),
            "rows": [
                {
                    "path": x.path,
                    "name": short_path(x.path),
                    "size": x.size,
                    "logical_size": x.logical_size,
                    "note": x.note,
                    "deletable": x.deletable,
                    "default": x.default,
                    "file": x.is_file,
                }
                for x in rows
            ],
        })
    return out


def serialize_dir_node(tree: DiskTree, path: str, max_rows: int = 100) -> dict:
    if path not in tree.sizes:
        path = tree.root
    rows = []
    for k in tree.kids.get(path, [])[:max_rows]:
        psz = tree.sizes[k]
        lsz, extra = _sparse_or_hl_suffix(tree, k, psz, False)
        base_hint = hint_for_path(k)
        note = " · ".join(x for x in (base_hint, extra) if x)
        rows.append({
            "path": k,
            "name": os.path.basename(k.rstrip("\\")) or k,
            "size": psz,
            "logical_size": lsz,
            "kids": k in tree.kids,
            "note": note,
            "deletable": can_delete_deep(k, manual=True),
        })
    own = tree.files_here.get(path, 0)
    if own >= 512 * 1024:
        rows.append({
            "path": "",
            "name": "Tệp nằm trực tiếp trong thư mục này",
            "size": own,
            "logical_size": own,
            "kids": False,
            "note": "",
            "deletable": False,
        })
    if path == tree.root:
        if tree.ntfs_meta_bytes >= 32 * 1024 ** 2:
            rows.append({
                "path": "",
                "name": "Bảng chỉ mục hệ thống NTFS ($MFT, $UsnJrnl, $LogFile)",
                "size": tree.ntfs_meta_bytes,
                "logical_size": tree.ntfs_meta_bytes,
                "kids": False,
                "note": "Siêu dữ liệu hệ thống tệp Windows (bảo vệ)",
                "deletable": False,
            })
        accounted = tree.scanned + tree.ntfs_meta_bytes
        if tree.used - accounted > 512 * 1024 ** 2:
            rows.append({
                "path": "",
                "name": "Vùng hệ thống được Windows bảo vệ (VSS Shadow / Dir Index)",
                "size": tree.used - accounted,
                "logical_size": tree.used - accounted,
                "kids": False,
                "note": "Điểm khôi phục & chỉ mục thư mục NTFS",
                "deletable": False,
            })
    parent = "" if path == tree.root else os.path.dirname(path.rstrip("\\"))
    root_total = (tree.scanned + tree.ntfs_meta_bytes) if path == tree.root else tree.sizes.get(path, 0)
    return {
        "path": path,
        "name": short_path(path),
        "total": root_total,
        "parent": parent if (not parent or parent in tree.sizes) else tree.root,
        "rows": rows,
    }


def serialize_big_files(tree: DiskTree, max_rows: int = 120) -> List[dict]:
    files = tree.big_files[:max_rows]
    dup = Counter(s for s, _, _ in files if s > 0)
    out = []
    for sz, p, mt in files:
        h = hint_for_path(p)
        date_s = time.strftime("%d/%m/%Y", time.localtime(mt)) if mt > 0 else ""
        lsz, extra = _sparse_or_hl_suffix(tree, p, sz, True)
        parts = []
        if dup[sz] > 1:
            parts.append("Có thể trùng dung lượng")
        if h:
            parts.append(h)
        elif date_s:
            parts.append(f"sửa {date_s}")
        if extra:
            parts.append(extra)
        out.append({
            "path": p,
            "name": short_path(p),
            "size": sz,
            "logical_size": lsz,
            "file": True,
            "kids": False,
            "deletable": can_delete_deep(p, manual=True),
            "note": " · ".join(parts),
        })
    return out


def inspect_folder_top_files(folder_path: str, max_items: int = 200) -> dict:
    """Soi chi tiết các tệp nặng nhất bên trong một thư mục bất kỳ theo đúng byte vật lý thực chiếm trên ổ."""
    lp = long_path(folder_path)
    if not lp or not os.path.exists(lp):
        return {"path": folder_path, "phys_total": 0, "logical_total": 0, "file_count": 0, "items": []}
    if os.path.isfile(lp):
        try:
            st = os.lstat(lp)
            psz = physical_file_size(lp, st)
            lsz = int(st.st_size)
            mt = st.st_mtime
        except OSError:
            psz = lsz = 0
            mt = 0.0
        return {
            "path": lp,
            "phys_total": psz,
            "logical_total": lsz,
            "file_count": 1,
            "items": [{"path": lp, "name": os.path.basename(lp), "rel": os.path.basename(lp), "size": psz, "logical_size": lsz, "mtime": mt}],
        }

    items: List[dict] = []
    phys_total = 0
    logical_total = 0
    file_count = 0
    seen_entries = 0
    seen_inodes: Set[Tuple[int, int]] = set()
    stack = [lp]
    prefix_len = len(lp.rstrip("\\")) + 1

    while stack and seen_entries < 150000:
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
                        if lsz >= 65536:
                            try:
                                lst = os.lstat(e.path)
                                if lst.st_ino:
                                    k = (lst.st_dev, lst.st_ino)
                                    if k in seen_inodes:
                                        continue
                                    seen_inodes.add(k)
                            except OSError:
                                pass
                        psz = physical_file_size(e.path, st)
                        phys_total += psz
                        logical_total += lsz
                        file_count += 1
                        if psz >= 16384 or len(items) < max_items:
                            ep = long_path(e.path)
                            rel = ep[prefix_len:] if ep.lower().startswith(lp.rstrip("\\").lower() + "\\") else os.path.basename(ep)
                            items.append({
                                "path": ep,
                                "name": os.path.basename(ep),
                                "rel": rel,
                                "size": psz,
                                "logical_size": lsz,
                                "mtime": st.st_mtime,
                            })
                    except OSError:
                        pass
        except OSError:
            pass

    items.sort(key=lambda x: -x["size"])
    top = items[:max_items]
    return {
        "path": lp,
        "phys_total": phys_total,
        "logical_total": logical_total,
        "file_count": file_count,
        "shown_bytes": sum(x["size"] for x in top),
        "items": top,
    }


def _safe_rmtree_no_junction(p: str, stop: Callable[[], bool]):
    """Tháo riêng các con trỏ Junction (như pnpm) trước khi xóa cây thư mục."""
    stack = [p]
    dirs: List[str] = []
    while stack and not stop():
        cur = stack.pop()
        if is_reparse_point(cur):
            try:
                os.rmdir(cur)
            except OSError:
                pass
            continue
        dirs.append(cur)
        try:
            with os.scandir(cur) as it:
                for e in it:
                    if stop():
                        break
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    else:
                        try:
                            os.chmod(e.path, 0o666)
                            os.remove(e.path)
                        except OSError:
                            pass
        except OSError:
            pass
    for d in sorted(dirs, key=len, reverse=True):
        if stop():
            break
        try:
            os.rmdir(d)
        except OSError:
            try:
                shutil.rmtree(d, onerror=on_rmtree_error)
            except OSError:
                pass


def delete_deep_paths(
    tree: DiskTree,
    paths: List[str],
    manual: bool,
    use_trash: bool,
    stop: Callable[[], bool] = lambda: False,
    on_progress: Optional[Callable[[int, int, str], None]] = None,
) -> dict:
    top = top_level_paths(paths)
    done: List[str] = []
    failed: List[str] = []
    freed_phys = 0
    drive_root = tree.root
    try:
        free_before = shutil.disk_usage(drive_root).free
    except OSError:
        free_before = 0

    for i, p in enumerate(top):
        if stop():
            break
        if on_progress:
            on_progress(i + 1, len(top), p)
        if not can_delete_deep(p, manual=manual):
            failed.append(p)
            continue
        sz_before = tree.sizes.get(p) or next((s for s, fp, _ in tree.big_files if fp == p), 0)
        if not sz_before and os.path.exists(p):
            sz_before = dir_size_details(p, max_entries=60000)[0] if os.path.isdir(p) else physical_file_size(p)
        try:
            if use_trash:
                ok = send_to_recycle_bin(p)
                if not ok and os.path.exists(p):
                    failed.append(p)
                    continue
            elif os.path.isdir(p):
                _safe_rmtree_no_junction(p, stop)
            else:
                os.chmod(p, 0o666)
                os.remove(p)
        except OSError:
            pass
        if os.path.exists(p):
            sz_after = dir_size_details(p, max_entries=60000)[0] if os.path.isdir(p) else physical_file_size(p)
            freed_phys += max(0, sz_before - sz_after)
            failed.append(p)
        else:
            freed_phys += sz_before
            done.append(p)
            forget_path(tree, p)

    try:
        u_after = shutil.disk_usage(drive_root)
        free_after = u_after.free
        tree.used = u_after.used
    except OSError:
        free_after = free_before
    return {
        "done": done,
        "failed": failed,
        "stopped": stop(),
        "freed_bytes": freed_phys,
        "disk_free_after": free_after,
        "disk_free_delta": max(0, free_after - free_before),
        "used_trash": use_trash,
    }
