export interface QuickCat {
  id: string;
  name: string;
  group: string;
  description: string;
  def: boolean;
  size: number;
  count: number;
  items: number;
  shield: number;
  done: boolean;
  error: string;
}

export interface QuickDetailItem {
  path: string;
  name: string;
  size: number;
  n: number;
}

export interface CleanSummary {
  freed_bytes: number;
  deleted_files: number;
  skipped_files: number;
}

export interface DriveVol {
  root: string;
  total: number;
  free: number;
  used: number;
  sys: boolean;
}

export interface DiskRow {
  path: string;
  name: string;
  size: number;
  note: string;
  deletable: boolean;
  default?: boolean;
  file?: boolean;
  kids?: boolean;
}

export interface DiskGroup {
  group: string;
  total: number;
  can: number;
  rows: DiskRow[];
}

export interface DiskDirNode {
  path: string;
  name: string;
  total: number;
  parent: string;
  rows: DiskRow[];
}

export interface DiskScanDone {
  root: string;
  engine: string;
  scanned: number;
  used: number;
  secs: number;
  stopped: boolean;
  sel: Record<string, number>;
}

export interface AppItem {
  id: string;
  name: string;
  version: string;
  publisher: string;
  status_tag: string;
  install_dir: string;
  size: number;
  last_used: number | null;
  unused60: boolean;
  is_protected: boolean;
  is_orphaned: boolean;
  is_portable: boolean;
}

export interface RemnantRow {
  id: string;
  kind: string;
  scope: string;
  confidence: string;
  size: number;
  size_text: string;
  display_path: string;
  selected: boolean;
}

export interface StartupRow {
  id: string;
  name: string;
  command: string;
  scope: string;
  kind: string;
  enabled: boolean;
  is_protected: boolean;
  impact: string;
}

export interface DiskHealthItem {
  name: string;
  media: string;
  bus: string;
  size: number;
  health: string;
  pct: number | null;
  temp: number | null;
  temp_max: number | null;
  hours: number | null;
  errors: number;
  smart: boolean;
  level: "ok" | "warn" | "bad" | "unknown";
  issues: string[];
}

export interface RamSnapshot {
  total: number;
  used: number;
  free: number;
  pct: number;
}

export interface HardwareSnapshot {
  disks: DiskHealthItem[];
  vols: DriveVol[];
  ram: RamSnapshot;
  trim: boolean;
  admin: boolean;
  pc: string;
  user: string;
}

export interface ReqEntry {
  time: string;
  req: string;
  badge: string;
  label: string;
  metric: string;
  tone: "ok" | "info" | "warn" | "shield" | "danger" | "muted";
}

export interface AppMeta {
  version: string;
  repo: string;
  admin: boolean;
  md_count: number;
  docker_vhdx: boolean;
  pc: string;
  user: string;
}

export interface OtaInfo {
  ok: boolean;
  current: string;
  latest?: string;
  tag?: string;
  update_available?: boolean;
  release_url?: string;
  error?: string;
}

export const GROUP_COLORS: Record<string, string> = {
  "File trùng": "#f59e0b",
  "Bản cập nhật & Bộ cài cũ": "#06b6d4",
  "Trình duyệt": "#38bdf8",
  "Zalo PC": "#3b82f6",
  "Hệ thống Windows": "#10b981",
  "Lập trình & AI": "#14b8a6",
  "Build code": "#f97316",
  "Cache lập trình": "#10b981",
  "AI & model": "#06b6d4",
  "Docker / máy ảo": "#38bdf8",
  "Tải về & bộ cài": "#eab308",
  "Video": "#f43f5e",
  "Game": "#ec4899",
  "Hệ thống": "#64748b",
};

