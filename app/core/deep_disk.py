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
    LOCAL_APP,
    ROAM_APP,
    SYS_DRIVE,
    USER_HOME,
    format_size,
    is_reparse_point,
    long_path,
    norm_key,
    on_rmtree_error,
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
    group: str
    note: str
    is_file: bool
    deletable: bool
    default: bool


def build_suggestions(tree: DiskTree, limit: int = 240) -> List[DeepSuggestion]:
    picked: List[str] = []
    cands = [(s, p, False) for p, s in tree.sizes.items() if p != tree.root] + [
        (s, p, True) for s, p, _ in tree.big_files
    ]
    out: List[DeepSuggestion] = []
    for sz, path, is_file in sorted(cands, reverse=True):
        if any(path.lower().startswith(q.lower() + "\\") for q in picked):
            continue
        r = match_deep_rule(path)
        if not r:
            continue
        picked.append(path)
        pick, why = r.pick(path) if r.pick else (r.default, "")
        note = r.text + (f" · {why}" if why else "")
        can_del = can_delete_deep(path, manual=False)
        out.append(DeepSuggestion(path, sz, r.group, note, is_file, can_del, bool(pick and can_del)))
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
        rows = groups[g][:35]
        out.append({
            "group": g,
            "total": sum(x.size for x in groups[g]),
            "can": sum(x.size for x in groups[g] if x.deletable),
            "rows": [
                {
                    "path": x.path,
                    "name": short_path(x.path),
                    "size": x.size,
                    "note": x.note,
                    "deletable": x.deletable,
                    "default": x.default,
                    "file": x.is_file,
                }
                for x in rows
            ],
        })
    return out


def serialize_dir_node(tree: DiskTree, path: str, max_rows: int = 80) -> dict:
    if path not in tree.sizes:
        path = tree.root
    rows = [
        {
            "path": k,
            "name": os.path.basename(k.rstrip("\\")) or k,
            "size": tree.sizes[k],
            "kids": k in tree.kids,
            "note": hint_for_path(k),
            "deletable": can_delete_deep(k, manual=True),
        }
        for k in tree.kids.get(path, [])[:max_rows]
    ]
    own = tree.files_here.get(path, 0)
    if own >= 1024 ** 2:
        rows.append({"path": "", "name": "Tệp nằm trực tiếp trong thư mục này", "size": own, "kids": False, "note": "", "deletable": False})
    if path == tree.root and tree.used - tree.scanned > 1024 ** 3:
        rows.append({"path": "", "name": "Vùng hệ thống được Windows bảo vệ (VSS / System Volume)", "size": tree.used - tree.scanned, "kids": False, "note": "", "deletable": False})
    parent = "" if path == tree.root else os.path.dirname(path.rstrip("\\"))
    return {
        "path": path,
        "name": short_path(path),
        "total": tree.sizes.get(path, 0),
        "parent": parent if (not parent or parent in tree.sizes) else tree.root,
        "rows": rows,
    }


def serialize_big_files(tree: DiskTree, max_rows: int = 80) -> List[dict]:
    files = tree.big_files[:max_rows]
    dup = Counter(s for s, _, _ in files)
    out = []
    for sz, p, mt in files:
        h = hint_for_path(p)
        date_s = time.strftime("%d/%m/%Y", time.localtime(mt)) if mt > 0 else ""
        note = ("Có thể trùng dung lượng · " if dup[sz] > 1 else "") + (h or (f"sửa {date_s}" if date_s else ""))
        out.append({
            "path": p,
            "name": short_path(p),
            "size": sz,
            "file": True,
            "kids": False,
            "deletable": can_delete_deep(p, manual=True),
            "note": note,
        })
    return out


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
    for i, p in enumerate(top):
        if stop():
            break
        if on_progress:
            on_progress(i + 1, len(top), p)
        if not can_delete_deep(p, manual=manual):
            failed.append(p)
            continue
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
            failed.append(p)
        else:
            done.append(p)
            forget_path(tree, p)
    return {"done": done, "failed": failed, "stopped": stop()}
