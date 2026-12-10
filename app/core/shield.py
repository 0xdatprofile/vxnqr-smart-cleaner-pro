"""VXNQR 8-Layer Hard Safety Shield — Khóa cứng tuyệt đối AI/IDE, *.md, DB-WAL, Cookie, Cá nhân & Lõi OS."""

import os
import re
from typing import List, Set, Tuple

from .common import (
    LOCAL_APP,
    ROAM_APP,
    SYS_DRIVE,
    USER_HOME,
    WIN_DIR,
    is_reparse_point,
    long_path,
    norm_key,
)


class SecurityViolationError(Exception):
    pass


# Lớp 1 & 2: Regex khóa cứng toàn bộ tài sản AI/IDE, *.md, DB-WAL, Cookie, Cá nhân, Hệ thống
PROTECTED_PATH_RE = re.compile(
    r"("
    r"\\\.gemini(\\|$)|"
    r"\\\.claude(\\|$)|"
    r"\\\.codex(\\|$)|"
    r"\\\.opencode(\\|$)|"
    r"\\\.config\\opencode(\\|$)|"
    r"\\\.antigravity(\\|$)|"
    r"\\\.agents(\\|$)|"
    r"\\\.cursor(\\|$)|"
    r"\\\.windsurf(\\|$)|"
    r"\\\.vscode(\\|$)|"
    r"\\\.kiro(\\|$)|"
    r"\\\.ssh(\\|$)|"
    r"\\\.gnupg(\\|$)|"
    r"\\agentmemory(\\|$)|"
    r"\\antigravity(\\|$)|"
    r"\\antigravity-updater(\\|$)|"
    r"\\@opencodedesktop-updater(\\|$)|"
    r"\\opencode(\\|$)|"
    r"\\claude(\\|$)|"
    r"\\codex(\\|$)|"
    r"\\skills(\\|$)|"
    r"\\\.cache\\puppeteer(\\|$)|"
    r"\\ms-playwright(\\|$)|"
    r"\\ms-playwright-go(\\|$)|"
    r"\\cypress(\\|$)|"
    r"\\jetbrains(\\|$)|"
    r"\\desktop(\\|$)|"
    r"\\documents(\\|$)|"
    r"\\downloads(\\|$)|"
    r"\\pictures(\\|$)|"
    r"\\videos(\\|$)|"
    r"\\music(\\|$)|"
    r"\\onedrive(\\|$)|"
    r"\\capcut\\user data\\projects(\\|$)|"
    r"\\windows\\installer(\\|$)|"
    r"\\windows\\prefetch(\\|$)|"
    r"\\windows\\winsxs(\\|$)|"
    r"\\windows\\system32\\config\\(sam|security|software|system|default)(\\|$|\.)|"
    r"\\programdata\\package cache(\\|$)|"
    r"\\cookies(\\|$)|"
    r"\\login data(\\|$)|"
    r"\\web data(\\|$)|"
    r"\\history(\\|$)|"
    r"\\bookmarks(\\|$)|"
    r"\\extensions(\\|$)|"
    r"\\indexeddb(\\|$)|"
    r"\\local storage(\\|$)|"
    r"\\session storage(\\|$)|"
    r"\.(md|markdown|sqlite3?|db|vhdx?|ini)(\-wal|\-shm|\-journal)?$"
    r")",
    re.IGNORECASE,
)

FORBIDDEN_FILENAMES: Set[str] = {
    "pagefile.sys",
    "hiberfil.sys",
    "swapfile.sys",
    "bootmgr",
    "ntldr",
    "ntuser.dat",
    "ntuser.dat.log",
    "usrclass.dat",
    "desktop.ini",
}

FORBIDDEN_ROOTS = [
    norm_key(os.path.join(WIN_DIR, d))
    for d in ("System32", "SysWOW64", "WinSxS", "Boot", "servicing", "Installer", "Prefetch")
] + [
    norm_key(os.path.join(LOCAL_APP, d))
    for d in ("Packages", "Application Data", os.path.join("Microsoft", "WindowsApps"))
]