export function fmtBytes(b: number): string {
  const n = Math.max(0, Number(b) || 0);
  if (n < 1024) return `${Math.round(n)} B`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB`;
  return `${(n / 1024 ** 3).toFixed(2)} GB`;
}

export function fmtNum(n: number): string {
  return Math.round(n).toLocaleString("en-US");
}

export function topLevel(paths: string[]): string[] {
  const sorted = [...new Set(paths)].sort((a, b) => a.length - b.length);
  const out: string[] = [];
  for (const p of sorted) {
    const low = p.toLowerCase();
    if (!out.some((q) => low.startsWith(q.toLowerCase() + "\\"))) out.push(p);
  }
  return out;
}

type VxEvent =
  | { t: "q_cat"; cat: QuickCat }
  | { t: "q_status"; text: string }
  | { t: "q_prog"; ratio: number; text: string }
  | { t: "d_status"; text: string }
  | { t: "req"; entry: ReqEntry };

const listeners = new Set<(e: VxEvent) => void>();
(window as unknown as { __vxEmit?: (e: VxEvent) => void }).__vxEmit = (e: VxEvent) => {
  listeners.forEach((fn) => fn(e));
};

export function onVxEvent(fn: (e: VxEvent) => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

// --- Demo fallback for standalone browser visual QA (when pywebview is absent) ---
const DEMO_CATS: QuickCat[] = [
  { id: "duplicates", name: "File trùng trong Downloads & Desktop (giữ bản ngăn nắp)", group: "File trùng", description: "Xác thực 3 lớp SHA-256", def: true, size: 412 * 1024 ** 2, count: 6, items: 6, shield: 0, done: true, error: "" },
  { id: "app_old_versions", name: "Phiên bản phần mềm cũ (Chrome, Edge, CapCut, Discord, Zalo...)", group: "Bản cập nhật & Bộ cài cũ", description: "Tự kiểm tra tiến trình đang mở", def: true, size: 518 * 1024 ** 2, count: 4, items: 4, shield: 1, done: true, error: "" },
  { id: "app_updaters", name: "Bộ cài cập nhật bỏ quên (GoogleUpdater crx_cache, EdgeUpdate, .nupkg)", group: "Bản cập nhật & Bộ cài cũ", description: "Khóa cứng AI updaters", def: true, size: 624 * 1024 ** 2, count: 9, items: 9, shield: 4, done: true, error: "" },
  { id: "capcut_junk", name: "Bộ đệm & tài nguyên tải thừa CapCut (giữ 100% Projects)", group: "Bản cập nhật & Bộ cài cũ", description: "", def: true, size: 310 * 1024 ** 2, count: 142, items: 142, shield: 2, done: true, error: "" },
  { id: "browser_cache", name: "Cache trình duyệt & CRX/Dawn (giữ 100% Cookie, mật khẩu, lịch sử)", group: "Trình duyệt", description: "", def: true, size: 486 * 1024 ** 2, count: 1840, items: 1840, shield: 10, done: true, error: "" },
  { id: "zalo_cache", name: "Cache Zalo PC & gói cập nhật đã cài (an toàn)", group: "Zalo PC", description: "", def: false, size: 640 * 1024 ** 2, count: 512, items: 512, shield: 0, done: true, error: "" },
  { id: "user_temp", name: "Tệp tạm người dùng (%TEMP%, lọc AI/DB/*.md & > 6 giờ)", group: "Hệ thống Windows", description: "", def: true, size: 128 * 1024 ** 2, count: 693, items: 693, shield: 289, done: true, error: "" },
  { id: "crash_dumps", name: "Báo cáo lỗi CrashDumps, LiveKernelReports & WER", group: "Hệ thống Windows", description: "", def: true, size: 36 * 1024 ** 2, count: 6, items: 6, shield: 0, done: true, error: "" },
  { id: "rdp_shader", name: "Remote Desktop Bitmap Cache & DirectX Shader Cache cũ", group: "Hệ thống Windows", description: "", def: true, size: 201 * 1024 ** 2, count: 29, items: 29, shield: 0, done: true, error: "" },
  { id: "dev_pkg_cache", name: "Cache tải gói lập trình (NPM, PIP, NuGet, Go, UV)", group: "Lập trình & AI", description: "", def: false, size: 1.48 * 1024 ** 3, count: 2180, items: 2180, shield: 267, done: true, error: "" },
  { id: "huggingface_cache", name: "Model AI đã tải về (HuggingFace Hub — hiện tên model)", group: "Lập trình & AI", description: "", def: false, size: 605 * 1024 ** 2, count: 7, items: 7, shield: 0, done: true, error: "" },
];

const DEMO_APPS: AppItem[] = [
  { id: "demo1", name: "Mullvad VPN", version: "2026.3.0", publisher: "Mullvad VPN AB", status_tag: "TÀN DƯ MỒ CÔI", install_dir: "C:\\Program Files\\Mullvad VPN", size: 148 * 1024 ** 2, last_used: Date.now() / 1000 - 94 * 86400, unused60: true, is_protected: false, is_orphaned: true, is_portable: false },
  { id: "demo2", name: "3uTools", version: "3.18.012", publisher: "3uTeam", status_tag: "TÀN DƯ MỒ CÔI", install_dir: "C:\\Program Files (x86)\\3uTools", size: 212 * 1024 ** 2, last_used: Date.now() / 1000 - 118 * 86400, unused60: true, is_protected: false, is_orphaned: true, is_portable: false },
  { id: "demo3", name: "CPU-Z Portable", version: "2.11.0", publisher: "CPUID", status_tag: "PORTABLE", install_dir: "D:\\Tools\\CPU-Z", size: 14 * 1024 ** 2, last_used: Date.now() / 1000 - 12 * 86400, unused60: false, is_protected: false, is_orphaned: false, is_portable: true },
  { id: "demo4", name: "OBS Studio", version: "30.2.3", publisher: "OBS Project", status_tag: "ĐÃ CÀI ĐẶT", install_dir: "C:\\Program Files\\obs-studio", size: 428 * 1024 ** 2, last_used: Date.now() / 1000 - 76 * 86400, unused60: true, is_protected: false, is_orphaned: false, is_portable: false },
  { id: "demo5", name: "7-Zip", version: "24.08", publisher: "Igor Pavlov", status_tag: "ĐÃ CÀI ĐẶT", install_dir: "C:\\Program Files\\7-Zip", size: 5.4 * 1024 ** 2, last_used: Date.now() / 1000 - 2 * 86400, unused60: false, is_protected: false, is_orphaned: false, is_portable: false },
  { id: "demo6", name: "Antigravity AI IDE", version: "2.0.0", publisher: "Google DeepMind", status_tag: "HỆ THỐNG", install_dir: "(Khóa cứng bảo vệ AI/IDE)", size: 0, last_used: Date.now() / 1000, unused60: false, is_protected: true, is_orphaned: false, is_portable: false },
];

const DEMO_REMS: RemnantRow[] = [
  { id: "R0", kind: "Dir", scope: "1. Thư mục gốc", confidence: "99% CHÍNH XÁC", size: 84 * 1024 ** 2, size_text: "84.2 MB", display_path: "C:\\Program Files\\Mullvad VPN", selected: true },
  { id: "R1", kind: "Dir", scope: "2. AppData\\Local", confidence: "95% TRÙNG KHỚP", size: 52 * 1024 ** 2, size_text: "52.1 MB", display_path: "C:\\Users\\0xDAT\\AppData\\Local\\Mullvad VPN", selected: true },
  { id: "R2", kind: "Shortcut", scope: "4. Lối tắt (.LNK)", confidence: "99% ĐÍCH TRỎ", size: 2048, size_text: "2.0 KB", display_path: "C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs\\Mullvad VPN.lnk  →  Mullvad VPN.exe", selected: true },
  { id: "R3", kind: "Service", scope: "7. Windows Service", confidence: "99% ĐƯỜNG DẪN", size: 0, size_text: "Registry/OS", display_path: "MullvadVPN  →  [C:\\Program Files\\Mullvad VPN\\resources\\mullvad-daemon.exe]", selected: true },
  { id: "R4", kind: "RegKey", scope: "9. Khóa Uninstall", confidence: "99% GỐC", size: 0, size_text: "Registry/OS", display_path: "HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Mullvad VPN", selected: true },
  { id: "R5", kind: "RegKey", scope: "9. Registry Software", confidence: "94% TRÙNG KHỚP", size: 0, size_text: "Registry/OS", display_path: "HKLM:\\SOFTWARE\\Mullvad VPN", selected: true },
];

const DEMO_LOGS: ReqEntry[] = [
  { time: "15:12:01", req: "REQ#001", badge: "KHIÊN", label: "Khiên bảo vệ cứng 8 lớp: ĐANG BẬT (5,770 tệp .md & AI khóa cứng)", metric: "AN TOÀN", tone: "shield" },
  { time: "15:12:01", req: "REQ#002", badge: "PHÁT HIỆN", label: "GoogleUpdater crx_cache & EdgeUpdate (khóa cứng AI updaters)", metric: "624.0 MB · 14ms", tone: "ok" },
  { time: "15:12:02", req: "REQ#003", badge: "KHIÊN", label: "User Temp: chặn 289 tệp AI/DB-WAL/*.md & giữ nguyên Chrome đang mở", metric: "289 chặn", tone: "shield" },
  { time: "15:12:02", req: "REQ#004", badge: "MFT XONG", label: "Quét bảng NTFS $MFT ổ C:\\ hoàn tất toàn bộ 151.68 GB", metric: "6.4s · 120 gợi ý", tone: "info" },
];

const demoApi = {
  app_info: async (): Promise<AppMeta> => ({ version: "5.0.0", repo: "0xdatprofile/vxnqr-smart-cleaner-pro", admin: true, md_count: 5770, docker_vhdx: false, pc: "WORKSTATION-PRO", user: "0xDAT" }),
  theme: async (v?: string): Promise<string> => v || (document.documentElement.dataset.theme || "dark"),
  logs_recent: async (): Promise<ReqEntry[]> => DEMO_LOGS,
  logs_clear: async (): Promise<boolean> => true,
  open_path: async (_path: string, _select?: boolean): Promise<void> => {},
  open_url: async (u: string): Promise<void> => { window.open(u, "_blank"); },
  elevate_self: async (): Promise<boolean> => true,
  quick_rules: async (): Promise<QuickCat[]> => DEMO_CATS,
  quick_scan: async (): Promise<boolean> => {
    for (const c of DEMO_CATS) (window as unknown as { __vxEmit?: (e: VxEvent) => void }).__vxEmit?.({ t: "q_cat", cat: c });
    return false;
  },
  quick_items: async (_ruleId: string): Promise<QuickDetailItem[]> => [{ path: "C:\\Program Files (x86)\\Google\\GoogleUpdater\\crx_cache", name: "Google Chrome Updater — crx_cache", size: 517 * 1024 ** 2, n: 1 }],
  quick_clean: async (_ids: string[]): Promise<CleanSummary> => ({ freed_bytes: 1850 * 1024 ** 2, deleted_files: 1940, skipped_files: 12 }),
  quick_cancel: async (): Promise<void> => {},
  disk_drives: async (): Promise<DriveVol[]> => [
    { root: "C:\\", total: 470.7 * 1024 ** 3, free: 329.5 * 1024 ** 3, used: 141.2 * 1024 ** 3, sys: true },
    { root: "D:\\", total: 931.5 * 1024 ** 3, free: 618.2 * 1024 ** 3, used: 313.3 * 1024 ** 3, sys: false },
  ],
  disk_scan: async (root: string): Promise<DiskScanDone | null> => ({ root, engine: "NTFS $MFT", scanned: 151.68 * 1024 ** 3, used: 141.18 * 1024 ** 3, secs: 6.4, stopped: false, sel: { "C:\\Workspace\\old-web\\node_modules": 1.82 * 1024 ** 3 } }),
  disk_cancel: async (): Promise<void> => {},
  disk_suggestions: async (): Promise<DiskGroup[]> => [
    { group: "Build code", total: 4.2 * 1024 ** 3, can: 4.2 * 1024 ** 3, rows: [{ path: "C:\\Workspace\\old-web\\node_modules", name: "~\\Workspace\\old-web\\node_modules", size: 1.82 * 1024 ** 3, note: "Thư viện npm · dự án 48 ngày chưa sửa code", deletable: true, default: true }, { path: "C:\\Workspace\\rust-cli\\target", name: "~\\Workspace\\rust-cli\\target", size: 2.38 * 1024 ** 3, note: "Build Rust · dự án 65 ngày chưa sửa code", deletable: true, default: true }] },
    { group: "AI & model", total: 2.68 * 1024 ** 3, can: 2.68 * 1024 ** 3, rows: [{ path: "C:\\Users\\0xDAT\\.cache\\huggingface", name: "~\\.cache\\huggingface", size: 604 * 1024 ** 2, note: "Model tải về · 34 ngày chưa dùng", deletable: true, default: false }] },
    { group: "Docker / máy ảo", total: 6.59 * 1024 ** 3, can: 0, rows: [{ path: "C:\\Users\\0xDAT\\AppData\\Local\\wsl\\ext4.vhdx", name: "~\\AppData\\Local\\wsl\\ext4.vhdx", size: 6.09 * 1024 ** 3, note: "Ổ ảo WSL2: nên thu nhỏ thay vì xóa", deletable: false, default: false }] },
  ],
  disk_dir: async (path: string): Promise<DiskDirNode | null> => ({
    path,
    name: path,
    total: 141.2 * 1024 ** 3,
    parent: "",
    rows: [
      { path: "C:\\Users", name: "Users", size: 96.4 * 1024 ** 3, kids: true, note: "", deletable: false },
      { path: "C:\\Windows", name: "Windows", size: 28.5 * 1024 ** 3, kids: true, note: "Hệ thống Windows (bảo vệ)", deletable: false },
      { path: "C:\\Program Files", name: "Program Files", size: 16.3 * 1024 ** 3, kids: true, note: "", deletable: false },
    ],
  }),
  disk_big_files: async (): Promise<DiskRow[]> => [
    { path: "C:\\Users\\0xDAT\\Downloads\\Archive-Backup.zip", name: "~\\Downloads\\Archive-Backup.zip", size: 8.48 * 1024 ** 3, file: true, deletable: true, note: "Bộ cài / tệp nén dung lượng lớn" },
    { path: "C:\\Users\\0xDAT\\AppData\\Local\\wsl\\ext4.vhdx", name: "~\\AppData\\Local\\wsl\\ext4.vhdx", size: 6.09 * 1024 ** 3, file: true, deletable: false, note: "Ổ ảo Docker/WSL2" },
  ],
  disk_risk: async (_sizeMap: Record<string, number>, _useTrash: boolean): Promise<Record<string, string>> => ({}),
  disk_delete: async (paths: string[], _manual: boolean, _useTrash: boolean): Promise<{ done: string[]; failed: string[]; stopped: boolean }> => ({ done: paths, failed: [], stopped: false }),
  apps_catalog: async (_hideNoise?: boolean): Promise<AppItem[]> => DEMO_APPS,
  apps_icons: async (_ids: string[]): Promise<Record<string, string>> => ({}),
  apps_pick_file_trace: async (): Promise<{ app: AppItem; icon: string; remnants: RemnantRow[] } | null> => ({ app: DEMO_APPS[2], icon: "", remnants: DEMO_REMS.slice(0, 3) }),
  apps_pick_folder_trace: async (): Promise<{ app: AppItem; icon: string; remnants: RemnantRow[] } | null> => ({ app: DEMO_APPS[2], icon: "", remnants: DEMO_REMS.slice(0, 3) }),
  apps_scan_remnants: async (_appId: string): Promise<RemnantRow[]> => DEMO_REMS,
  apps_uninstall_full: async (_appId: string): Promise<{ ok: boolean; msg: string; remnants: RemnantRow[] }> => ({ ok: true, msg: "Hoàn tất gỡ gốc & tìm thấy 6 tàn dư còn sót.", remnants: DEMO_REMS }),
  apps_wipe_remnants: async (_appId: string, _remnantIds: string[]): Promise<{ ok: boolean; freed: number; deleted: number; backup: string }> => ({ ok: true, freed: 136 * 1024 ** 2, deleted: 6, backup: "uninstall-Mullvad.reg" }),
  ram_live: async (): Promise<RamSnapshot> => ({ total: 63.84 * 1024 ** 3, used: 22.1 * 1024 ** 3, free: 41.74 * 1024 ** 3, pct: 34.6 }),
  lag_ram_trim: async (): Promise<{ ok: boolean; trimmed_procs: number; freed: number; ram: RamSnapshot }> => ({ ok: true, trimmed_procs: 42, freed: 512 * 1024 ** 2, ram: { total: 63.84 * 1024 ** 3, used: 21.6 * 1024 ** 3, free: 42.24 * 1024 ** 3, pct: 33.8 } }),
  lag_net_boost: async (): Promise<{ ok: boolean; ping_ms: number | null; msg: string }> => ({ ok: true, ping_ms: 4, msg: "Ping 1.1.1.1: 4ms" }),
  lag_boost_all: async (): Promise<{ ok: boolean; freed_ram: number; ping_ms: number | null; ram: RamSnapshot; msg: string }> => ({ ok: true, freed_ram: 512 * 1024 ** 2, ping_ms: 4, ram: { total: 63.84 * 1024 ** 3, used: 21.6 * 1024 ** 3, free: 42.24 * 1024 ** 3, pct: 33.8 }, msg: "Đã thu hồi +512 MB RAM, làm sạch DNS/TCP & tối ưu độ trễ." }),
  lag_power_plan: async (m: string): Promise<{ ok: boolean; mode: string; msg: string }> => ({ ok: true, mode: m, msg: `Đã kích hoạt gói nguồn ${m.toUpperCase()}.` }),
  lag_undo: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã khôi phục 100% cài đặt Registry & Nguồn điện gốc." }),
  startup_list: async (): Promise<StartupRow[]> => [
    { id: "s1", name: "Discord", command: "C:\\Users\\0xDAT\\AppData\\Local\\Discord\\Update.exe --processStart Discord.exe", scope: "HKCU", kind: "Reg", enabled: true, is_protected: false, impact: "CAO" },
    { id: "s2", name: "Spotify Web Helper", command: "C:\\Users\\0xDAT\\AppData\\Roaming\\Spotify\\Spotify.exe --minimized", scope: "HKCU", kind: "VaultReg", enabled: false, is_protected: false, impact: "TRUNG BÌNH" },
    { id: "s3", name: "UniKeyNT", command: "C:\\Tools\\UniKeyNT.exe", scope: "HKCU", kind: "Reg", enabled: true, is_protected: true, impact: "THẤP" },
    { id: "s4", name: "SecurityHealth", command: "%windir%\\system32\\SecurityHealthSystray.exe", scope: "HKLM", kind: "Reg", enabled: true, is_protected: true, impact: "THẤP" },
  ],
  startup_toggle: async (_itemId: string, _enable: boolean): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã cập nhật trạng thái Startup Vault." }),
  startup_restore_all: async (): Promise<{ ok: boolean; restored: number; msg: string }> => ({ ok: true, restored: 1, msg: "Đã khôi phục toàn bộ mục từ JSON Vault." }),
  doctor_network: async (): Promise<{ ok: boolean; online: boolean; details: string[]; msg: string }> => ({ ok: true, online: true, details: ["Không có Proxy nội bộ chết", "Đã flush DNS", "HTTPS 1.1.1.1 thông suốt"], msg: "Mạng & Proxy ổn định 100%." }),
  doctor_icon: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã tái tạo Icon Cache & làm mới File Explorer." }),
  doctor_wu: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã làm mới chuỗi dịch vụ Windows Update." }),
  doctor_sfc: async (_fullRepair?: boolean): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "DISM CheckHealth: Không phát hiện lỗi hỏng ảnh hệ thống." }),
  doctor_restore_point: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã tạo System Restore Point sạch mới." }),
  docker_compact: async (): Promise<{ ok: boolean; saved: number; msg: string }> => ({ ok: true, saved: 0, msg: "Không tìm thấy docker_data.vhdx." }),
  hardware_snapshot: async (): Promise<HardwareSnapshot> => ({
    disks: [
      { name: "SSTC-PHI-E13512", media: "SSD", bus: "NVMe", size: 476.9 * 1024 ** 3, health: "Healthy", pct: 100, temp: 36, temp_max: 70, hours: 1840, errors: 0, smart: true, level: "ok", issues: [] },
      { name: "SSK SSD Portable SSD", media: "SSD", bus: "USB", size: 953.8 * 1024 ** 3, health: "Healthy", pct: 100, temp: 34, temp_max: 48, hours: 12580, errors: 0, smart: true, level: "ok", issues: [] },
    ],
    vols: [
      { root: "C:\\", total: 470.72 * 1024 ** 3, free: 329.54 * 1024 ** 3, used: 141.18 * 1024 ** 3, sys: true },
      { root: "D:\\", total: 931.51 * 1024 ** 3, free: 618.2 * 1024 ** 3, used: 313.31 * 1024 ** 3, sys: false },
      { root: "E:\\", total: 465.76 * 1024 ** 3, free: 312.4 * 1024 ** 3, used: 153.36 * 1024 ** 3, sys: false },
    ],
    ram: { total: 63.84 * 1024 ** 3, used: 22.1 * 1024 ** 3, free: 41.74 * 1024 ** 3, pct: 34.6 },
    trim: true,
    admin: true,
    pc: "WORKSTATION-PRO",
    user: "0xDAT",
  }),
  ota_check: async (): Promise<OtaInfo> => ({ ok: true, current: "5.0.0", latest: "5.0.0", tag: "v5.0.0", update_available: false, release_url: "https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest" }),
};

type ApiShape = typeof demoApi;

function getPyApi(): ApiShape | null {
  const w = window as unknown as { pywebview?: { api?: ApiShape } };
  return w.pywebview?.api ?? null;
}

export const api: ApiShape = new Proxy(demoApi, {
  get(target, prop: keyof ApiShape) {
    return (...args: unknown[]) => {
      const real = getPyApi();
      if (real && typeof real[prop] === "function") {
        return (real[prop] as (...a: unknown[]) => unknown)(...args);
      }
      return (target[prop] as (...a: unknown[]) => unknown)(...args);
    };
  },
});
