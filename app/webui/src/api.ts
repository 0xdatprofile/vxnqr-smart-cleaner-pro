export interface QuickCat {
  id: string;
  name: string;
  group: string;
  description: string;
  def: boolean;
  size: number;
  logical_size: number;
  phantom_bytes: number;
  count: number;
  items: number;
  shield: number;
  done: boolean;
  error: string;
}

export interface QuickDetailItem {
  key?: string;
  path: string;
  name: string;
  source?: string;
  size: number;
  logical_size?: number;
  is_dir?: boolean;
  n: number;
  mtime?: number;
  openable?: boolean;
}

export interface QuickFolderBreakdown {
  label: string;
  path: string;
  size: number;
  logical_size: number;
  files: number;
}

export interface QuickCategoryDetail {
  id: string;
  total_size: number;
  logical_size: number;
  phantom_bytes: number;
  total_items: number;
  total_files: number;
  shown_size: number;
  files: QuickDetailItem[];
  folders: QuickFolderBreakdown[];
}

export interface CleanSummary {
  freed_bytes: number;
  deleted_files: number;
  skipped_files: number;
  kept_by_user?: number;
  disk_free_before?: number;
  disk_free_after?: number;
  disk_free_delta?: number;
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
  logical_size?: number;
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
  file_bytes?: number;
  logical_scanned?: number;
  ntfs_meta?: number;
  used: number;
  secs: number;
  stopped: boolean;
  sel: Record<string, number>;
}

export interface DiskDeleteResult {
  done: string[];
  failed: string[];
  stopped: boolean;
  freed_bytes?: number;
  disk_free_after?: number;
  disk_free_delta?: number;
  used_trash?: boolean;
}

export interface FolderInspectFile {
  path: string;
  name: string;
  rel: string;
  size: number;
  logical_size: number;
  mtime: number;
}

export interface FolderInspectResult {
  path: string;
  phys_total: number;
  logical_total: number;
  file_count: number;
  shown_bytes?: number;
  items: FolderInspectFile[];
}

