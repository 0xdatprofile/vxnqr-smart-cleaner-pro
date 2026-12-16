import { useEffect, useState } from "react";
import { ArrowCounterClockwise, CheckCircle, Cpu, Gauge, GlobeHemisphereWest, Lightning } from "@phosphor-icons/react";
import { api, fmtBytes, type PowerPlanInfo, type RamSnapshot } from "../api";
import BigNum from "../components/BigNum";
import Button from "../components/Button";

export default function FixLagPage() {
  const [ram, setRam] = useState<RamSnapshot>({ total: 0, used: 0, free: 0, pct: 0 });
  const [power, setPower] = useState<PowerPlanInfo>({ mode: "other", name: "", guid: "", has_backup: false });
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const [pingMs, setPingMs] = useState<number | null>(null);

  useEffect(() => {
    api.ram_live().then(setRam);
    api.lag_power_active().then(setPower);
    const id = setInterval(() => api.ram_live().then(setRam), 3000);
    return () => clearInterval(id);
  }, []);

  const runAction = async (tag: string, fn: () => Promise<{ msg?: string; ram?: RamSnapshot; ping_ms?: number | null }>) => {
    setBusy(tag);
    const r = await fn();
    if (r.ram) setRam(r.ram);
    if (r.ping_ms !== undefined) setPingMs(r.ping_ms);
    if (r.msg) setMsg(r.msg);
    api.lag_power_active().then(setPower);
    setBusy("");
  };

  const ramBarCls =
    ram.pct >= 85
      ? "bg-rose-500"
      : ram.pct >= 70
        ? "bg-amber-500"
        : "bg-gradient-to-r from-accent to-accent-cyan";

  return (
    <div className="vx-page flex flex-col gap-5">
      <section className="vx-card vx-card-pad vx-rise rounded-3xl">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0 flex-1">
            <BigNum label="Bộ nhớ RAM vật lý đang rảnh" bytes={ram.free} accent />
            <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13.5px] text-foreground/60 tabular-nums">
              <span className="whitespace-nowrap">
                Đang dùng <b className="text-foreground/90">{fmtBytes(ram.used)}</b> / {fmtBytes(ram.total)} ({ram.pct}%)
              </span>
              {pingMs !== null && (
                <span className="vx-pill-ok rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                  Ping 1.1.1.1: {pingMs}ms
                </span>
              )}
              {power.name && (
                <span className="vx-pill-info rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                  Nguồn: {power.name}
                </span>
              )}
            </div>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2.5">
            <Button
              variant="secondary"
              loading={busy === "ram"}
              icon={<Cpu size={17} weight="fill" />}
              onClick={() =>
                runAction("ram", () =>
                  api.lag_ram_trim().then((r) => ({ ...r, msg: `Đã thu hồi +${fmtBytes(r.freed)} trên ${r.trimmed_procs} tiến trình nền.` }))
                )
              }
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

        <div className="mt-6 h-2.5 overflow-hidden rounded-full bg-ink/[0.07]">
          <div className={`h-full rounded-full transition-[width] duration-500 ${ramBarCls}`} style={{ width: `${ram.pct}%` }} />
        </div>

        {msg && (
          <div className="mt-3.5 flex items-center gap-2 text-[13.5px] text-foreground/85">
            <CheckCircle size={17} weight="fill" className="shrink-0 text-ok" />
            <span>{msg}</span>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <section className="vx-card flex flex-col justify-between rounded-2xl p-5">
          <div className="flex items-start gap-3">
            <span className="vx-pill-info flex size-9 shrink-0 items-center justify-center rounded-xl">
              <GlobeHemisphereWest size={20} weight="fill" />
            </span>
            <div>
              <h3 className="font-semibold text-foreground">Tối ưu Mạng & Giảm độ trễ Ping</h3>
              <p className="mt-1 text-xs leading-relaxed text-foreground/55">
                Flush DNS + chuẩn hóa TCP Auto-Tuning = normal (giữ nguyên MTU chuẩn, không phá cấu hình VPN).
              </p>
            </div>
          </div>
          <div className="mt-4">
            <Button variant="secondary" size="sm" loading={busy === "net"} onClick={() => runAction("net", api.lag_net_boost)}>
              Làm sạch DNS & Đo Ping ngay
            </Button>
          </div>
        </section>

        <section className="vx-card flex flex-col justify-between rounded-2xl p-5">
          <div className="flex items-start gap-3">
            <span className="vx-pill-ok flex size-9 shrink-0 items-center justify-center rounded-xl">
              <ArrowCounterClockwise size={20} weight="bold" />
            </span>
            <div>
              <h3 className="font-semibold text-foreground">Hoàn tác 100% Mặc định Gốc</h3>
              <p className="mt-1 text-xs leading-relaxed text-foreground/55">
                Khôi phục nguyên trạng toàn bộ Registry UI/MMCSS & gói nguồn điện từ bản sao lưu JSON gốc.
              </p>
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
            <Gauge size={18} weight="fill" className="text-accent" />
            Chế độ Nguồn điện Hệ thống (Power Plan chuẩn Microsoft)
          </div>
          {power.name && <span className="text-xs text-foreground/50">Đang kích hoạt: {power.name}</span>}
        </div>
        <div className="mt-3.5 grid grid-cols-1 gap-3 sm:grid-cols-3">
          {(
            [
              ["balanced", "Balanced", "Cân đối mát máy · khuyên dùng cho Laptop"],
              ["high", "High Performance", "Giữ xung ổn định cho công việc nặng"],
              ["ultimate", "Ultimate Performance", "Hiệu năng tối đa cho PC / Workstation"],
            ] as const
          ).map(([id, title, desc]) => {
            const active = power.mode === id;
            return (
              <button
                key={id}
                type="button"
                disabled={Boolean(busy)}
                onClick={() => runAction(id, () => api.lag_power_plan(id))}
                className={`flex cursor-pointer flex-col items-start rounded-xl border p-3.5 text-left transition-[border-color,background-color,transform] duration-150 active:scale-[0.98] ${
                  active
                    ? "border-accent/60 bg-accent/[0.1] shadow-[0_0_0_1px_rgba(16,185,129,0.2)]"
                    : "border-ink/10 bg-ink/[0.02] hover:border-accent/45 hover:bg-ink/[0.04]"
                }`}
              >
                <div className="flex w-full items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-foreground">{title}</span>
                  {active && (
                    <span className="vx-pill-ok shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold">ĐANG DÙNG</span>
                  )}
                </div>
                <span className="mt-1.5 text-xs leading-relaxed text-foreground/55">{desc}</span>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}
