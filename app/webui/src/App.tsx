import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowsOutSimple,
  Broom,
  ChartPieSlice,
  FirstAidKit,
  HardDrives,
  Lightning,
  Moon,
  Rocket,
  ShieldCheck,
  SidebarSimple,
  Sun,
  Trash,
  TreeStructure,
  type Icon,
} from "@phosphor-icons/react";
import { api, fmtNum, waitForApiReady, type AppMeta } from "./api";
import { ConfirmHost } from "./components/ConfirmModal";
import ConsoleDrawer from "./components/ConsoleDrawer";
import DeepDiskPage from "./pages/DeepDiskPage";
import DoctorPage from "./pages/DoctorPage";
import FixLagPage from "./pages/FixLagPage";
import HealthPage from "./pages/HealthPage";
import QuickCleanPage from "./pages/QuickCleanPage";
import StartupPage from "./pages/StartupPage";
import UninstallerPage from "./pages/UninstallerPage";

type PageKey = "quick" | "deep" | "tree" | "uninst" | "lag" | "startup" | "doctor" | "health";

const NAV_ITEMS: { key: PageKey; label: string; icon: Icon; badge?: string }[] = [
  { key: "quick", label: "Dọn nhanh", icon: Broom },
  { key: "deep", label: "Dọn chuyên sâu", icon: ChartPieSlice },
  { key: "tree", label: "Cây thư mục", icon: TreeStructure },
  { key: "uninst", label: "Gỡ tận gốc 9 tầng", icon: Trash, badge: "PRO" },
  { key: "lag", label: "Fix Lag & RAM", icon: Lightning },
  { key: "startup", label: "Khởi động", icon: Rocket },
  { key: "doctor", label: "Bác sĩ Windows", icon: FirstAidKit },
  { key: "health", label: "Tình trạng", icon: HardDrives },
];

function computeDensity(w: number, h: number): "compact" | "standard" | "wide" {
  if (w < 1040 || h < 670) return "compact";
  if (w >= 1380 && h >= 820) return "wide";
  return "standard";
}

