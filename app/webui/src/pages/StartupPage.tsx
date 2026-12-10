import { useEffect, useState } from "react";
import { ArrowCounterClockwise, ArrowsClockwise, CircleNotch, LockSimple, Pause, Play, Rocket } from "@phosphor-icons/react";
import { api, type StartupRow } from "../api";
import Button from "../components/Button";

const IMPACT_CLS: Record<string, string> = {
  CAO: "bg-rose-500/15 text-rose-400",
  "TRUNG BÌNH": "bg-amber-500/15 text-amber-400",
  THẤP: "bg-emerald-500/15 text-emerald-400",
};

export default function StartupPage() {
  const [rows, setRows] = useState<StartupRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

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

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-5 px-8 py-7">
      <section className="vx-card vx-rise rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Rocket size={20} weight="fill" className="text-accent" />
              <h1 className="text-xl font-semibold tracking-tight text-foreground">Quản Lý Khởi Động Cùng Windows (Startup Vault)</h1>
            </div>
            <p className="mt-1.5 text-[13.5px] text-foreground/55">
              Đang bật <b className="text-foreground">{activeCount}</b> mục · Tạm cất trong JSON Vault <b className="text-accent">{vaultCount}</b> mục. Khóa cứng bảo vệ Windows Defender, Driver & bộ gõ Tiếng Việt (UniKey/EVKey).
            </p>
          </div>
          <div className="flex items-center gap-2">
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
        {msg && <div className="mt-3 text-xs text-accent">{msg}</div>}
      </section>

      <div className="vx-card vx-rise flex flex-col rounded-2xl p-1.5">
        {loading ? (
          <div className="flex justify-center py-10">
            <CircleNotch size={22} className="animate-spin text-accent" />
          </div>
        ) : rows.length === 0 ? (
          <div className="px-4 py-6 text-center text-sm text-foreground/50">Không tìm thấy mục khởi động nào.</div>
        ) : (
          rows.map((r) => (
            <div key={r.id} className="flex items-center gap-3.5 rounded-xl px-3.5 py-2.5 transition-colors hover:bg-ink/[0.04]">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className={`truncate text-sm font-semibold ${r.enabled ? "text-foreground" : "text-foreground/45 line-through"}`}>
                    {r.name}
                  </span>
                  <span className="rounded bg-ink/[0.07] px-1.5 py-px font-mono text-[10.5px] text-foreground/60">{r.scope}</span>
                  <span className={`rounded px-1.5 py-px text-[10.5px] font-semibold ${IMPACT_CLS[r.impact] || "bg-ink/8 text-foreground/60"}`}>
                    {r.impact}
                  </span>
                  {r.is_protected && (
                    <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-1.5 py-px text-[10.5px] font-semibold text-amber-400">
                      <LockSimple size={10} weight="fill" /> BẢO VỆ
                    </span>
                  )}
                </div>
                <div className="mt-0.5 truncate font-mono text-[11.5px] text-foreground/40" title={r.command}>
                  {r.command}
                </div>
              </div>
              {r.is_protected ? (
                <span className="text-xs text-foreground/40">Khóa cứng</span>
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
          ))
        )}
      </div>
    </div>
  );
}