export interface AppItem {
  id: string;
  name: string;
  version: string;
  publisher: string;
  status_tag: string;
  install_dir: string;
  size: number;
  size_estimated?: boolean;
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

export interface PowerPlanInfo {
  mode: "balanced" | "high" | "ultimate" | "other";
  name: string;
  guid: string;
  has_backup: boolean;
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

export interface ScreenFitInfo {
  mon_w: number;
  mon_h: number;
  dpi_pct: number;
  profile: "compact" | "standard" | "wide";
  win_w: number;
  win_h: number;
}

export interface AppMeta {
  version: string;
  repo: string;
  admin: boolean;
  md_count: number;
  docker_vhdx: boolean;
  pc: string;
  user: string;
  screen?: ScreenFitInfo;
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
  if (n < 1024 ** 4) return `${(n / 1024 ** 3).toFixed(2)} GB`;
  return `${(n / 1024 ** 4).toFixed(2)} TB`;
}

export function fmtExactBytes(b: number): string {
  const n = Math.max(0, Math.round(Number(b) || 0));
  return `${n.toLocaleString("en-US")} bytes`;
}

export function fmtNum(n: number): string {
  return Math.round(n).toLocaleString("en-US");
}

export function topLevel(paths: string[]): string[] {
  const sorted = [...new Set(paths)].sort((a, b) => a.length - b.length);
  const out: string[] = [];
  for (const p of sorted) {
    const low = p.toLowerCase();
    if (!out.some((q) => low === q.toLowerCase() || low.startsWith(q.toLowerCase() + "\\"))) out.push(p);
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

// --- Demo fallback (only used in standalone ?demo=1 browser preview when PyWebView is absent) ---
const DEMO_CATS: QuickCat[] = [
  { id: "delivery_opt", name: "Bộ đệm Windows Update & Delivery Optimization (đo thực chiếm Sparse)", group: "Hệ thống Windows", description: "Khử sạch dung lượng ảo của tệp tải dở Sparse content.bin", def: true, size: 2.2 * 1024 ** 3, logical_size: 2.52 * 1024 ** 3, phantom_bytes: 328 * 1024 ** 2, count: 19, items: 19, shield: 0, done: true, error: "" },
  { id: "browser_cache", name: "Cache trình duyệt & CRX/Dawn (giữ 100% Cookie, mật khẩu, lịch sử)", group: "Trình duyệt", description: "", def: true, size: 486 * 1024 ** 2, logical_size: 486 * 1024 ** 2, phantom_bytes: 0, count: 1840, items: 1840, shield: 10, done: true, error: "" },
  { id: "user_temp", name: "Tệp tạm người dùng (%TEMP%, lọc AI/DB/*.md & > 6 giờ)", group: "Hệ thống Windows", description: "", def: true, size: 128 * 1024 ** 2, logical_size: 128 * 1024 ** 2, phantom_bytes: 0, count: 693, items: 693, shield: 289, done: true, error: "" },
];

const DEMO_APPS: AppItem[] = [
  { id: "demo1", name: "Mullvad VPN", version: "2026.3.0", publisher: "Mullvad VPN AB", status_tag: "TÀN DƯ MỒ CÔI", install_dir: "(Đã mất) C:\\Program Files\\Mullvad VPN", size: 0, size_estimated: false, last_used: Date.now() / 1000 - 94 * 86400, unused60: true, is_protected: false, is_orphaned: true, is_portable: false },
  { id: "demo2", name: "CPU-Z Portable", version: "2.11.0", publisher: "CPUID", status_tag: "PORTABLE", install_dir: "D:\\Tools\\CPU-Z", size: 14 * 1024 ** 2, size_estimated: false, last_used: Date.now() / 1000 - 12 * 86400, unused60: false, is_protected: false, is_orphaned: false, is_portable: true },
];

const DEMO_REMS: RemnantRow[] = [
  { id: "R0", kind: "Shortcut", scope: "4. Lối tắt (.LNK)", confidence: "99% ĐÍCH TRỎ", size: 2048, size_text: "2.0 KB", display_path: "C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs\\Mullvad VPN.lnk", selected: true },
  { id: "R1", kind: "RegKey", scope: "9. Khóa Uninstall", confidence: "99% GỐC", size: 0, size_text: "Registry/OS", display_path: "HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Mullvad VPN", selected: true },
];

const demoApi = {
  app_info: async (): Promise<AppMeta> => ({
    version: "5.2.0",
    repo: "0xdatprofile/vxnqr-smart-cleaner-pro",
    admin: true,
    md_count: 5112,
    docker_vhdx: false,
    pc: "WORKSTATION",
    user: "0xDAT",
    screen: { mon_w: window.screen.width, mon_h: window.screen.height, dpi_pct: Math.round(window.devicePixelRatio * 100), profile: "standard", win_w: window.innerWidth, win_h: window.innerHeight },
  }),
  window_auto_fit: async (): Promise<ScreenFitInfo & { ok: boolean }> => ({
    ok: true,
    mon_w: window.screen.width,
    mon_h: window.screen.height,
    dpi_pct: Math.round(window.devicePixelRatio * 100),
    profile: window.innerWidth >= 1360 ? "wide" : window.innerWidth < 1040 ? "compact" : "standard",
    win_w: window.innerWidth,
    win_h: window.innerHeight,
  }),
  theme: async (v?: string): Promise<string> => v || (document.documentElement.dataset.theme || "dark"),
  logs_recent: async (): Promise<ReqEntry[]> => [],
  logs_clear: async (): Promise<boolean> => true,
  open_path: async (_path: string, _select?: boolean): Promise<void> => {},
  open_url: async (u: string): Promise<void> => { window.open(u, "_blank"); },
  elevate_self: async (): Promise<boolean> => true,
  quick_rules: async (): Promise<QuickCat[]> => DEMO_CATS,
  quick_scan: async (): Promise<boolean> => {
    for (const c of DEMO_CATS) (window as unknown as { __vxEmit?: (e: VxEvent) => void }).__vxEmit?.({ t: "q_cat", cat: c });
    return false;
  },
  quick_items: async (_ruleId: string): Promise<QuickDetailItem[]> => [],
  quick_detail: async (ruleId: string): Promise<QuickCategoryDetail> => ({
    id: ruleId,
    total_size: 0,
    logical_size: 0,
    phantom_bytes: 0,
    total_items: 0,
    total_files: 0,
    shown_size: 0,
    files: [],
    folders: [],
  }),
  quick_clean: async (_ids: string[], _excludedPaths?: string[]): Promise<CleanSummary> => ({ freed_bytes: 0, deleted_files: 0, skipped_files: 0 }),
  quick_cancel: async (): Promise<void> => {},
  disk_drives: async (): Promise<DriveVol[]> => [{ root: "C:\\", total: 470.7 * 1024 ** 3, free: 331.3 * 1024 ** 3, used: 139.4 * 1024 ** 3, sys: true }],
  disk_scan: async (root: string): Promise<DiskScanDone | null> => ({ root, engine: "NTFS $MFT (Physical Clusters)", scanned: 138.4 * 1024 ** 3, file_bytes: 136.9 * 1024 ** 3, logical_scanned: 150.8 * 1024 ** 3, ntfs_meta: 1.5 * 1024 ** 3, used: 139.4 * 1024 ** 3, secs: 8.9, stopped: false, sel: {} }),
  disk_cancel: async (): Promise<void> => {},
  disk_suggestions: async (): Promise<DiskGroup[]> => [],
  disk_dir: async (path: string): Promise<DiskDirNode | null> => ({ path, name: path, total: 0, parent: "", rows: [] }),
  disk_big_files: async (): Promise<DiskRow[]> => [],
  disk_inspect_folder: async (folderPath: string): Promise<FolderInspectResult> => ({ path: folderPath, phys_total: 0, logical_total: 0, file_count: 0, shown_bytes: 0, items: [] }),
  disk_empty_recycle_bin: async (): Promise<{ ok: boolean; freed: number }> => ({ ok: true, freed: 0 }),
  disk_risk: async (_sizeMap: Record<string, number>, _useTrash: boolean): Promise<Record<string, string>> => ({}),
  disk_delete: async (paths: string[], _manual: boolean, useTrash: boolean): Promise<DiskDeleteResult> => ({ done: paths, failed: [], stopped: false, used_trash: useTrash }),
  apps_catalog: async (_hideNoise?: boolean): Promise<AppItem[]> => DEMO_APPS,
  apps_icons: async (_ids: string[]): Promise<Record<string, string>> => ({}),
  apps_pick_file_trace: async (): Promise<{ app: AppItem; icon: string; remnants: RemnantRow[] } | null> => null,
  apps_pick_folder_trace: async (): Promise<{ app: AppItem; icon: string; remnants: RemnantRow[] } | null> => null,
  apps_scan_remnants: async (_appId: string): Promise<RemnantRow[]> => DEMO_REMS,
  apps_uninstall_full: async (_appId: string): Promise<{ ok: boolean; msg: string; remnants: RemnantRow[] }> => ({ ok: true, msg: "", remnants: [] }),
  apps_wipe_remnants: async (_appId: string, _remnantIds: string[]): Promise<{ ok: boolean; freed: number; deleted: number; backup: string }> => ({ ok: true, freed: 0, deleted: 0, backup: "" }),
  ram_live: async (): Promise<RamSnapshot> => ({ total: 63.84 * 1024 ** 3, used: 19.2 * 1024 ** 3, free: 44.64 * 1024 ** 3, pct: 30.1 }),
  lag_power_active: async (): Promise<PowerPlanInfo> => ({ mode: "balanced", name: "Balanced (Cân đối)", guid: "", has_backup: false }),
  lag_ram_trim: async (): Promise<{ ok: boolean; trimmed_procs: number; freed: number; ram: RamSnapshot }> => ({ ok: true, trimmed_procs: 0, freed: 0, ram: { total: 63.84 * 1024 ** 3, used: 19.2 * 1024 ** 3, free: 44.64 * 1024 ** 3, pct: 30.1 } }),
  lag_net_boost: async (): Promise<{ ok: boolean; ping_ms: number | null; msg: string }> => ({ ok: true, ping_ms: 4, msg: "Ping 1.1.1.1: 4ms" }),
  lag_boost_all: async (): Promise<{ ok: boolean; freed_ram: number; ping_ms: number | null; ram: RamSnapshot; msg: string }> => ({ ok: true, freed_ram: 0, ping_ms: 4, ram: { total: 63.84 * 1024 ** 3, used: 19.2 * 1024 ** 3, free: 44.64 * 1024 ** 3, pct: 30.1 }, msg: "Đã tối ưu." }),
  lag_power_plan: async (m: string): Promise<{ ok: boolean; mode: string; msg: string }> => ({ ok: true, mode: m, msg: `Đã kích hoạt ${m}.` }),
  lag_undo: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã khôi phục." }),
  startup_list: async (): Promise<StartupRow[]> => [],
  startup_toggle: async (_itemId: string, _enable: boolean): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "" }),
  startup_restore_all: async (): Promise<{ ok: boolean; restored: number; msg: string }> => ({ ok: true, restored: 0, msg: "" }),
  doctor_network: async (): Promise<{ ok: boolean; online: boolean; details: string[]; msg: string }> => ({ ok: true, online: true, details: [], msg: "Mạng ổn định." }),
  doctor_icon: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã tái tạo Icon Cache." }),
  doctor_wu: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã làm mới Windows Update." }),
  doctor_sfc: async (_fullRepair?: boolean): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "DISM CheckHealth OK." }),
  doctor_restore_point: async (): Promise<{ ok: boolean; msg: string }> => ({ ok: true, msg: "Đã tạo Restore Point." }),
  docker_compact: async (): Promise<{ ok: boolean; saved: number; msg: string }> => ({ ok: true, saved: 0, msg: "Không tìm thấy docker_data.vhdx." }),
  hardware_snapshot: async (): Promise<HardwareSnapshot> => ({ disks: [], vols: [], ram: { total: 0, used: 0, free: 0, pct: 0 }, trim: true, admin: true, pc: "WORKSTATION", user: "User" }),
  ota_check: async (): Promise<OtaInfo> => ({ ok: true, current: "5.2.0", latest: "5.2.0", tag: "v5.2.0", update_available: false, release_url: "https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/releases/latest" }),
};

