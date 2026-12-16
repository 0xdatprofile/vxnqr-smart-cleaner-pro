"""Động cơ quét toàn ổ siêu tốc đọc trực tiếp bảng NTFS $MFT — Đo chuẩn 100% Cluster Vật Lý trên ổ (khử sạch GB ảo Sparse/WOF/Cloud/Hardlink)."""

import ctypes
import heapq
import os
import shutil
import struct
from array import array
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

from .common import (
    CLOUD_PLACEHOLDER_ATTRS,
    FILE_ATTR_REPARSE,
    IS_WIN,
    is_admin,
    physical_file_size,
)

_U16, _U32, _U64 = struct.Struct("<H"), struct.Struct("<I"), struct.Struct("<Q")
_II = struct.Struct("<II")
_HDR = struct.Struct("<4sHH12xHHI4xQ")
_ATT = struct.Struct("<IIBB6xIH")
_SI = struct.Struct("<8xQ16xI")
_REF = (1 << 48) - 1
_ROOT = 5
_EPOCH = 11644473600
_WOF_NAME_UTF16 = "WofCompressedData".encode("utf-16-le")


@dataclass
class DiskTree:
    root: str
    sizes: Dict[str, int] = field(default_factory=dict)  # Physical allocated bytes on disk
    logical_sizes: Dict[str, int] = field(default_factory=dict)  # Nominal/logical EOF bytes
    kids: Dict[str, List[str]] = field(default_factory=dict)
    files_here: Dict[str, int] = field(default_factory=dict)
    big_files: List[Tuple[int, str, float]] = field(default_factory=list)
    file_logical: Dict[str, int] = field(default_factory=dict)
    hardlinked_dirs: Dict[str, int] = field(default_factory=dict)  # Shared hardlink bytes inside dir
    used: int = 0
    scanned: int = 0  # Physical bytes of user/OS files
    logical_scanned: int = 0  # Logical bytes before Sparse/WOF deduction
    ntfs_meta_bytes: int = 0  # Physical bytes of NTFS system metafiles ($MFT, $UsnJrnl, $LogFile...)
    engine: str = "MFT"


def list_drives() -> List[str]:
    if not IS_WIN:
        return [os.path.expanduser("~")]
    k = ctypes.windll.kernel32
    mask = k.GetLogicalDrives()
    out: List[str] = []
    for i in range(26):
        if not (mask >> i & 1):
            continue
        r = f"{chr(65 + i)}:\\"
        if k.GetDriveTypeW(r) != 3:
            continue
        fs = ctypes.create_unicode_buffer(32)
        if k.GetVolumeInformationW(r, None, 0, None, None, None, fs, 32):
            if fs.value in ("NTFS", "ReFS", "exFAT"):
                out.append(r)
    return out


def mft_supported(root: str) -> bool:
    if not IS_WIN or len(root.rstrip("\\")) != 2 or not is_admin():
        return False
    fs = ctypes.create_unicode_buffer(32)
    ctypes.windll.kernel32.GetVolumeInformationW(root[:2] + "\\", None, 0, None, None, None, fs, 32)
    return fs.value == "NTFS"


def _runs(buf, p: int) -> List[Tuple[int, int]]:
    out, lcn = [], 0
    while p < len(buf) and buf[p]:
        nl, no = buf[p] & 0xF, buf[p] >> 4
        if p + 1 + nl + no > len(buf):
            break
        n = int.from_bytes(buf[p + 1:p + 1 + nl], "little")
        lcn += int.from_bytes(buf[p + 1 + nl:p + 1 + nl + no], "little", signed=True)
        out.append((lcn, n))
        p += 1 + nl + no
    return out


def _runs_allocated_clusters(buf, p: int, end: int) -> int:
    """Đếm chính xác số cluster VẬT LÝ được cấp phát trên ổ (bỏ qua hoàn toàn Sparse runs có no == 0)."""
    tot = 0
    limit = min(len(buf), end)
    while p < limit and buf[p]:
        hdr = buf[p]
        nl, no = hdr & 0xF, hdr >> 4
        nxt = p + 1 + nl + no
        if nxt > limit or nl == 0:
            break
        if no > 0:
            tot += int.from_bytes(buf[p + 1:p + 1 + nl], "little")
        p = nxt
    return tot