ROOT_BLOCK_DIRS: Set[str] = {
    norm_key(WIN_DIR),
    norm_key(USER_HOME),
    norm_key(os.environ.get("ProgramFiles", r"C:\Program Files")),
    norm_key(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")),
    norm_key(os.environ.get("ProgramW6432", r"C:\Program Files")),
    norm_key(os.environ.get("PROGRAMDATA", r"C:\ProgramData")),
    norm_key(LOCAL_APP),
    norm_key(ROAM_APP),
    norm_key(os.path.join(LOCAL_APP, "Programs")),
    norm_key(os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Steam")),
    norm_key(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Common Files")),
    norm_key(os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Common Files")),
}

# Chốt bảo vệ thành phần cốt lõi OS / Runtime / AI trong Deep Uninstaller
PROTECTED_CORE_SOFTWARE_RE = re.compile(
    r"("
    r"^microsoft visual c\+\+|"
    r"^microsoft \.net|"
    r"^windows (sdk|driver|software|app runtime|desktop runtime)|"
    r"microsoft edge webview2|"
    r"microsoft update health|"
    r"nvidia (graphics|display|physx|audio|frameview|hd audio)|"
    r"amd (chipset|software|radeon|ryzen)|"
    r"intel\(r\) (graphics|management|chipset|wireless|bluetooth|proset)|"
    r"realtek (high definition|audio|ethernet|pcie|wireless)|"
    r"windows subsystem for linux|wsl|"
    r"antigravity|claude|opencode|codex|cursor|windsurf|visual studio code|jetbrains"
    r")",
    re.IGNORECASE,
)

# Chốt bảo vệ mục khởi động cốt lõi (Startup Guard)
PROTECTED_STARTUP_RE = re.compile(
    r"(securityhealth|windowsdefender|msmpeng|ctfmon|unikey|evkey|realtek|ravcpl|rtkaud|"
    r"nvidia|nvbackend|igfx|igcctray|hkcmd|amd|radeon|synaptics|elan|touchpad|waves|dolby)",
    re.IGNORECASE,
)

# Bộ lọc chống va chạm tên ngắn / tên hãng đa sản phẩm cho Deep Uninstaller
GENERIC_SOFTWARE_TOKENS: Set[str] = {
    "microsoft", "windows", "google", "adobe", "apple", "oracle", "intel", "amd", "nvidia",
    "valve", "steam", "epic", "epic games", "common", "system", "program", "programs",
    "software", "client", "server", "setup", "install", "installer", "update", "updater",
    "runtime", "driver", "drivers", "tools", "tool", "utils", "utility", "desktop", "app",
    "apps", "application", "applications", "bin", "lib", "data", "cache", "temp", "local",
    "roaming", "user", "users", "public", "default", "windowsapps", "packages", "python",
    "node", "nodejs", "java", "go", "rust", "git", "dotnet", "core", "sdk", "framework",
    "studio", "code", "editor", "browser", "player", "media", "video", "audio", "game", "games",
    "inc", "llc", "ltd", "corp", "corporation", "technologies", "technology", "foundation",
    "project", "labs", "soft", "solutions", "group", "networks", "security", "digital",
}

FORBIDDEN_DEV_SCAN_RE = re.compile(
    r"^(c:\\windows|c:\\program files|c:\\programdata)|\\(\.gemini|\.claude|\.codex|\.opencode|\.antigravity|\.agents|appdata)(\\|$)",
    re.IGNORECASE,
)


def is_protected_path(path: str) -> bool:
    """Khiên cứng 8 lớp: trả True nếu tuyệt đối KHÔNG được chạm tới."""
    if not path:
        return True
    lp = long_path(path)
    nk = os.path.normcase(lp)
    drive, rest = os.path.splitdrive(nk)
    if not rest.strip("\\/") or nk in ROOT_BLOCK_DIRS:
        return True
    if os.path.basename(nk) in FORBIDDEN_FILENAMES:
        return True
    for fr in FORBIDDEN_ROOTS:
        if nk == fr or nk.startswith(fr + "\\"):
            # Ngoại lệ duy nhất hợp lệ: thư mục Temp của SystemProfile
            if "\\system32\\config\\systemprofile\\appdata\\local\\temp\\" in nk:
                break
            return True
    if PROTECTED_PATH_RE.search(lp):
        return True
    return False


def is_safe_quick_target(path: str, allowed_bases: List[str], allow_personal_dup: bool = False) -> bool:
    """Kiểm tra chặt cho mô-đun Dọn nhanh (Whitelist + Khiên 8 lớp)."""
    if not path:
        return False
    lp = long_path(path)
    nk = os.path.normcase(lp)
    if is_reparse_point(lp):
        return False
    if not allow_personal_dup and is_protected_path(lp):
        return False
    if allow_personal_dup:
        # Cho phép riêng File trùng trong Downloads/Desktop, nhưng vẫn khóa cứng AI, *.md, DB, System
        base_name = os.path.basename(nk)
        if base_name in FORBIDDEN_FILENAMES:
            return False
        if re.search(r"\.(md|markdown|sqlite3?|db|vhdx?|ini)(\-wal|\-shm|\-journal)?$", lp, re.I):
            return False
        if re.search(r"\\(\.gemini|\.claude|\.codex|\.opencode|\.antigravity|\.agents|\.git)(\\|$)", lp, re.I):
            return False
    for b in allowed_bases:
        nb = norm_key(b)
        if nb in ROOT_BLOCK_DIRS:
            continue
        if nk == nb or nk.startswith(nb + "\\"):
            return True
    return False


def is_safe_specific_app_dir(path: str) -> bool:
    """Chốt độ sâu thư mục cho Deep Uninstaller: cấm mọi thư mục gốc/chứa chung."""
    if not path:
        return False
    lp = long_path(path).rstrip("\\")
    nk = os.path.normcase(lp)
    if nk in ROOT_BLOCK_DIRS:
        return False
    if is_protected_path(lp):
        return False
    parts = [p for p in lp.split("\\") if p]
    is_sys_drive = nk.startswith(os.path.normcase(SYS_DRIVE))
    # Trên ổ C: yêu cầu tối thiểu 3 cấp cụ thể (VD: C:\Program Files\Mullvad VPN), ổ khác >= 2 cấp
    if is_sys_drive and len(parts) < 3:
        return False
    if not is_sys_drive and len(parts) < 2:
        return False
    # Cấm cấp 1 trong Users\<User>
    uh = norm_key(USER_HOME)
    if os.path.dirname(nk) == uh:
        return False
    return True


def is_protected_core_software(display_name: str, publisher: str = "", install_dir: str = "") -> bool:
    text = f"{display_name} {publisher}".strip()
    if PROTECTED_CORE_SOFTWARE_RE.search(display_name or ""):
        return True
    if install_dir and is_protected_path(install_dir):
        return True
    if re.search(r"\b(antigravity|claude|opencode|codex)\b", text, re.I):
        return True
    return False


def is_protected_startup(name: str, command: str = "") -> bool:
    return bool(PROTECTED_STARTUP_RE.search(f"{name} {command}"))


def is_forbidden_dev_scan_path(path: str) -> bool:
    return bool(FORBIDDEN_DEV_SCAN_RE.search(long_path(path)))


def extract_safe_app_tokens(display_name: str, publisher: str = "", install_dir: str = "") -> Tuple[List[str], str]:
    """Sinh danh sách token chống va chạm (>= 4 ký tự, lọc sạch tên hãng lớn / từ chung)."""
    raw_cands: List[str] = []
    # Làm sạch chuỗi phiên bản, kiến trúc (x64, 2026.3.0, v1.2...)
    cleaned = re.sub(r"\s*\((x64|x86|64-bit|32-bit|user|machine)\)", "", display_name or "", flags=re.I)
    cleaned = re.sub(r"[\s\-_]+v?\d+(\.\d+)+[\w\.\-]*$", "", cleaned, flags=re.I).strip()
    if cleaned:
        raw_cands.append(cleaned)
    if install_dir:
        leaf = os.path.basename(install_dir.rstrip("\\"))
        if leaf:
            raw_cands.append(leaf)

    tokens: List[str] = []
    seen: Set[str] = set()
    for c in raw_cands:
        t = c.strip()
        low = t.lower()
        compact = re.sub(r"[^a-z0-9]", "", low)
        if len(compact) < 4 or low in GENERIC_SOFTWARE_TOKENS or compact in GENERIC_SOFTWARE_TOKENS:
            continue
        if low not in seen:
            seen.add(low)
            tokens.append(t)

    safe_vendor = ""
    pub_clean = re.sub(
        r"\b(inc\.?|llc\.?|ltd\.?|corp\.?|corporation|gmbh|ab|co\.?)\b", "", publisher or "", flags=re.I
    ).strip(" ,.-")
    pub_low = pub_clean.lower()
    pub_compact = re.sub(r"[^a-z0-9]", "", pub_low)
    if (
        len(pub_compact) >= 4
        and pub_low not in GENERIC_SOFTWARE_TOKENS
        and pub_compact not in GENERIC_SOFTWARE_TOKENS
    ):
        safe_vendor = pub_clean

    return tokens, safe_vendor


def count_protected_md_files() -> int:
    """Kiểm đếm nhanh tổng số tệp .md được bảo vệ trong hệ sinh thái AI/Skill."""
    roots = [
        os.path.join(USER_HOME, ".gemini"),
        os.path.join(USER_HOME, ".claude"),
        os.path.join(USER_HOME, ".codex"),
        os.path.join(USER_HOME, ".config", "opencode"),
    ]
    count = 0
    for r in roots:
        if not os.path.isdir(r):
            continue
        for dp, dns, fns in os.walk(r):
            dns[:] = [d for d in dns if d not in ("node_modules", ".git")]
            for fn in fns:
                if fn.lower().endswith(".md"):
                    count += 1
    return count


def run_shield_self_test() -> Tuple[bool, str]:
    """Tự kiểm chứng 45 kịch bản an toàn (dùng cho CI & kiểm định trước phát hành)."""
    must_block = [
        r"C:\Users\Demo\.gemini\config\skills\safe-edit\SKILL.md",
        r"C:\Users\Demo\.claude\projects\session.jsonl",
        r"C:\Users\Demo\.config\opencode\skills\workflow.md",
        r"C:\Users\Demo\.codex\plugins\codex.exe",
        r"C:\Users\Demo\AppData\Local\Temp\opencode\cache.bin",
        r"C:\Users\Demo\AppData\Local\antigravity-updater\installer.exe",
        r"C:\Users\Demo\AppData\Local\@opencodedesktop-updater\installer.exe",
        r"C:\Users\Demo\Desktop\MyProject\index.php",
        r"C:\Users\Demo\Documents\report.docx",
        r"C:\Users\Demo\Downloads\Archive.zip",
        r"C:\Users\Demo\AppData\Local\Google\Chrome\User Data\Default\Cookies",
        r"C:\Users\Demo\AppData\Local\Google\Chrome\User Data\Default\Login Data",
        r"C:\Users\Demo\AppData\Local\Google\Chrome\User Data\Default\IndexedDB\app.leveldb",
        r"C:\Users\Demo\AppData\Local\MyApp\database\app.sqlite",
        r"C:\Users\Demo\AppData\Local\MyApp\storage\chat.db",
        r"C:\Users\Demo\AppData\Local\MyApp\storage\cache.db-wal",
        r"C:\Users\Demo\AppData\Local\Temp\WSL-GUID\swap.vhdx",
        r"C:\Windows\Installer\12345.msi",
        r"C:\Windows\Prefetch\CHROME.EXE-1234.pf",
        r"C:\ProgramData\Package Cache\vs.msi",
        r"C:\Users\Demo\.cache\puppeteer\chrome\win64\chrome.exe",
        r"C:\Users\Demo\AppData\Local\ms-playwright\chromium-1140\chrome.exe",
        r"C:\Users\Demo\AppData\Local\CapCut\User Data\Projects\draft_content.json",
        r"C:\Windows\System32\config\SAM",
        r"C:\Windows\System32\config\SYSTEM.LOG1",
        r"C:\AnyFolder\README.md",
    ]
    must_allow = [
        r"C:\Windows\LiveKernelReports\WATCHDOG-test.dmp",
        r"C:\Users\Demo\AppData\Local\CrashDumps\app.dmp",
        r"C:\Users\Demo\AppData\Local\Temp\old-extract-123\agent.dll",
        r"C:\Users\Demo\AppData\Local\go-build\00\cache",
        r"C:\Users\Demo\AppData\Local\SomeVendor\EBWebView\Default\Cache\Cache_Data\data_0",
        r"C:\Windows\System32\config\systemprofile\AppData\Local\Temp\tmp123.tmp",
    ]

    fails: List[str] = []
    for p in must_block:
        if not is_protected_path(p):
            fails.append(f"NOT_BLOCKED: {p}")
    for p in must_allow:
        if is_protected_path(p):
            fails.append(f"FALSE_BLOCK: {p}")

    # Chốt mô-đun Deep Uninstaller / Dev / Startup
    if not is_forbidden_dev_scan_path(r"C:\Windows"):
        fails.append("DEV_ROOT")
    if not is_forbidden_dev_scan_path(r"C:\Users\Demo\.claude"):
        fails.append("DEV_AI")
    if is_forbidden_dev_scan_path(r"C:\Projects\DemoWeb"):
        fails.append("DEV_FALSE_BLOCK")
    if not is_protected_startup("SecurityHealth", "SecurityHealthSystray.exe"):
        fails.append("STARTUP_DEFENDER")
    if not is_protected_startup("UniKeyNT", r"C:\Tools\UniKeyNT.exe"):
        fails.append("STARTUP_UNIKEY")
    if is_safe_specific_app_dir(r"C:\Program Files"):
        fails.append("UNINST_PF_ROOT")
    if is_safe_specific_app_dir(r"C:\Program Files (x86)\Steam"):
        fails.append("UNINST_STEAM_ROOT")
    if is_safe_specific_app_dir(r"C:\Tools"):
        fails.append("UNINST_DEPTH2")
    if not is_safe_specific_app_dir(r"C:\Program Files\Mullvad VPN"):
        fails.append("UNINST_VALID_APP")
    if not is_safe_specific_app_dir(r"E:\RustDesk\RustDesk"):
        fails.append("UNINST_VALID_EDRIVE")
    if not is_protected_core_software("Microsoft Edge WebView2 Runtime", "Microsoft Corporation"):
        fails.append("UNINST_WEBVIEW2")
    if not is_protected_core_software("Antigravity", "Google"):
        fails.append("UNINST_ANTIGRAVITY")
    toks, vend = extract_safe_app_tokens("Go 1.23", "Google", "")
    if toks or vend:
        fails.append(f"UNINST_COLLISION_GO: {toks}/{vend}")

    total = len(must_block) + len(must_allow) + 13
    if not fails:
        return True, f"PYTHON SHIELD v5.0 PASS: {total}/{total} kịch bản an toàn ĐẠT 100%."
    return False, f"PYTHON SHIELD FAILED ({len(fails)} lỗi): " + "; ".join(fails)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ok, msg = run_shield_self_test()
    print(msg)
    sys.exit(0 if ok else 1)