type ApiShape = typeof demoApi;

function getPyApi(): ApiShape | null {
  const w = window as unknown as { pywebview?: { api?: ApiShape } };
  return w.pywebview?.api ?? null;
}

let apiReadyPromise: Promise<boolean> | null = null;

export function waitForApiReady(): Promise<boolean> {
  if (apiReadyPromise) return apiReadyPromise;
  const forceDemo = new URLSearchParams(window.location.search).get("demo") === "1";
  if (forceDemo) {
    apiReadyPromise = Promise.resolve(false);
    return apiReadyPromise;
  }
  if (getPyApi()) {
    apiReadyPromise = Promise.resolve(true);
    return apiReadyPromise;
  }
  apiReadyPromise = new Promise<boolean>((resolve) => {
    let settled = false;
    const finish = (hasReal: boolean) => {
      if (settled) return;
      settled = true;
      window.removeEventListener("pywebviewready", onReady);
      clearInterval(poller);
      clearTimeout(timer);
      resolve(hasReal);
    };
    const onReady = () => {
      if (getPyApi()) finish(true);
    };
    window.addEventListener("pywebviewready", onReady);
    const poller = window.setInterval(() => {
      if (getPyApi()) finish(true);
    }, 25);
    const timer = window.setTimeout(() => {
      finish(Boolean(getPyApi()));
    }, 3000);
  });
  return apiReadyPromise;
}

export const api: ApiShape = new Proxy(demoApi, {
  get(target, prop: keyof ApiShape) {
    if (prop === ("then" as unknown as keyof ApiShape)) return undefined;
    return async (...args: unknown[]) => {
      if (!getPyApi()) await waitForApiReady();
      const real = getPyApi();
      if (real && typeof real[prop] === "function") {
        return await (real[prop] as (...a: unknown[]) => unknown)(...args);
      }
      return await (target[prop] as (...a: unknown[]) => unknown)(...args);
    };
  },
});
