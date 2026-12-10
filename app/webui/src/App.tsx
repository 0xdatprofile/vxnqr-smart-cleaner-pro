import { useEffect, useState, type ReactNode } from "react";
import {
  Broom,
  ChartPieSlice,
  FirstAidKit,
  HardDrives,
  Lightning,
  Moon,
  Rocket,
  ShieldCheck,
  Sun,
  Trash,
  TreeStructure,
  type Icon,
} from "@phosphor-icons/react";
import { api, fmtNum, type AppMeta } from "./api";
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

export default function App() {
  const [page, setPage] = useState<PageKey>("quick");
  const [mounted, setMounted] = useState<Set<PageKey>>(new Set(["quick"]));
  const [theme, setTheme] = useState<"dark" | "light">(
    (document.documentElement.dataset.theme as "dark" | "light") || "dark"
  );
  const [meta, setMeta] = useState<AppMeta>({
    version: "5.0.0",
    repo: "0xdatprofile/vxnqr-smart-cleaner-pro",
    admin: true,
    md_count: 5770,
    docker_vhdx: false,
    pc: "WORKSTATION",
    user: "User",
  });

  useEffect(() => {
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
    } else {
      api.theme().then((t) => {
        const next = t === "light" ? "light" : "dark";
        document.documentElement.dataset.theme = next;
        setTheme(next);
      });
    }
    api.app_info().then(setMeta);
  }, []);

  const switchTheme = (next: "dark" | "light") => {
    document.documentElement.dataset.theme = next;
    setTheme(next);
    api.theme(next);
  };

  const navigate = (k: PageKey) => {
    setPage(k);
    setMounted((prev) => new Set(prev).add(k));
  };

  const pane = (visible: boolean, content: ReactNode) => (
    <div className="h-full overflow-y-auto" hidden={!visible}>
      {content}
    </div>
  );

  const isDisk = page === "deep" || page === "tree";

  return (
    <div className="flex h-full flex-col overflow-hidden">
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {/* LEFT OBSIDIAN/PORCELAIN SIDEBAR */}
        <aside className="flex w-62 shrink-0 flex-col border-r border-ink/[0.07] bg-surface/55 p-3 backdrop-blur-md">
          {/* BRAND HEADER */}
          <div className="flex items-center gap-2.5 px-2.5 pt-2 pb-5">
            <img src="./logo.png" alt="VXNQR Logo" className="size-8 rounded-lg shadow-[0_6px_16px_-6px_rgba(16,185,129,0.65)]" />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5">
                <span className="truncate text-[15.5px] font-bold tracking-tight text-foreground">VXNQR Cleaner</span>
                <span className="rounded bg-accent/18 px-1.5 py-px font-mono text-[10px] font-bold text-accent">v5.0</span>
              </div>
              <div className="truncate text-[11px] text-foreground/45">Obsidian Aurora Studio</div>
            </div>
          </div>

          {/* NAVIGATION */}
          <nav className="flex flex-col gap-1">
            {NAV_ITEMS.map(({ key, label, icon: IconComp, badge }) => {
              const active = page === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => navigate(key)}
                  className={`flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[13.5px] font-medium transition-[background-color,color,border-color] duration-150 ${
                    active
                      ? "border border-[var(--nav-active-border)] bg-[var(--nav-active)] text-foreground shadow-[var(--nav-shadow)]"
                      : "border border-transparent text-foreground/70 hover:bg-ink/[0.04] hover:text-foreground"
                  }`}
                >
                  <IconComp size={20} weight="fill" className={active ? "text-accent" : "text-foreground/55"} />
                  <span className="flex-1 truncate">{label}</span>
                  {badge && (
                    <span className="rounded bg-emerald-500/15 px-1.5 py-px text-[10px] font-bold tracking-wide text-accent">
                      {badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* FOOTER: 8-LAYER SHIELD PILL + LIGHT/DARK SWITCH */}
          <div className="mt-auto flex flex-col gap-2.5 pt-3">
            <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.07] px-3 py-2.5">
              <div className="flex items-center gap-1.5 text-[11.5px] font-semibold text-accent">
                <ShieldCheck size={15} weight="fill" />
                Khiên bảo vệ 8 lớp: BẬT
              </div>
              <div className="mt-0.5 text-[11px] leading-snug text-foreground/55 tabular-nums">
                Khóa cứng {fmtNum(meta.md_count)} tệp .md, AI/IDE, DB-WAL & Cookie.
              </div>
            </div>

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
          </div>
        </aside>

        {/* MAIN CONTENT WORKSPACE */}
        <main className="min-w-0 flex-1 overflow-hidden">
          {pane(page === "quick", <QuickCleanPage dockerVhdx={meta.docker_vhdx} />)}
          {(mounted.has("deep") || mounted.has("tree")) && pane(isDisk, <DeepDiskPage mode={page === "tree" ? "tree" : "deep"} />)}
          {mounted.has("uninst") && pane(page === "uninst", <UninstallerPage />)}
          {mounted.has("lag") && pane(page === "lag", <FixLagPage />)}
          {mounted.has("startup") && pane(page === "startup", <StartupPage />)}
          {mounted.has("doctor") && pane(page === "doctor", <DoctorPage />)}
          {mounted.has("health") && pane(page === "health", <HealthPage />)}
        </main>
      </div>

      {/* SIGNATURE COLLAPSIBLE LIVE REQUEST STREAM BAR */}
      <ConsoleDrawer />
      <ConfirmHost />
    </div>
  );
}