def _fixup(buf, o: int, rs: int):
    uo = _U16.unpack_from(buf, o + 4)[0]
    for k in range(1, rs // 512 + 1):
        buf[o + k * 512 - 2:o + k * 512] = buf[o + uo + 2 * k:o + uo + 2 * k + 2]


def _attrs(rec, rs: int):
    a = _U16.unpack_from(rec, 0x14)[0]
    while a < rs:
        t, ln = _II.unpack_from(rec, a)
        if t == 0xFFFFFFFF or not ln:
            return
        yield t, a
        a += ln


def _read_rec(f, off: int, rs: int, bps: int) -> bytearray:
    start = off - off % bps
    f.seek(start)
    data = f.read(-(-(off - start + rs) // bps) * bps)
    rec = bytearray(data[off - start:off - start + rs])
    _fixup(rec, 0, rs)
    return rec


def _disk_off(runs: List[Tuple[int, int]], off: int, cs: int) -> int:
    vcn, acc = off // cs, 0
    for lcn, n in runs:
        if vcn < acc + n:
            return (lcn + vcn - acc) * cs + off % cs
        acc += n
    raise ValueError("MFT offset ngoài vùng dữ liệu")


def _mft_runs(f, mft_off: int, cs: int, rs: int, bps: int) -> Tuple[List[Tuple[int, int]], int]:
    rec0 = _read_rec(f, mft_off, rs, bps)
    ext: Dict[int, List[Tuple[int, int]]] = {}
    total, alist = 0, None
    for t, a in _attrs(rec0, rs):
        if t == 0x20:
            alist = a
        elif t == 0x80 and rec0[a + 8]:
            vcn = _U64.unpack_from(rec0, a + 0x10)[0]
            ext[vcn] = _runs(rec0, a + _U16.unpack_from(rec0, a + 0x20)[0])
            if vcn == 0:
                total = _U64.unpack_from(rec0, a + 0x38)[0] // rs
    if alist is not None and not rec0[alist + 8]:
        v = alist + _U16.unpack_from(rec0, alist + 0x14)[0]
        end = v + _U32.unpack_from(rec0, alist + 0x10)[0]
        seen = set()
        while v < end:
            t, ln = _U32.unpack_from(rec0, v)[0], _U16.unpack_from(rec0, v + 4)[0]
            ref = _U64.unpack_from(rec0, v + 0x10)[0] & _REF
            if t == 0x80 and ref and ref not in seen:
                seen.add(ref)
                known = [x for k in sorted(ext) for x in ext[k]]
                r = _read_rec(f, _disk_off(known, ref * rs, cs), rs, bps)
                for t2, a2 in _attrs(r, rs):
                    if t2 == 0x80 and r[a2 + 8]:
                        ext[_U64.unpack_from(r, a2 + 0x10)[0]] = _runs(r, a2 + _U16.unpack_from(r, a2 + 0x20)[0])
            if not ln:
                break
            v += ln
    return [x for k in sorted(ext) for x in ext[k]], total


def scan_mft(
    root: str,
    progress: Optional[Callable[[str, int], None]] = None,
    cancelled: Callable[[], bool] = lambda: False,
    keep_min: int = 1024 ** 2,  # Lưu chi tiết mọi thư mục >= 1 MB để Cây thư mục hiển thị đầy đủ
    top_files: int = 400,
) -> DiskTree:
    root = root[:2] + "\\"
    with open("\\\\.\\" + root[:2], "rb", buffering=0) as f:
        boot = f.read(512)
        bps, spc = _U16.unpack_from(boot, 0x0B)[0], boot[0x0D]
        cs = bps * (spc if spc <= 128 else 1 << (256 - spc))
        cpr = struct.unpack_from("<b", boot, 0x40)[0]
        rs = cs * cpr if cpr > 0 else 1 << -cpr
        runs, n = _mft_runs(f, _U64.unpack_from(boot, 0x30)[0] * cs, cs, rs, bps)

        parent = array("q", [-1]) * n
        name: List[Optional[str]] = [None] * n
        phys = array("Q", [0]) * n
        logical = array("Q", [0]) * n
        resident_bytes = 0
        mtime = array("Q", [0]) * n
        attrs = array("I", [0]) * n
        isdir = bytearray(n)
        nlinks = bytearray(n)  # Số lượng hardlink Win32 thật (namespace != 2) của bản ghi
        nsec = rs // 512
        idx, chunk = 0, max(rs, 16 * 1024 * 1024 // cs * cs)

        for lcn, cnt in runs:
            left = cnt * cs
            f.seek(lcn * cs)
            while left > 0 and idx < n:
                if cancelled():
                    raise InterruptedError
                buf = bytearray(f.read(min(chunk, left)))
                left -= len(buf)
                for o in range(0, len(buf) - rs + 1, rs):
                    i = idx
                    idx += 1
                    if i >= n:
                        break
                    sig, uo, _, a, flags, used, base = _HDR.unpack_from(buf, o)
                    if sig != b"FILE" or not (flags & 1):
                        continue
                    for k in range(1, nsec + 1):
                        p, s = o + k * 512 - 2, o + uo + 2 * k
                        buf[p:p + 2] = buf[s:s + 2]
                    base &= _REF
                    tgt = base or i
                    if not base and (flags & 2):
                        isdir[i] = 1
                    a += o
                    end = o + min(used, rs)
                    while a + 24 <= end:
                        t, ln, nr, nl, vlen, voff = _ATT.unpack_from(buf, a)
                        if t > 0x80 or not ln or a + ln > end:
                            break
                        if t == 0x10 and a + voff + 28 <= end:
                            mtime[tgt], attrs[tgt] = _SI.unpack_from(buf, a + voff)
                        elif t == 0x30:
                            v = a + voff
                            if v + 0x42 <= end and buf[v + 0x41] != 2:
                                if nlinks[tgt] < 250:
                                    nlinks[tgt] += 1
                                if name[tgt] is None:
                                    parent[tgt] = _U64.unpack_from(buf, v)[0] & _REF
                                    nlen = buf[v + 0x40]
                                    name[tgt] = buf[v + 0x42:v + 0x42 + 2 * nlen].decode("utf-16-le", "replace")
                        elif t == 0x80:
                            # Đọc cả luồng dữ liệu chính ($DATA, nl==0) và luồng nén hệ thống WofCompressedData (nl==17)
                            is_main = (nl == 0)
                            is_wof = False
                            if nl == 17:
                                noff = _U16.unpack_from(buf, a + 0x0A)[0]
                                if a + noff + 34 <= end and buf[a + noff:a + noff + 34] == _WOF_NAME_UTF16:
                                    is_wof = True
                            if is_main or is_wof:
                                if not nr:
                                    if is_main:
                                        logical[tgt] += vlen
                                        phys[tgt] += vlen
                                        if tgt >= 24:
                                            resident_bytes += vlen
                                else:
                                    vcn = _U64.unpack_from(buf, a + 0x10)[0]
                                    droff = _U16.unpack_from(buf, a + 0x20)[0]
                                    if is_main and not vcn and a + 0x38 <= end:
                                        logical[tgt] += _U64.unpack_from(buf, a + 0x30)[0]
                                    if a + droff < a + ln:
                                        phys[tgt] += _runs_allocated_clusters(buf, a + droff, a + ln) * cs
                        a += ln
                if progress:
                    progress(root, idx)

    raw_meta = sum(int(phys[m]) for m in range(min(24, n)))
    ntfs_meta = max(0, raw_meta - resident_bytes)
    return _build_tree(root, parent, name, phys, logical, nlinks, mtime, isdir, attrs, keep_min, top_files, ntfs_meta)


def _build_tree(root, parent, name, phys, logical, nlinks, mtime, isdir, attrs, keep_min, top_files, ntfs_meta) -> DiskTree:
    n = len(parent)
    path: List[Optional[str]] = [None] * n
    path[_ROOT] = root

    def dir_path(i: int) -> Optional[str]:
        chain = []
        while path[i] is None:
            if i < 24 or not isdir[i] or (attrs[i] & FILE_ATTR_REPARSE) or parent[i] < 0 or parent[i] >= n:
                return None
            chain.append(i)
            i = parent[i]
        p = path[i]
        for j in reversed(chain):
            p = path[j] = os.path.join(p, name[j])
        return p

    own_phys = array("Q", [0]) * n
    own_log = array("Q", [0]) * n
    own_hl = array("Q", [0]) * n
    heap: List[Tuple[int, int]] = []

    for i in range(24, n):
        if isdir[i] or name[i] is None or (attrs[i] & CLOUD_PLACEHOLDER_ATTRS):
            continue
        pi = parent[i]
        if 0 <= pi < n and (path[pi] is not None or dir_path(pi) is not None):
            ps = phys[i]
            ls = logical[i] or ps
            own_phys[pi] += ps
            own_log[pi] += ls
            if nlinks[i] > 1:
                own_hl[pi] += ps
            if len(heap) < top_files:
                heapq.heappush(heap, (ps, i))
            elif ps > heap[0][0]:
                heapq.heapreplace(heap, (ps, i))

    dirs = [i for i in range(n) if path[i] is not None or (isdir[i] and dir_path(i) is not None)]
    tot_phys = array("Q", own_phys)
    tot_log = array("Q", own_log)
    tot_hl = array("Q", own_hl)
    for d in sorted(dirs, key=lambda d: path[d].count("\\"), reverse=True):
        if d != _ROOT:
            pd = parent[d]
            tot_phys[pd] += tot_phys[d]
            tot_log[pd] += tot_log[d]
            tot_hl[pd] += tot_hl[d]

    tree = DiskTree(
        root=root,
        scanned=int(tot_phys[_ROOT]),
        logical_scanned=int(tot_log[_ROOT]),
        ntfs_meta_bytes=int(ntfs_meta),
        engine="NTFS $MFT (Physical Clusters)",
    )
    kids: Dict[int, List[int]] = {}
    for d in dirs:
        if tot_phys[d] >= keep_min or d == _ROOT:
            dp = path[d]
            tree.sizes[dp] = int(tot_phys[d])
            tree.logical_sizes[dp] = int(tot_log[d])
            tree.files_here[dp] = int(own_phys[d])
            if tot_hl[d] > 0:
                tree.hardlinked_dirs[dp] = int(tot_hl[d])
            if d != _ROOT:
                kids.setdefault(parent[d], []).append(d)

    for p, ks in kids.items():
        if path[p] is not None:
            tree.kids[path[p]] = [path[k] for k in sorted(ks, key=lambda k: -tot_phys[k])]

    big_list: List[Tuple[int, str, float]] = []
    for s, i in heap:
        fp = os.path.join(path[parent[i]], name[i])
        ts = max(0.0, mtime[i] / 1e7 - _EPOCH)
        big_list.append((int(s), fp, ts))
        ls = int(logical[i] or s)
        if ls != int(s):
            tree.file_logical[fp] = ls
    tree.big_files = sorted(big_list, reverse=True)

    try:
        tree.used = shutil.disk_usage(root).used
    except OSError:
        tree.used = tree.scanned + tree.ntfs_meta_bytes
    return tree


def scan_disk_walk(
    root: str,
    progress: Optional[Callable[[str, int], None]] = None,
    cancelled: Callable[[], bool] = lambda: False,
    keep_min: int = 1024 ** 2,
    top_files: int = 400,
) -> DiskTree:
    """Fallback quét đa ổ nếu ổ là exFAT/ReFS hoặc chưa chạy Admin — vẫn đo chuẩn byte vật lý & lọc Hardlink."""
    tree = DiskTree(root=root, engine="Scandir (Physical Bytes)")
    heap: List[Tuple[int, str, float]] = []
    seen_inodes: Set[Tuple[int, int]] = set()
    counter = [0]

    def walk(path: str) -> Tuple[int, int]:
        tot_p = own_p = 0
        tot_l = own_l = 0
        subs: List[Tuple[str, int]] = []
        try:
            with os.scandir(path) as it:
                for e in it:
                    if cancelled():
                        break
                    try:
                        st = e.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    attrs = getattr(st, "st_file_attributes", 0)
                    if e.is_dir(follow_symlinks=False):
                        if (attrs & FILE_ATTR_REPARSE) or e.is_symlink():
                            continue
                        sp, sl = walk(e.path)
                        tot_p += sp
                        tot_l += sl
                        if sp >= keep_min:
                            subs.append((e.path, sp))
                    else:
                        if (attrs & (FILE_ATTR_REPARSE | CLOUD_PLACEHOLDER_ATTRS)) or e.is_symlink():
                            continue
                        lsz = int(st.st_size)
                        if lsz >= 65536:
                            try:
                                lst = os.lstat(e.path)
                                if lst.st_ino:
                                    key = (lst.st_dev, lst.st_ino)
                                    if key in seen_inodes:
                                        continue
                                    seen_inodes.add(key)
                            except OSError:
                                pass
                        psz = physical_file_size(e.path, st)
                        own_p += psz
                        own_l += lsz
                        if lsz != psz and psz >= 4 * 1024 ** 2:
                            tree.file_logical[e.path] = lsz
                        if len(heap) < top_files:
                            heapq.heappush(heap, (psz, e.path, st.st_mtime))
                        elif psz > heap[0][0]:
                            heapq.heapreplace(heap, (psz, e.path, st.st_mtime))
                        counter[0] += 1
                        if progress and counter[0] % 5000 == 0:
                            progress(path, counter[0])
        except OSError:
            pass
        tot_p += own_p
        tot_l += own_l
        if tot_p >= keep_min or path == root:
            tree.sizes[path] = tot_p
            tree.logical_sizes[path] = tot_l
            tree.files_here[path] = own_p
        if subs:
            tree.kids[path] = [p for p, _ in sorted(subs, key=lambda x: -x[1])]
        return tot_p, tot_l

    sp, sl = walk(root)
    tree.scanned = sp
    tree.logical_scanned = sl
    try:
        tree.used = shutil.disk_usage(root).used
    except OSError:
        tree.used = tree.scanned
    tree.big_files = sorted(heap, reverse=True)
    return tree


def scan_drive(
    root: str,
    progress: Optional[Callable[[str, int], None]] = None,
    cancelled: Callable[[], bool] = lambda: False,
) -> DiskTree:
    if mft_supported(root):
        try:
            return scan_mft(root, progress=progress, cancelled=cancelled)
        except InterruptedError:
            raise
        except OSError:
            pass
    return scan_disk_walk(root, progress=progress, cancelled=cancelled)


def top_level_paths(paths: List[str]) -> List[str]:
    keep = sorted(set(paths), key=len)
    out: List[str] = []
    for p in keep:
        low = p.lower()
        if not any(low == q.lower() or low.startswith(q.lower() + os.sep) for q in out):
            out.append(p)
    return out


def forget_path(tree: DiskTree, path: str):
    is_file = path not in tree.sizes
    size = tree.sizes.get(path) or next((s for s, p, _ in tree.big_files if p == path), 0)
    pre = path + os.sep
    for k in [k for k in list(tree.sizes.keys()) if k == path or k.startswith(pre)]:
        tree.sizes.pop(k, None)
        tree.logical_sizes.pop(k, None)
        tree.kids.pop(k, None)
        tree.files_here.pop(k, None)
        tree.hardlinked_dirs.pop(k, None)
    tree.big_files = [f for f in tree.big_files if f[1] != path and not f[1].startswith(pre)]
    for v in tree.kids.values():
        if path in v:
            v.remove(path)
    parent = os.path.dirname(path)
    if is_file and parent in tree.files_here:
        tree.files_here[parent] = max(0, tree.files_here[parent] - size)
    d = path
    while d != tree.root:
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
        if d in tree.sizes:
            tree.sizes[d] = max(0, tree.sizes[d] - size)
    tree.scanned = max(0, tree.scanned - size)
    tree.used = max(0, tree.used - size)
