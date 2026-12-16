import { useEffect, useState } from "react";
import {
  ArrowsClockwise,
  CircleNotch,
  CloudArrowDown,
  Cpu,
  Desktop,
  HardDrives,
  ShieldCheck,
  Warning,
} from "@phosphor-icons/react";
import { api, fmtBytes, fmtNum, type DiskHealthItem, type HardwareSnapshot, type OtaInfo } from "../api";
import Button from "../components/Button";

const LEVEL_MAP = {
  ok: ["Tốt", "vx-pill-ok"],
  warn: ["Cảnh báo", "vx-pill-warn"],
  bad: ["Nên sao lưu", "vx-pill-bad"],
  unknown: ["Chưa rõ", "vx-pill-muted"],
} as const;

function DiskSmartCard({ d, trim }: { d: DiskHealthItem; trim: boolean }) {
  const [lbl, badgeCls] = LEVEL_MAP[d.level];
  const meta = [d.media !== "Unspecified" ? d.media : "SSD/HDD", d.bus, fmtBytes(d.size)].filter(Boolean).join(" · ");
  const stats: [string, string][] = [];
  if (d.pct !== null) stats.push(["Sức khỏe NAND", `${d.pct}%`]);
  if (d.temp !== null) stats.push(["Nhiệt độ" + (d.temp_max ? ` · đỉnh ${d.temp_max}°C` : ""), `${d.temp}°C`]);
  if (d.hours !== null) stats.push(["Giờ hoạt động", fmtNum(d.hours)]);
  if (d.smart) stats.push(["Lỗi đọc/ghi", String(d.errors)]);

  return (
    <section className="vx-card vx-rise flex flex-col justify-between rounded-3xl p-5 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="truncate text-[16px] font-semibold tracking-tight text-foreground">{d.name}</div>
          <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-foreground/55">
            <span>{meta}</span>
            <span>·</span>
            <span className={trim ? "vx-text-ok font-medium" : "vx-text-warn font-medium"}>
              TRIM: {trim ? "Đang bật" : "Đang tắt"}
            </span>
          </div>
        </div>
        <span className={`shrink-0 rounded-full px-3 py-1 text-xs font-bold whitespace-nowrap ${badgeCls}`}>
          {lbl}
          {d.pct !== null ? ` ${d.pct}%` : ""}
        </span>
      </div>

      {stats.length > 0 && (
        <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-4">
          {stats.map(([k, v]) => (
            <div key={k} className="rounded-2xl border border-ink/7 bg-ink/[0.028] px-3.5 py-3">
              <div className="text-xl font-semibold tracking-tight text-foreground tabular-nums sm:text-2xl">{v}</div>
              <div className="mt-1 truncate text-[11.5px] text-foreground/55" title={k}>
                {k}
              </div>
            </div>
          ))}
        </div>
      )}

      {d.issues.length > 0 && (
        <div className="vx-text-warn mt-3.5 flex items-center gap-2 text-sm font-medium">
          <Warning size={17} weight="fill" className="shrink-0" />
          {d.issues.join(" · ")}
        </div>
      )}
    </section>
  );
}

