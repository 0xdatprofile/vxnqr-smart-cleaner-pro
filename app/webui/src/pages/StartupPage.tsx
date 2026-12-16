import { useEffect, useMemo, useState } from "react";
import {
  ArrowCounterClockwise,
  ArrowsClockwise,
  CircleNotch,
  FolderOpen,
  LockSimple,
  MagnifyingGlass,
  Pause,
  Play,
  Rocket,
  X,
} from "@phosphor-icons/react";
import { api, type StartupRow } from "../api";
import Button from "../components/Button";

const IMPACT_CLS: Record<string, string> = {
  CAO: "vx-pill-bad",
  "TRUNG BÌNH": "vx-pill-warn",
  THẤP: "vx-pill-ok",
};

function extractExePath(cmd: string): string {
  const s = (cmd || "").trim();
  if (!s) return "";
  if (s.startsWith('"')) {
    const end = s.indexOf('"', 1);
    if (end > 1) return s.slice(1, end);
  }
  const m = s.match(/([A-Za-z]:\\[^\r\n"]+\.(?:exe|bat|cmd|vbs|lnk))/i);
  return m ? m[1] : "";
}

export default function StartupPage() {
  const [rows, setRows] = useState<StartupRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | "on" | "vault">("all");

  const load = async () => {
    setLoading(true);
    const list = await api.startup_list();
    setRows(list);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const toggle = async (r: StartupRow) => {
    const res = await api.startup_toggle(r.id, !r.enabled);
    setMsg(res.msg);
    await load();
  };

  const restoreAll = async () => {
    const res = await api.startup_restore_all();
    setMsg(res.msg);
    await load();
  };

  const activeCount = rows.filter((r) => r.enabled).length;
  const vaultCount = rows.filter((r) => !r.enabled).length;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return rows.filter((r) => {
      if (filter === "on" && !r.enabled) return false;
      if (filter === "vault" && r.enabled) return false;
      if (!q) return true;
      return r.name.toLowerCase().includes(q) || r.command.toLowerCase().includes(q) || r.scope.toLowerCase().includes(q);
    });
  }, [rows, query, filter]);

  return (
    <div className="vx-page flex flex-col gap-5">
      <section className="vx-card vx-card-pad vx-rise rounded-3xl">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <Rocket size={20} weight="fill" className="shrink-0 text-accent" />
              <h1 className="text-[18px] font-semibold tracking-tight text-foreground sm:text-xl">
                Quản Lý Khởi Động Cùng Windows (Startup Vault)
              </h1>
            </div>
            <p className="mt-1.5 text-[13.5px] text-foreground/60">
              Đang bật <b className="text-foreground">{activeCount}</b> mục · Tạm cất trong JSON Vault{" "}
              <b className="text-accent">{vaultCount}</b> mục. Khóa cứng bảo vệ Windows Defender, Driver & bộ gõ Tiếng Việt (UniKey/EVKey).
            </p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <Button variant="secondary" size="sm" icon={<ArrowsClockwise size={15} weight="bold" />} onClick={load}>
              Làm mới
            </Button>
            {vaultCount > 0 && (
              <Button variant="secondary" size="sm" icon={<ArrowCounterClockwise size={15} weight="bold" />} onClick={restoreAll}>
                Khôi phục Vault ({vaultCount})
              </Button>
            )}
          </div>
        </div>

        {/* SEARCH & FILTER BAR */}
        <div className="mt-4 flex flex-wrap items-center gap-2.5">
          <div className="relative min-w-[200px] flex-1">
            <MagnifyingGlass size={15} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-foreground/45" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm tên ứng dụng hoặc đường dẫn khởi động..."
              className="h-9 w-full rounded-xl border border-ink/10 bg-background/80 pr-8 pl-9 text-[13px] text-foreground outline-none focus:border-accent"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer rounded p-0.5 text-foreground/45 hover:text-foreground"
              >
                <X size={13} />
              </button>
            )}
          </div>
          <div className="flex rounded-xl border border-ink/10 p-1 text-xs">
            {(
              [
                ["all", `Tất cả (${rows.length})`],
                ["on", `Đang bật (${activeCount})`],
                ["vault", `Trong Vault (${vaultCount})`],
              ] as const
            ).map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                onClick={() => setFilter(k)}
                className={`h-7 cursor-pointer rounded-lg px-2.5 font-medium whitespace-nowrap transition-colors ${
                  filter === k ? "vx-pill-ok font-semibold" : "text-foreground/60 hover:text-foreground"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>

        {msg && <div className="vx-text-ok mt-3 text-xs font-medium">{msg}</div>}
      </section>

      <div className="vx-card vx-rise flex flex-col rounded-2xl p-1.5">
        {loading ? (
          <div className="flex justify-center py-10">
            <CircleNotch size={22} className="animate-spin text-accent" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="px-4 py-8 text-center text-sm text-foreground/55">Không tìm thấy mục khởi động nào khớp bộ lọc.</div>
        ) : (
          filtered.map((r) => {
            const exePath = extractExePath(r.command);
            return (
              <div key={r.id} className="flex items-center gap-3 rounded-xl px-3.5 py-2.5 transition-colors hover:bg-ink/[0.04]">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className={`truncate text-sm font-semibold ${r.enabled ? "text-foreground" : "text-foreground/45 line-through"}`}>
                      {r.name}
                    </span>
                    <span className="vx-pill-muted rounded px-1.5 py-px font-mono text-[10.5px] font-medium">{r.scope}</span>
                    <span className={`rounded px-1.5 py-px text-[10.5px] font-bold ${IMPACT_CLS[r.impact] || "vx-pill-muted"}`}>
                      {r.impact}
                    </span>
                    {r.is_protected && (
                      <span className="vx-pill-warn inline-flex items-center gap-1 rounded px-1.5 py-px text-[10.5px] font-bold">
                        <LockSimple size={10} weight="fill" /> BẢO VỆ
                      </span>
                    )}
                  </div>
                  <div className="mt-0.5 truncate font-mono text-[11.5px] text-foreground/45" title={r.command}>
                    {r.command}
                  </div>
                </div>
                {exePath && (
                  <button
                    type="button"
                    title={`Mở vị trí tệp: ${exePath}`}
                    onClick={() => api.open_path(exePath, true)}
                    className="flex size-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-foreground"
                  >
                    <FolderOpen size={16} weight="fill" />
                  </button>
                )}
                {r.is_protected ? (
                  <span className="shrink-0 px-2 text-xs font-medium text-foreground/45">Khóa cứng</span>
                ) : (
                  <Button
                    variant={r.enabled ? "secondary" : "primary"}
                    size="sm"
                    icon={r.enabled ? <Pause size={13} weight="fill" /> : <Play size={13} weight="fill" />}
                    onClick={() => toggle(r)}
                  >
                    {r.enabled ? "Tạm tắt" : "Bật lại"}
                  </Button>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
