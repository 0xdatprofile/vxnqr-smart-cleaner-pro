import { useEffect, useState } from "react";
import { ArrowCounterClockwise, CheckCircle, Cpu, Gauge, GlobeHemisphereWest, Lightning } from "@phosphor-icons/react";
import { api, fmtBytes, type RamSnapshot } from "../api";
import BigNum from "../components/BigNum";
import Button from "../components/Button";

export default function FixLagPage() {
  const [ram, setRam] = useState<RamSnapshot>({ total: 0, used: 0, free: 0, pct: 0 });
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const [pingMs, setPingMs] = useState<number | null>(null);

  useEffect(() => {
    api.ram_live().then(setRam);
    const id = setInterval(() => api.ram_live().then(setRam), 3000);
    return () => clearInterval(id);
  }, []);

  const runAction = async (tag: string, fn: () => Promise<{ msg?: string; ram?: RamSnapshot; ping_ms?: number | null }>) => {
    setBusy(tag);
    const r = await fn();
    if (r.ram) setRam(r.ram);
    if (r.ping_ms !== undefined) setPingMs(r.ping_ms);
    if (r.msg) setMsg(r.msg);
    setBusy("");
  };

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-5 px-8 py-7">
      <section className="vx-card vx-rise rounded-3xl p-7">
        <div className="flex items-end justify-between gap-6">
          <div className="min-w-0">
            <BigNum label="Bộ nhớ RAM vật lý đang rảnh" bytes={ram.free} accent />
            <div className="mt-3 text-[13.5px] text-foreground/55 tabular-nums">
              Đang dùng {fmtBytes(ram.used)} / {fmtBytes(ram.total)} ({ram.pct}%)
              {pingMs !== null && ` · Ping 1.1.1.1: ${pingMs}ms`}
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <Button
              variant="secondary"
              loading={busy === "ram"}
              icon={<Cpu size={17} weight="fill" />}
              onClick={() => runAction("ram", () => api.lag_ram_trim().then((r) => ({ ...r, msg: `Đã thu hồi +${fmtBytes(r.freed)} trên ${r.trimmed_procs} tiến trình nền.` })))}
            >
              Thu RAM nhanh
            </Button>
            <Button
              loading={busy === "all"}
              icon={<Lightning size={18} weight="fill" />}
              onClick={() => runAction("all", api.lag_boost_all)}
            >
              Tối ưu toàn diện 1 chạm
            </Button>
          </div>
        </div>

        <div className="mt-7 h-2.5 overflow-hidden rounded-full bg-ink/[0.06]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan transition-[width] duration-500"
            style={{ width: `${ram.pct}%` }}
          />
        </div>

        {msg && (
          <div className="mt-3.5 flex items-center gap-2 text-[13.5px] text-foreground/80">
            <CheckCircle size={17} weight="fill" className="shrink-0 text-ok" />
            <span>{msg}</span>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <section className="vx-card rounded-2xl p-5">
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-cyan-500/15 text-accent-cyan">
              <GlobeHemisphereWest size={20} weight="fill" />
            </span>
            <div>
              <h3 className="font-semibold text-foreground">Tối ưu Mạng & Giảm độ trễ Ping</h3>
              <p className="text-xs text-foreground/50">Flush DNS + chuẩn hóa TCP Auto-Tuning = normal (giữ nguyên MTU chuẩn)</p>
            </div>
          </div>
          <div className="mt-4">
            <Button variant="secondary" size="sm" loading={busy === "net"} onClick={() => runAction("net", api.lag_net_boost)}>
              Làm sạch DNS & Đo Ping ngay
            </Button>
          </div>
        </section>

        <section className="vx-card rounded-2xl p-5">
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-emerald-500/15 text-accent">
              <ArrowCounterClockwise size={20} weight="bold" />
            </span>
            <div>
              <h3 className="font-semibold text-foreground">Hoàn tác 100% Mặc định Gốc</h3>
              <p className="text-xs text-foreground/50">Khôi phục nguyên trạng Registry & Power Plan từ bản sao lưu JSON</p>
            </div>
          </div>
          <div className="mt-4">
            <Button variant="secondary" size="sm" loading={busy === "undo"} onClick={() => runAction("undo", api.lag_undo)}>
              Khôi phục cài đặt gốc
            </Button>
          </div>
        </section>
      </div>

      <section className="vx-card rounded-2xl p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
          <Gauge size={18} weight="fill" className="text-accent" />
          Chế độ Nguồn điện Hệ thống (Power Plan chuẩn Microsoft)
        </div>
        <div className="mt-3.5 grid grid-cols-1 gap-3 sm:grid-cols-3">
          {(
            [
              ["balanced", "Balanced", "Cân đối mát máy · khuyên dùng cho Laptop"],
              ["high", "High Performance", "Giữ xung ổn định cho công việc nặng"],
              ["ultimate", "Ultimate Performance", "Hiệu năng tối đa cho PC / Workstation"],
            ] as const
          ).map(([id, title, desc]) => (
            <button
              key={id}
              type="button"
              disabled={Boolean(busy)}
              onClick={() => runAction(id, () => api.lag_power_plan(id))}
              className="flex cursor-pointer flex-col items-start rounded-xl border border-ink/10 bg-ink/[0.02] p-3.5 text-left transition-[border-color,background-color,transform] duration-150 hover:border-accent/55 hover:bg-ink/[0.04] active:scale-[0.98]"
            >
              <span className="text-sm font-semibold text-foreground">{title}</span>
              <span className="mt-1 text-xs text-foreground/50">{desc}</span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