export default function HealthPage() {
  const [hw, setHw] = useState<HardwareSnapshot | null>(null);
  const [ota, setOta] = useState<OtaInfo | null>(null);
  const [checkingOta, setCheckingOta] = useState(false);

  const load = () => {
    setHw(null);
    api.hardware_snapshot().then(setHw);
  };

  useEffect(load, []);

  const checkOta = async () => {
    setCheckingOta(true);
    setOta(await api.ota_check());
    setCheckingOta(false);
  };

  return (
    <div className="vx-page flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 px-1">
        <div className="flex items-center gap-2">
          <HardDrives size={20} weight="fill" className="shrink-0 text-accent" />
          <h1 className="text-[17px] font-semibold text-foreground sm:text-[18px]">
            Sức khỏe S.M.A.R.T Đa Ổ Cứng & Phần Cứng
          </h1>
        </div>
        <Button variant="secondary" size="sm" icon={<ArrowsClockwise size={15} weight="bold" />} disabled={!hw} onClick={load}>
          Làm mới
        </Button>
      </div>

      {!hw ? (
        <div className="flex justify-center py-12">
          <CircleNotch size={24} className="animate-spin text-accent" />
        </div>
      ) : (
        <>
          {/* SYSTEM TELEMETRY STRIP */}
          <section className="vx-card vx-rise flex flex-wrap items-center gap-x-5 gap-y-2 rounded-2xl px-5 py-3.5 text-xs text-foreground/70">
            <span className="inline-flex items-center gap-1.5 font-semibold text-foreground">
              <Desktop size={15} weight="fill" className="text-accent-cyan" />
              {hw.pc} ({hw.user})
            </span>
            <span className="inline-flex items-center gap-1.5 tabular-nums">
              <Cpu size={15} weight="fill" className="text-accent" />
              RAM {fmtBytes(hw.ram.used)} / {fmtBytes(hw.ram.total)} ({hw.ram.pct}%)
            </span>
            <span className={`rounded-full px-2.5 py-0.5 font-semibold ${hw.admin ? "vx-pill-ok" : "vx-pill-warn"}`}>
              {hw.admin ? "Quyền Administrator" : "Quyền User thường"}
            </span>
            <span className={`rounded-full px-2.5 py-0.5 font-semibold ${hw.trim ? "vx-pill-ok" : "vx-pill-warn"}`}>
              SSD TRIM: {hw.trim ? "Đang bật" : "Đang tắt"}
            </span>
          </section>

          {/* MULTI-DISK S.M.A.R.T GRID (2-COL ON WIDE SCREENS!) */}
          <div className={`grid grid-cols-1 gap-4 ${hw.disks.length > 1 ? "xl:grid-cols-2" : ""}`}>
            {hw.disks.map((d, i) => (
              <DiskSmartCard key={`${d.name}-${i}`} d={d} trim={hw.trim} />
            ))}
          </div>

          {/* ALL VOLUMES */}
          <div className="flex flex-col gap-2">
            <h3 className="px-1 text-sm font-semibold text-foreground/80">Dung lượng toàn bộ phân vùng ({hw.vols.length})</h3>
            <div className="vx-card vx-rise flex flex-col gap-1 rounded-2xl p-2.5">
              {hw.vols.map((v) => {
                const pct = v.total ? (v.used / v.total) * 100 : 0;
                const low = v.free < v.total * 0.1;
                return (
                  <div key={v.root} className="flex items-center gap-3 rounded-xl px-3 py-2.5 sm:gap-4">
                    <span className="w-9 shrink-0 font-mono text-sm font-semibold text-foreground">{v.root}</span>
                    <div className="h-2.5 min-w-[80px] flex-1 overflow-hidden rounded-full bg-ink/[0.07]">
                      <div
                        className={`h-full rounded-full ${low ? "bg-rose-500" : "bg-gradient-to-r from-accent to-accent-cyan"}`}
                        style={{ width: `${Math.max(2, pct)}%` }}
                      />
                    </div>
                    <span className={`shrink-0 text-right text-xs whitespace-nowrap tabular-nums ${low ? "vx-text-bad font-semibold" : "text-foreground/65"}`}>
                      trống <b className="text-foreground/90">{fmtBytes(v.free)}</b> / {fmtBytes(v.total)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* OTA UPDATE CARD */}
          <section className="vx-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                <ShieldCheck size={18} weight="fill" className="shrink-0 text-accent" />
                Cập nhật OTA trực tiếp từ GitHub Releases (TLS 1.2 + SHA-256)
              </div>
              <p className="mt-1 text-xs text-foreground/60">
                {ota
                  ? ota.ok
                    ? ota.update_available
                      ? `Đã có phiên bản mới ${ota.tag} (hiện tại v${ota.current})!`
                      : `Bạn đang dùng phiên bản mới nhất v${ota.current} (GitHub: ${ota.tag}).`
                    : `Không kết nối được GitHub API: ${ota.error}`
                  : "Kiểm tra bản phát hành mới nhất tại github.com/0xdatprofile/vxnqr-smart-cleaner-pro."}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <Button variant="secondary" size="sm" loading={checkingOta} icon={<CloudArrowDown size={16} weight="fill" />} onClick={checkOta}>
                Kiểm tra bản mới
              </Button>
              {ota?.update_available && ota.release_url && (
                <Button size="sm" onClick={() => api.open_url(ota.release_url!)}>
                  Tải bản mới
                </Button>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