export default function App() {
  const [ready, setReady] = useState(false);
  const [page, setPage] = useState<PageKey>("quick");
  const [mounted, setMounted] = useState<Set<PageKey>>(new Set(["quick"]));
  const [theme, setTheme] = useState<"dark" | "light">(
    (document.documentElement.dataset.theme as "dark" | "light") || "dark"
  );
  const [railMode, setRailMode] = useState<boolean>(window.innerWidth < 900);
  const [userPinnedRail, setUserPinnedRail] = useState<boolean | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [fitFlash, setFitFlash] = useState("");
  const [meta, setMeta] = useState<AppMeta>({
    version: "5.2.0",
    repo: "0xdatprofile/vxnqr-smart-cleaner-pro",
    admin: true,
    md_count: 0,
    docker_vhdx: false,
    pc: "",
    user: "",
  });

  // Tự động nhận diện mật độ giao diện theo số đo khung cửa sổ hiện tại (Compact / Standard / Wide)
  useEffect(() => {
    const syncViewport = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      document.documentElement.dataset.density = computeDensity(w, h);
      if (userPinnedRail === null) {
        setRailMode(w < 900);
      }
    };
    syncViewport();
    window.addEventListener("resize", syncViewport);
    return () => window.removeEventListener("resize", syncViewport);
  }, [userPinnedRail]);

  // Chờ PyWebView API sẵn sàng hoàn toàn trước khi gọi backend thật (fix 100% lỗi race condition lúc khởi động)
  useEffect(() => {
    let alive = true;
    const q = new URLSearchParams(window.location.search);
    const tab = q.get("tab") as PageKey | null;
    if (tab && NAV_ITEMS.some((n) => n.key === tab)) {
      setPage(tab);
      setMounted((s) => new Set(s).add(tab));
    }
    const th = q.get("theme");
    if (th === "light" || th === "dark") {
      document.documentElement.dataset.theme = th;
      setTheme(th);
    }

    waitForApiReady().then(async () => {
      if (!alive) return;
      try {
        if (th !== "light" && th !== "dark") {
          const t = await api.theme();
          if (!alive) return;
          const next = t === "light" ? "light" : "dark";
          document.documentElement.dataset.theme = next;
          setTheme(next);
        }
        const info = await api.app_info();
        if (!alive) return;
        setMeta(info);
      } finally {
        if (alive) setReady(true);
      }
    });

    return () => {
      alive = false;
    };
  }, []);

  // Phím tắt chuyên nghiệp: Ctrl+1..8 chuyển tab, Ctrl+0 căn khớp màn hình, Ctrl+` mở Live Request Stream
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!e.ctrlKey || e.altKey) return;
      if (e.key >= "1" && e.key <= "8") {
        e.preventDefault();
        const item = NAV_ITEMS[Number(e.key) - 1];
        if (item) navigate(item.key);
      } else if (e.key === "0") {
        e.preventDefault();
        triggerAutoFit();
      } else if (e.key === "`") {
        e.preventDefault();
        setDrawerOpen((o) => !o);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const switchTheme = (next: "dark" | "light") => {
    document.documentElement.dataset.theme = next;
    setTheme(next);
    api.theme(next);
  };

  const triggerAutoFit = async () => {
    const res = await api.window_auto_fit();
    setMeta((prev) => ({
      ...prev,
      screen: {
        mon_w: res.mon_w,
        mon_h: res.mon_h,
        dpi_pct: res.dpi_pct,
        profile: res.profile,
        win_w: res.win_w,
        win_h: res.win_h,
      },
    }));
    setFitFlash(`Đã khớp ${res.win_w}×${res.win_h}`);
    window.setTimeout(() => setFitFlash(""), 1800);
  };

  const toggleSidebar = () => {
    setRailMode((cur) => {
      const next = !cur;
      setUserPinnedRail(next);
      return next;
    });
  };

  const navigate = (k: PageKey) => {
    setPage(k);
    setMounted((prev) => new Set(prev).add(k));
  };

  const pane = (visible: boolean, content: ReactNode, lockedHeight = false) => (
    <div className={`h-full ${lockedHeight ? "overflow-hidden" : "overflow-y-auto"}`} hidden={!visible}>
      {content}
    </div>
  );

  const isDisk = page === "deep" || page === "tree";
  const screenLabel = meta.screen
    ? `${meta.screen.mon_w}×${meta.screen.mon_h}${meta.screen.dpi_pct !== 100 ? ` · ${meta.screen.dpi_pct}%` : ""}`
    : "Tự nhận diện";

  return (
    <div className="flex h-full flex-col overflow-hidden">
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {/* ADAPTIVE OBSIDIAN/PORCELAIN SIDEBAR */}
        <aside
          className={`flex shrink-0 flex-col border-r border-ink/[0.07] bg-surface/65 backdrop-blur-md transition-[width] duration-200 ease-[var(--ease-out)] ${
            railMode ? "w-[70px] p-2" : "w-[254px] p-3"
          }`}
        >
          {/* BRAND HEADER + COLLAPSE TOGGLE */}
          <div className={`flex items-center gap-2 pb-3 ${railMode ? "flex-col pt-1" : "px-1.5 pt-1"}`}>
            <img
              src="./logo.png"
              alt="VXNQR Logo"
              className="size-8 shrink-0 rounded-lg shadow-[0_6px_16px_-6px_rgba(16,185,129,0.65)]"
            />
            {!railMode && (
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5">
                  <span className="truncate text-[14.5px] font-bold tracking-tight text-foreground">VXNQR Pro</span>
                  <span className="vx-pill-ok shrink-0 rounded px-1.5 py-px font-mono text-[10px] font-bold">v5.2</span>
                </div>
                <div className="truncate text-[11px] text-foreground/45">Smart Cleaner Studio</div>
              </div>
            )}
            <button
              type="button"
              onClick={toggleSidebar}
              title={railMode ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"}
              className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/45 transition-colors hover:bg-ink/[0.06] hover:text-foreground"
            >
              <SidebarSimple size={16} weight="bold" />
            </button>
          </div>

          {/* NAVIGATION */}
          <nav className="flex flex-1 flex-col overflow-y-auto" style={{ gap: "var(--nav-gap)" }}>
            {NAV_ITEMS.map(({ key, label, icon: IconComp, badge }, idx) => {
              const active = page === key;
              return (
                <button
                  key={key}
                  type="button"
                  title={`${label} (Ctrl+${idx + 1})`}
                  onClick={() => navigate(key)}
                  style={{ paddingTop: "var(--nav-py)", paddingBottom: "var(--nav-py)" }}
                  className={`flex cursor-pointer items-center rounded-xl text-left text-[13.5px] font-medium transition-[background-color,color,border-color] duration-150 ${
                    railMode ? "justify-center px-0" : "gap-3 px-3"
                  } ${
                    active
                      ? "border border-[var(--nav-active-border)] bg-[var(--nav-active)] text-foreground shadow-[var(--nav-shadow)]"
                      : "border border-transparent text-foreground/70 hover:bg-ink/[0.04] hover:text-foreground"
                  }`}
                >
                  <IconComp size={20} weight="fill" className={`shrink-0 ${active ? "text-accent" : "text-foreground/55"}`} />
                  {!railMode && <span className="flex-1 truncate">{label}</span>}
                  {!railMode && badge && (
                    <span className="vx-pill-ok rounded px-1.5 py-px text-[10px] font-bold tracking-wide">{badge}</span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* FOOTER: 8-LAYER SHIELD + SMART AUTO-FIT + LIGHT/DARK */}
          <div className="mt-2 flex flex-col gap-2 pt-2">
            {!railMode ? (
              <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.07] px-3 py-2">
                <div className="flex items-center gap-1.5 text-[11.5px] font-semibold text-accent">
                  <ShieldCheck size={15} weight="fill" className="shrink-0" />
                  Khiên bảo vệ 8 lớp: BẬT
                </div>
                <div className="mt-0.5 text-[11px] leading-snug text-foreground/55 tabular-nums">
                  {meta.md_count > 0
                    ? `Khóa cứng ${fmtNum(meta.md_count)} tệp .md, AI/IDE & DB.`
                    : "Đang khóa cứng AI/IDE, *.md & DB."}
                </div>
              </div>
            ) : (
              <div
                title={`Khiên bảo vệ 8 lớp: BẬT (${fmtNum(meta.md_count)} tệp .md khóa cứng)`}
                className="flex items-center justify-center rounded-xl border border-emerald-500/25 bg-emerald-500/[0.09] py-2 text-accent"
              >
                <ShieldCheck size={18} weight="fill" />
              </div>
            )}

            {/* SMART WINDOW AUTO-FIT BUTTON */}
            <button
              type="button"
              onClick={triggerAutoFit}
              title={`Tự động căn giữa & khớp tỉ lệ màn hình (${screenLabel} · Ctrl+0)`}
              className={`flex cursor-pointer items-center rounded-xl border border-ink/10 bg-background/60 text-xs font-medium text-foreground/75 transition-colors hover:border-accent/45 hover:text-foreground ${
                railMode ? "h-8 justify-center px-0" : "h-8 justify-between gap-2 px-2.5"
              }`}
            >
              <span className="flex min-w-0 items-center gap-1.5">
                <ArrowsOutSimple size={14} weight="bold" className="shrink-0 text-accent-cyan" />
                {!railMode && <span className="truncate">{fitFlash || "Căn khớp"}</span>}
              </span>
              {!railMode && !fitFlash && (
                <span className="shrink-0 font-mono text-[10px] text-foreground/45 tabular-nums">{screenLabel}</span>
              )}
            </button>

            {/* LIGHT / DARK SWITCH */}
            {railMode ? (
              <button
                type="button"
                onClick={() => switchTheme(theme === "dark" ? "light" : "dark")}
                title={theme === "dark" ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối"}
                className="flex h-8 cursor-pointer items-center justify-center rounded-xl border border-ink/10 bg-background/60 text-foreground/75 hover:border-accent/45 hover:text-foreground"
              >
                {theme === "dark" ? <Sun size={15} weight="fill" /> : <Moon size={15} weight="fill" />}
              </button>
            ) : (
              <div className="flex rounded-xl border border-ink/10 bg-background/60 p-1">
                {(
                  [
                    ["light", "Sáng", Sun],
                    ["dark", "Tối", Moon],
                  ] as const
                ).map(([k, lbl, IconComp]) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => switchTheme(k)}
                    className={`flex h-7 flex-1 cursor-pointer items-center justify-center gap-1.5 rounded-lg text-xs font-medium transition-colors duration-150 ${
                      theme === k
                        ? "bg-surface text-foreground shadow-[var(--nav-shadow)]"
                        : "text-foreground/60 hover:text-foreground"
                    }`}
                  >
                    <IconComp size={14} weight="fill" />
                    {lbl}
                  </button>
                ))}
              </div>
            )}
          </div>
        </aside>

        {/* MAIN CONTENT WORKSPACE */}
        <main className="min-w-0 flex-1 overflow-hidden">
          {ready && pane(page === "quick", <QuickCleanPage dockerVhdx={meta.docker_vhdx} />)}
          {ready && (mounted.has("deep") || mounted.has("tree")) && pane(isDisk, <DeepDiskPage mode={page === "tree" ? "tree" : "deep"} />)}
          {ready && mounted.has("uninst") && pane(page === "uninst", <UninstallerPage />, true)}
          {ready && mounted.has("lag") && pane(page === "lag", <FixLagPage />)}
          {ready && mounted.has("startup") && pane(page === "startup", <StartupPage />)}
          {ready && mounted.has("doctor") && pane(page === "doctor", <DoctorPage />)}
          {ready && mounted.has("health") && pane(page === "health", <HealthPage />)}
        </main>
      </div>

      {/* SIGNATURE COLLAPSIBLE LIVE REQUEST STREAM BAR */}
      {ready && <ConsoleDrawer open={drawerOpen} onToggle={() => setDrawerOpen((o) => !o)} />}
      <ConfirmHost />
    </div>
  );
}
