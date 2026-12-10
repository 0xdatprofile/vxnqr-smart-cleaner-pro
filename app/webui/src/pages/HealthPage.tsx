import { useEffect, useState } from "react";
import { ArrowsClockwise, CircleNotch, CloudArrowDown, HardDrives, ShieldCheck, Warning } from "@phosphor-icons/react";
import { api, fmtBytes, fmtNum, type DiskHealthItem, type HardwareSnapshot, type OtaInfo } from "../api";
import Button from "../components/Button";

const LEVEL_MAP = {
  ok: ["Tốt", "#10b981"],
  warn: ["Cảnh báo", "#fbbf24"],
  bad: ["Nên sao lưu", "#f43f5e"],
  unknown: ["Chưa rõ", "#64748b"],
} as const;

function DiskSmartCard({ d, trim }: { d: DiskHealthItem; trim: boolean }) {
  const [lbl, col] = LEVEL_MAP[d.level];
  const meta = [d.media !== "Unspecified" ? d.media : "SSD/HDD", d.bus, fmtBytes(d.size)].filter(Boolean).join(" · ");
  const stats: [string, string][] = [];
  if (d.pct !== null) stats.push(["Sức khỏe NAND", `${d.pct}%`]);
  if (d.temp !== null) stats.push(["Nhiệt độ" + (d.temp_max ? ` · đỉnh ${d.temp_max}°C` : ""), `${d.temp}°C`]);
  if (d.hours !== null) stats.push(["Giờ hoạt động", fmtNum(d.hours)]);
  if (d.smart) stats.push(["Lỗi đọc/ghi", String(d.errors)]);

  return (
    <section className="vx-card vx-rise rounded-3xl p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="truncate text-[16.5px] font-semibold tracking-tight text-foreground">{d.name}</div>
          <div className="mt-1 flex items-center gap-2 text-xs text-foreground/50">
            <span>{meta}</span>
            <span>·</span>
            <span className={trim ? "text-accent" : "text-warn"}>TRIM: {trim ? "Đang bật" : "Đang tắt"}</span>
          </div>
        </div>
        <span className="shrink-0 rounded-full px-3 py-1 text-xs font-bold text-black" style={{ background: col }}>
          {lbl}
          {d.pct !== null ? ` ${d.pct}%` : ""}
        </span>
      </div>

      {stats.length > 0 && (
        <div className="mt-5 grid gap-3" style={{ gridTemplateColumns: `repeat(${stats.length}, minmax(0, 1fr))` }}>
          {stats.map(([k, v]) => (
            <div key={k} className="rounded-2xl border border-ink/6 bg-ink/[0.03] px-4 py-3.5">
              <div className="text-2xl font-semibold tracking-tight text-foreground tabular-nums">{v}</div>
              <div className="mt-1 truncate text-xs text-foreground/50">{k}</div>
            </div>
          ))}
        </div>
      )}

      {d.issues.length > 0 && (
        <div className="mt-4 flex items-center gap-2 text-sm font-medium" style={{ color: col }}>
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
    <div className="mx-auto flex max-w-4xl flex-col gap-5 px-8 py-7">
      <div className="flex items-center justify-between px-1">
        <div className="flex items-center gap-2">
          <HardDrives size={19} weight="fill" className="text-accent" />
          <h2 className="text-[16px] font-semibold text-foreground">Sức khỏe S.M.A.R.T Đa Ổ Cứng & Phần Cứng</h2>
        </div>
        <Button variant="secondary" size="sm" icon={<ArrowsClockwise size={15} weight="bold" />} disabled={!hw} onClick={load}>
          Làm mới
        </Button>
      </div>

      {!hw ? (
        <div className="flex justify-center py-10">
          <CircleNotch size={24} className="animate-spin text-accent" />
        </div>
      ) : (
        <>
          {hw.disks.map((d, i) => (
            <DiskSmartCard key={`${d.name}-${i}`} d={d} trim={hw.trim} />
          ))}

          {/* ALL VOLUMES */}
          <h3 className="mt-2 px-1 text-sm font-semibold text-foreground/80">Dung lượng toàn bộ phân vùng</h3>
          <div className="vx-card vx-rise flex flex-col gap-1 rounded-2xl p-2.5">
            {hw.vols.map((v) => {
              const pct = v.total ? (v.used / v.total) * 100 : 0;
              const low = v.free < v.total * 0.1;
              return (
                <div key={v.root} className="flex items-center gap-4 rounded-xl px-3 py-2.5">
                  <span className="w-10 font-mono text-sm font-semibold text-foreground">{v.root}</span>
                  <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-ink/[0.06]">
                    <div
                      className={`h-full rounded-full ${low ? "bg-rose-500" : "bg-gradient-to-r from-accent to-accent-cyan"}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <span className={`w-60 text-right text-xs tabular-nums ${low ? "font-semibold text-bad" : "text-foreground/60"}`}>
                    trống {fmtBytes(v.free)} / {fmtBytes(v.total)}
                  </span>
                </div>
              );
            })}
          </div>

          {/* OTA UPDATE CARD */}
          <section className="vx-card flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
            <div className="min-w-0">
              <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                <ShieldCheck size={18} weight="fill" className="text-accent" />
                Cập nhật OTA trực tiếp từ GitHub Releases (TLS 1.2 + SHA-256)
              </div>
              <p className="mt-1 text-xs text-foreground/55">
                {ota
                  ? ota.ok
                    ? ota.update_available
                      ? `Đã có phiên bản mới ${ota.tag} (hiện tại v${ota.current})!`
                      : `Bạn đang dùng phiên bản mới nhất v${ota.current} (GitHub: ${ota.tag}).`
                    : `Không kết nối được GitHub API: ${ota.error}`
                  : "Kiểm tra bản phát hành mới nhất tại github.com/0xdatprofile/vxnqr-smart-cleaner-pro."}
              </p>
            </div>
            <div className="flex items-center gap-2">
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
