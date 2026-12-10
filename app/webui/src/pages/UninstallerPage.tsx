import { useEffect, useMemo, useState } from "react";
import {
  AppWindow,
  ArrowsClockwise,
  CircleNotch,
  Crosshair,
  FolderOpen,
  Ghost,
  LockSimple,
  MagnifyingGlass,
  Package,
  RocketLaunch,
  ShieldCheck,
  Trash,
} from "@phosphor-icons/react";
import { api, fmtBytes, type AppItem, type RemnantRow } from "../api";
import Button from "../components/Button";
import Checkbox from "../components/Checkbox";
import { askConfirm } from "../components/ConfirmModal";

type FilterTab = "all" | "orphan" | "unused" | "portable";

function formatLastUsed(ts: number | null): string {
  if (!ts) return "Chưa ghi nhận mở gần đây";
  const days = Math.max(0, Math.floor((Date.now() / 1000 - ts) / 86400));
  if (days === 0) return "Mở hôm nay";
  if (days === 1) return "Mở hôm qua";
  return `Mở lần cuối ${days} ngày trước`;
}

export default function UninstallerPage() {
  const [apps, setApps] = useState<AppItem[]>([]);
  const [icons, setIcons] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [hideNoise, setHideNoise] = useState(true);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<FilterTab>("all");

  const [selectedApp, setSelectedApp] = useState<AppItem | null>(null);
  const [remnants, setRemnants] = useState<RemnantRow[]>([]);
  const [remBusy, setRemBusy] = useState(false);
  const [bannerMsg, setBannerMsg] = useState("");

  const loadCatalog = async (hide = hideNoise) => {
    setLoading(true);
    setBannerMsg("");
    const list = await api.apps_catalog(hide);
    setApps(list);
    setLoading(false);
    // Tải dần Icon .exe thật cho top 45 app đầu
    const topIds = list.slice(0, 45).map((a) => a.id);
    if (topIds.length) {
      api.apps_icons(topIds).then((ic) => setIcons((prev) => ({ ...prev, ...ic })));
    }
  };

  useEffect(() => {
    loadCatalog(true);
  }, []);

  const counts = useMemo(
    () => ({
      all: apps.length,
      orphan: apps.filter((a) => a.is_orphaned).length,
      unused: apps.filter((a) => a.unused60).length,
      portable: apps.filter((a) => a.is_portable).length,
    }),
    [apps]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return apps.filter((a) => {
      if (filter === "orphan" && !a.is_orphaned) return false;
      if (filter === "unused" && !a.unused60) return false;
      if (filter === "portable" && !a.is_portable) return false;
      if (!q) return true;
      return (
        a.name.toLowerCase().includes(q) ||
        a.publisher.toLowerCase().includes(q) ||
        a.install_dir.toLowerCase().includes(q)
      );
    });
  }, [apps, query, filter]);

  const scanAppRemnants = async (app: AppItem) => {
    setSelectedApp(app);
    setRemnants([]);
    setBannerMsg("");
    if (app.is_protected) {
      setBannerMsg(`Khiên bảo vệ đã khóa cứng '${app.name}' (Thành phần cốt lõi Windows / AI IDE).`);
      return;
    }
    setRemBusy(true);
    const rems = await api.apps_scan_remnants(app.id);
    setRemnants(rems);
    setRemBusy(false);
    const tot = rems.reduce((s, r) => s + r.size, 0);
    setBannerMsg(
      rems.length
        ? `Phát hiện ${rems.length} dấu vết tàn dư (${fmtBytes(tot)}) trên 9 tầng — kiểm tra và bấm [Diệt sạch].`
        : `Sạch 100%: Không tìm thấy tàn dư nào còn sót của '${app.name}'.`
    );
  };

  const traceCustom = async (kind: "file" | "folder") => {
    setRemBusy(true);
    const res = kind === "file" ? await api.apps_pick_file_trace() : await api.apps_pick_folder_trace();
    setRemBusy(false);
    if (!res) return;
    setApps((prev) => [res.app, ...prev.filter((x) => x.id !== res.app.id)]);
    if (res.icon) setIcons((prev) => ({ ...prev, [res.app.id]: res.icon }));
    setSelectedApp(res.app);
    setRemnants(res.remnants);
    setBannerMsg(`Truy vết trực tiếp '${res.app.name}': tìm thấy ${res.remnants.length} dấu vết liên quan.`);
  };

  const runFullUninstall = async () => {
    if (!selectedApp || selectedApp.is_protected) return;
    const ok = await askConfirm({
      title: `Gỡ gốc & Truy vết 9 tầng cho '${selectedApp.name}'?`,
      okLabel: "Chạy bộ gỡ gốc + Quét sót",
      body: (
        <p className="text-sm text-foreground/70">
          {selectedApp.is_orphaned
            ? "Ứng dụng này đã mất tệp Uninstall gốc (Tàn dư mồ côi). Hệ thống sẽ bỏ qua bước gỡ gốc và quét thẳng 9 tầng tàn dư."
            : selectedApp.is_portable
              ? "Đây là Tool Portable không có trình gỡ riêng. Hệ thống sẽ đóng tiến trình đang khóa và quét toàn bộ 9 tầng dấu vết."
              : "Bước 1: Đóng tiến trình đang khóa và mở trình gỡ chính hãng của phần mềm. Bước 2: Tự động quét sâu 9 tầng tàn dư còn sót lại để bạn duyệt xóa sạch."}
        </p>
      ),
    });
    if (!ok) return;
    setRemBusy(true);
    const res = await api.apps_uninstall_full(selectedApp.id);
    setRemnants(res.remnants);
    setBannerMsg(res.msg);
    setRemBusy(false);
  };

  const wipeCheckedRemnants = async () => {
    if (!selectedApp) return;
    const checked = remnants.filter((r) => r.selected);
    if (!checked.length) return;
    const tot = checked.reduce((s, r) => s + r.size, 0);
    const ok = await askConfirm({
      title: `Diệt tận gốc ${checked.length} tàn dư của '${selectedApp.name}'?`,
      danger: true,
      okLabel: "Diệt sạch (.REG Backup)",
      body: (
        <div className="flex flex-col gap-2.5 text-sm">
          <div className="flex items-center gap-2 rounded-xl bg-emerald-500/10 px-3 py-2 text-[13px] text-emerald-400">
            <ShieldCheck size={17} weight="fill" className="shrink-0" />
            Tự động xuất bản sao lưu khóa Registry (.reg) trước khi xóa · Khóa cứng 100% hệ thống & AI.
          </div>
          <p className="text-foreground/65">
            Tổng dung lượng giải phóng ước tính: <b className="text-foreground">{fmtBytes(tot)}</b> ({checked.length} mục bao gồm thư mục, lối tắt, dịch vụ & khóa Registry đã tích).
          </p>
        </div>
      ),
    });
    if (!ok) return;
    setRemBusy(true);
    const res = await api.apps_wipe_remnants(
      selectedApp.id,
      checked.map((r) => r.id)
    );
    setRemnants([]);
    setBannerMsg(`Đã diệt sạch ${res.deleted} tàn dư (+${fmtBytes(res.freed)})${res.backup ? ` · Đã lưu ${res.backup.split("\\").pop()}` : ""}.`);
    setRemBusy(false);
    loadCatalog(hideNoise);
  };

  const checkedCount = remnants.filter((r) => r.selected).length;

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-5 px-8 py-7">
      {/* HEADER CARD */}
      <section className="vx-card vx-rise rounded-3xl p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="inline-flex items-center gap-2">
              <h1 className="text-xl font-semibold tracking-tight text-foreground">Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng</h1>
              <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-accent">ĐỘC QUYỀN VXNQR</span>
            </div>
            <p className="mt-1.5 text-[13.5px] text-foreground/55">
              Smart Path Hunter tự mò đường dẫn gốc, kết hợp <b className="text-foreground/80">UserAssist</b> (ngày mở cuối), bắt gọn phần mềm mồ côi & diệt sạch 9 tầng tàn dư kèm sao lưu <code className="font-mono text-xs">.REG</code>.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" icon={<Crosshair size={16} weight="bold" />} onClick={() => traceCustom("file")}>
              Trỏ .EXE / .LNK
            </Button>
            <Button variant="secondary" size="sm" icon={<FolderOpen size={16} weight="fill" />} onClick={() => traceCustom("folder")}>
              Trỏ Thư mục Tool
            </Button>
            <Button variant="ghost" size="sm" icon={<ArrowsClockwise size={16} weight="bold" />} onClick={() => loadCatalog(hideNoise)}>
              Tải lại
            </Button>
          </div>
        </div>

        {/* SEARCH & FILTER BAR */}
        <div className="mt-5 flex flex-wrap items-center gap-2.5">
          <div className="relative min-w-[230px] flex-1">
            <MagnifyingGlass size={16} className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-foreground/40" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm tên phần mềm, hãng phát hành hoặc đường dẫn..."
              className="h-9 w-full rounded-xl border border-ink/10 bg-background/80 pr-3 pl-9 text-[13.5px] text-foreground outline-none focus:border-accent"
            />
          </div>
          <div className="flex rounded-xl border border-ink/10 p-1 text-xs">
            {(
              [
                ["all", `Tất cả (${counts.all})`],
                ["orphan", `Mồ côi (${counts.orphan})`],
                ["unused", `>60 ngày (${counts.unused})`],
                ["portable", `Portable (${counts.portable})`],
              ] as const
            ).map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                onClick={() => setFilter(k)}
                className={`h-7 cursor-pointer rounded-lg px-2.5 font-medium transition-colors ${
                  filter === k ? "bg-accent/18 text-accent" : "text-foreground/55 hover:text-foreground"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
          <Checkbox
            checked={hideNoise}
            onChange={(v) => {
              setHideNoise(v);
              loadCatalog(v);
            }}
          >
            <span className="text-xs text-foreground/65">Ẩn SDK phụ</span>
          </Checkbox>
        </div>
      </section>

      {/* SPLIT WORKSPACE: CATALOG LIST + 9-SCOPE INSPECTOR */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* LEFT: INSTALLED & PORTABLE APPS */}
        <div className="vx-card flex max-h-[510px] flex-col overflow-hidden rounded-2xl lg:col-span-6">
          <div className="border-b border-ink/8 px-4 py-2.5 text-xs font-semibold tracking-wide text-foreground/50 uppercase">
            Danh mục ứng dụng ({filtered.length})
          </div>
          <div className="flex-1 overflow-y-auto p-1.5">
            {loading ? (
              <div className="flex items-center justify-center py-12">
                <CircleNotch size={22} className="animate-spin text-accent" />
              </div>
            ) : (
              filtered.map((a) => {
                const isSel = selectedApp?.id === a.id;
                return (
                  <div
                    key={a.id}
                    onClick={() => scanAppRemnants(a)}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 transition-colors duration-150 ${
                      isSel ? "bg-accent/14 ring-1 ring-accent/35" : "hover:bg-ink/[0.04]"
                    }`}
                  >
                    {icons[a.id] ? (
                      <img src={icons[a.id]} alt="" className="size-8 shrink-0 rounded-lg object-contain" />
                    ) : a.is_orphaned ? (
                      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-rose-500/15 text-rose-400">
                        <Ghost size={18} weight="fill" />
                      </span>
                    ) : a.is_portable ? (
                      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-cyan-500/15 text-accent-cyan">
                        <Package size={18} weight="fill" />
                      </span>
                    ) : (
                      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-ink/[0.06] text-foreground/45">
                        <AppWindow size={18} weight="fill" />
                      </span>
                    )}

                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-[13.5px] font-semibold text-foreground">{a.name}</span>
                        {a.is_protected && (
                          <span className="inline-flex shrink-0 items-center gap-1 rounded bg-amber-500/15 px-1.5 py-px text-[10px] font-semibold text-amber-400">
                            <LockSimple size={10} weight="fill" /> LÕI
                          </span>
                        )}
                        {a.is_orphaned && (
                          <span className="shrink-0 rounded bg-rose-500/15 px-1.5 py-px text-[10px] font-semibold text-rose-400">
                            MỒ CÔI
                          </span>
                        )}
                        {a.is_portable && (
                          <span className="shrink-0 rounded bg-cyan-500/15 px-1.5 py-px text-[10px] font-semibold text-accent-cyan">
                            PORTABLE
                          </span>
                        )}
                      </div>
                      <div className="mt-0.5 truncate text-[11.5px] text-foreground/45">
                        {formatLastUsed(a.last_used)} · {a.publisher}
                      </div>
                      <div className="truncate font-mono text-[11px] text-foreground/35">{a.install_dir}</div>
                    </div>

                    <span className="shrink-0 text-xs font-medium text-foreground/65 tabular-nums">
                      {a.size > 0 ? fmtBytes(a.size) : "—"}
                    </span>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* RIGHT: 9-SCOPE REMNANT INSPECTOR */}
        <div className="vx-card flex max-h-[510px] flex-col overflow-hidden rounded-2xl lg:col-span-6">
          <div className="flex items-center justify-between gap-2 border-b border-ink/8 px-4 py-2.5">
            <span className="truncate text-xs font-semibold tracking-wide text-foreground/60 uppercase">
              {selectedApp ? `Truy vết 9 tầng · ${selectedApp.name}` : "Bảng truy vết 9 tầng dấu vết"}
            </span>
            {selectedApp && !selectedApp.is_protected && (
              <div className="flex items-center gap-1.5">
                <Button variant="amber" size="sm" loading={remBusy} icon={<RocketLaunch size={14} weight="fill" />} onClick={runFullUninstall}>
                  Gỡ gốc + Quét sót
                </Button>
                <Button variant="danger" size="sm" disabled={!checkedCount || remBusy} icon={<Trash size={14} weight="fill" />} onClick={wipeCheckedRemnants}>
                  Diệt ({checkedCount})
                </Button>
              </div>
            )}
          </div>

          {bannerMsg && (
            <div className="border-b border-ink/6 bg-ink/[0.03] px-4 py-2 text-xs text-foreground/75">{bannerMsg}</div>
          )}

          <div className="flex-1 overflow-y-auto p-2">
            {!selectedApp ? (
              <div className="flex h-full flex-col items-center justify-center gap-2 px-6 py-12 text-center text-sm text-foreground/45">
                <Crosshair size={28} className="text-accent/60" />
                Chọn một phần mềm bên trái (hoặc bấm <b>Trỏ .EXE / Thư mục Tool</b>) để tự mò toàn bộ 9 tầng tệp, Shortcut, Service & Registry liên quan.
              </div>
            ) : remBusy ? (
              <div className="flex flex-col items-center justify-center gap-2 py-12 text-xs text-foreground/55">
                <CircleNotch size={22} className="animate-spin text-accent" />
                Đang truy vết 9 tầng dấu vết trên ổ cứng & Registry...
              </div>
            ) : remnants.length === 0 ? (
              <div className="py-10 text-center text-sm text-foreground/50">
                {selectedApp.is_protected ? "Thành phần cốt lõi đã được Khiên 8 lớp khóa cứng bảo vệ." : "Không tìm thấy tàn dư nào còn sót lại."}
              </div>
            ) : (
              <div className="flex flex-col gap-1">
                {remnants.map((r) => (
                  <div key={r.id} className="flex items-start gap-3 rounded-xl px-3 py-2 hover:bg-ink/[0.04]">
                    <Checkbox
                      checked={r.selected}
                      onChange={(v) => setRemnants((prev) => prev.map((x) => (x.id === r.id ? { ...x, selected: v } : x)))}
                      className="mt-0.5"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-cyan-500/14 px-1.5 py-px text-[11px] font-semibold text-accent-cyan">
                          {r.scope}
                        </span>
                        <span className="rounded bg-emerald-500/14 px-1.5 py-px text-[10.5px] font-medium text-emerald-400">
                          {r.confidence}
                        </span>
                        <span className="ml-auto text-xs font-medium text-foreground/75 tabular-nums">{r.size_text}</span>
                      </div>
                      <div className="mt-1 truncate font-mono text-[11.5px] text-foreground/60" title={r.display_path}>
                        {r.display_path}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
