import { useEffect, useMemo, useRef, useState } from "react";
import {
  AppWindow,
  ArrowLeft,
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
  X,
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
  const fetchedIconsRef = useRef<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [hideNoise, setHideNoise] = useState(true);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<FilterTab>("all");

  const [selectedApp, setSelectedApp] = useState<AppItem | null>(null);
  const [remnants, setRemnants] = useState<RemnantRow[]>([]);
  const [remBusy, setRemBusy] = useState(false);
  const [bannerMsg, setBannerMsg] = useState("");
  const [mobileDetail, setMobileDetail] = useState(false);

  const loadCatalog = async (hide = hideNoise) => {
    setLoading(true);
    setBannerMsg("");
    fetchedIconsRef.current.clear();
    const list = await api.apps_catalog(hide);
    setApps(list);
    setLoading(false);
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

  // Tự động tải dần Icon .exe thật cho những ứng dụng đang hiện trên bộ lọc hiện tại!
  useEffect(() => {
    if (!filtered.length) return;
    const missing = filtered
      .slice(0, 60)
      .map((a) => a.id)
      .filter((id) => !fetchedIconsRef.current.has(id));
    if (!missing.length) return;
    missing.forEach((id) => fetchedIconsRef.current.add(id));
    api.apps_icons(missing).then((ic) => {
      if (ic && Object.keys(ic).length) {
        setIcons((prev) => ({ ...prev, ...ic }));
      }
    });
  }, [filtered]);

  const scanAppRemnants = async (app: AppItem) => {
    setSelectedApp(app);
    setMobileDetail(true);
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
    // Đồng bộ ngay dung lượng vật lý thật của cả 9 tầng lên dòng ứng dụng bên trái!
    setApps((prev) => prev.map((x) => (x.id === app.id ? { ...x, size: tot, size_estimated: false } : x)));
    setBannerMsg(
      rems.length
        ? `Phát hiện ${rems.length} dấu vết tàn dư (thực chiếm ${fmtBytes(tot)}) trên 9 tầng — duyệt tích và bấm Diệt sạch bên dưới.`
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
    setMobileDetail(true);
    setRemnants(res.remnants);
    setBannerMsg(`Truy vết trực tiếp '${res.app.name}': tìm thấy ${res.remnants.length} dấu vết liên quan.`);
  };

  const runFullUninstall = async () => {
    if (!selectedApp || selectedApp.is_protected) return;
    const ok = await askConfirm({
      title: `Gỡ gốc & Truy vết 9 tầng cho '${selectedApp.name}'?`,
      okLabel: "Chạy bộ gỡ gốc + Quét sót",
      body: (
        <p className="text-sm text-foreground/75">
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
          <div className="vx-pill-ok flex items-center gap-2 rounded-xl px-3 py-2 text-[13px] font-medium">
            <ShieldCheck size={17} weight="fill" className="shrink-0" />
            Tự động xuất bản sao lưu khóa Registry (.reg) trước khi xóa · Khóa cứng 100% hệ thống & AI.
          </div>
          <p className="text-foreground/70">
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

  const checkedRemnants = useMemo(() => remnants.filter((r) => r.selected), [remnants]);
  const checkedBytes = useMemo(() => checkedRemnants.reduce((s, r) => s + r.size, 0), [checkedRemnants]);
  const allRemChecked = remnants.length > 0 && checkedRemnants.length === remnants.length;
  const canOpenInstallDir = Boolean(selectedApp && selectedApp.install_dir && /^[A-Za-z]:\\/.test(selectedApp.install_dir));

  return (
    /* VIEWPORT-LOCKED MASTER-DETAIL WORKSPACE: KHÔNG CUỘN KÉP, KHÔNG TRÀN NÚT Ở MỌI KÍCH THƯỚC MÀN HÌNH */
    <div className="vx-page flex h-full flex-col gap-3.5 overflow-hidden">
      {/* COMPACT HEADER & FILTER CARD */}
      <section className="vx-card vx-rise shrink-0 rounded-2xl p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-[17px] font-semibold tracking-tight text-foreground sm:text-[19px]">
                Gỡ Phần Mềm & Tool Portable Tận Gốc 9 Tầng
              </h1>
              <span className="vx-pill-ok shrink-0 rounded-md px-2 py-0.5 text-[10.5px] font-bold tracking-wide">
                ĐỘC QUYỀN VXNQR
              </span>
            </div>
            <p className="mt-1 text-[13px] text-foreground/55">
              Smart Path Hunter tự mò đường dẫn gốc, kết hợp <b className="text-foreground/80">UserAssist</b> (ngày mở cuối), diệt sạch 9 tầng tàn dư kèm sao lưu <code className="font-mono text-xs">.REG</code>.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-1.5">
            <Button variant="secondary" size="sm" icon={<Crosshair size={15} weight="bold" />} onClick={() => traceCustom("file")}>
              Trỏ .EXE / .LNK
            </Button>
            <Button variant="secondary" size="sm" icon={<FolderOpen size={15} weight="fill" />} onClick={() => traceCustom("folder")}>
              Trỏ Thư mục
            </Button>
            <Button variant="ghost" size="sm" icon={<ArrowsClockwise size={15} weight="bold" />} onClick={() => loadCatalog(hideNoise)}>
              Tải lại
            </Button>
          </div>
        </div>

        {/* SEARCH & FILTER BAR */}
        <div className="mt-3.5 flex flex-wrap items-center gap-2">
          <div className="relative min-w-[200px] flex-1">
            <MagnifyingGlass size={15} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-foreground/45" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm tên phần mềm, hãng phát hành hoặc đường dẫn..."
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

          <div className="flex flex-wrap rounded-xl border border-ink/10 p-1 text-xs">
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
                className={`h-7 cursor-pointer rounded-lg px-2.5 font-medium whitespace-nowrap transition-colors ${
                  filter === k ? "vx-pill-ok font-semibold" : "text-foreground/60 hover:text-foreground"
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
            <span className="text-xs whitespace-nowrap text-foreground/65">Ẩn SDK phụ</span>
          </Checkbox>
        </div>
      </section>

      {/* FLEX-1 SPLIT WORKSPACE: FILLS 100% REMAINING WINDOW HEIGHT CLEANLY */}
      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3.5 md:grid-cols-12">
        {/* LEFT: INSTALLED & PORTABLE APPS */}
        <div
          className={`vx-card flex min-h-0 flex-col overflow-hidden rounded-2xl md:col-span-5 ${
            mobileDetail ? "hidden md:flex" : "flex"
          }`}
        >
          <div className="flex shrink-0 items-center justify-between border-b border-ink/8 px-4 py-2.5">
            <span className="text-xs font-semibold tracking-wide text-foreground/55 uppercase">
              Danh mục ứng dụng ({filtered.length})
            </span>
            <span className="text-[11px] text-foreground/40">Bấm để truy vết 9 tầng</span>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto p-1.5">
            {loading ? (
              <div className="flex flex-col items-center justify-center gap-2 py-12 text-xs text-foreground/50">
                <CircleNotch size={22} className="animate-spin text-accent" />
                Đang tổng hợp danh mục ứng dụng & UserAssist...
              </div>
            ) : filtered.length === 0 ? (
              <div className="py-12 text-center text-sm text-foreground/50">Không có phần mềm nào khớp bộ lọc hiện tại.</div>
            ) : (
              filtered.map((a) => {
                const isSel = selectedApp?.id === a.id;
                return (
                  <div
                    key={a.id}
                    onClick={() => scanAppRemnants(a)}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 transition-colors duration-150 ${
                      isSel ? "bg-accent/14 ring-1 ring-accent/40" : "hover:bg-ink/[0.04]"
                    }`}
                  >
                    {icons[a.id] ? (
                      <img src={icons[a.id]} alt="" className="size-8 shrink-0 rounded-lg object-contain" />
                    ) : a.is_orphaned ? (
                      <span className="vx-pill-bad flex size-8 shrink-0 items-center justify-center rounded-lg">
                        <Ghost size={18} weight="fill" />
                      </span>
                    ) : a.is_portable ? (
                      <span className="vx-pill-info flex size-8 shrink-0 items-center justify-center rounded-lg">
                        <Package size={18} weight="fill" />
                      </span>
                    ) : (
                      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-ink/[0.06] text-foreground/50">
                        <AppWindow size={18} weight="fill" />
                      </span>
                    )}

                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <span className="truncate text-[13.5px] font-semibold text-foreground">{a.name}</span>
                        {a.is_protected && (
                          <span className="vx-pill-warn inline-flex shrink-0 items-center gap-0.5 rounded px-1.5 py-px text-[10px] font-bold">
                            <LockSimple size={9} weight="fill" /> LÕI
                          </span>
                        )}
                        {a.is_orphaned && (
                          <span className="vx-pill-bad shrink-0 rounded px-1.5 py-px text-[10px] font-bold">MỒ CÔI</span>
                        )}
                        {a.is_portable && (
                          <span className="vx-pill-info shrink-0 rounded px-1.5 py-px text-[10px] font-bold">PORTABLE</span>
                        )}
                      </div>
                      <div className="mt-0.5 truncate text-[11.5px] text-foreground/50">
                        {formatLastUsed(a.last_used)} · {a.publisher}
                      </div>
                      <div className="truncate font-mono text-[11px] text-foreground/40">{a.install_dir}</div>
                    </div>

                    <span
                      className="shrink-0 text-right text-xs font-semibold text-foreground/70 tabular-nums"
                      title={
                        a.size_estimated
                          ? "Dung lượng ước tính từ Windows Installer — bấm vào để đo chính xác 9 tầng trên ổ cứng"
                          : a.size > 0
                            ? "Dung lượng vật lý thực chiếm trên ổ cứng"
                            : a.is_orphaned
                              ? "Thư mục gốc đã mất — bấm vào để quét tàn dư còn sót"
                              : ""
                      }
                    >
                      {a.size > 0 ? `${a.size_estimated ? "~" : ""}${fmtBytes(a.size)}` : a.is_orphaned ? "Chỉ tàn dư" : "—"}
                    </span>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* RIGHT: 9-SCOPE REMNANT INSPECTOR (DEDICATED HEADER + SCROLLABLE BODY + PINNED ACTION FOOTER) */}
        <div
          className={`vx-card flex min-h-0 flex-col overflow-hidden rounded-2xl md:col-span-7 ${
            mobileDetail ? "flex" : "hidden md:flex"
          }`}
        >
          {/* INSPECTOR TOP HEADER (CLEAN APP SUMMARY — KHÔNG NHỒI NÚT GÂY TRÀN!) */}
          <div className="flex shrink-0 items-center gap-2.5 border-b border-ink/8 px-4 py-2.5">
            {mobileDetail && (
              <button
                type="button"
                onClick={() => setMobileDetail(false)}
                className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg border border-ink/10 text-foreground/70 hover:bg-ink/[0.06] md:hidden"
              >
                <ArrowLeft size={15} weight="bold" />
              </button>
            )}
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="truncate text-[13.5px] font-semibold text-foreground">
                  {selectedApp ? selectedApp.name : "Bảng truy vết 9 tầng dấu vết"}
                </span>
                {selectedApp?.version && (
                  <span className="vx-pill-muted shrink-0 rounded px-1.5 py-px font-mono text-[10.5px]">
                    v{selectedApp.version}
                  </span>
                )}
              </div>
              {selectedApp && (
                <div className="truncate font-mono text-[11px] text-foreground/45" title={selectedApp.install_dir}>
                  {selectedApp.install_dir}
                </div>
              )}
            </div>
            {canOpenInstallDir && selectedApp && (
              <Button
                variant="ghost"
                size="sm"
                icon={<FolderOpen size={14} weight="fill" />}
                onClick={() => api.open_path(selectedApp.install_dir, false)}
              >
                Mở thư mục
              </Button>
            )}
          </div>

          {bannerMsg && (
            <div className="shrink-0 border-b border-ink/6 bg-ink/[0.03] px-4 py-2 text-xs text-foreground/80">
              {bannerMsg}
            </div>
          )}

          {/* REMNANTS SELECT-ALL MINI BAR */}
          {selectedApp && !remBusy && remnants.length > 0 && (
            <div className="flex shrink-0 items-center justify-between border-b border-ink/6 px-4 py-2 text-xs">
              <Checkbox
                checked={allRemChecked}
                mixed={checkedRemnants.length > 0 && !allRemChecked}
                onChange={(v) => setRemnants((prev) => prev.map((x) => ({ ...x, selected: v })))}
              >
                <span className="font-medium text-foreground/75">
                  Chọn tất cả ({checkedRemnants.length}/{remnants.length} dấu vết)
                </span>
              </Checkbox>
              <span className="font-semibold text-accent tabular-nums">{fmtBytes(checkedBytes)}</span>
            </div>
          )}

          {/* MIDDLE SCROLLABLE REMNANT LIST */}
          <div className="min-h-0 flex-1 overflow-y-auto p-2">
            {!selectedApp ? (
              <div className="flex h-full flex-col items-center justify-center gap-2.5 px-6 py-10 text-center text-sm text-foreground/50">
                <Crosshair size={30} className="text-accent/70" />
                <div className="max-w-sm">
                  Chọn một phần mềm bên trái (hoặc bấm <b>Trỏ .EXE / Thư mục</b>) để tự mò toàn bộ 9 tầng tệp, Shortcut, Service & Registry liên quan.
                </div>
              </div>
            ) : remBusy ? (
              <div className="flex h-full flex-col items-center justify-center gap-2.5 py-10 text-xs text-foreground/60">
                <CircleNotch size={24} className="animate-spin text-accent" />
                Đang truy vết 9 tầng dấu vết trên ổ cứng & Registry...
              </div>
            ) : remnants.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center gap-2 px-6 py-10 text-center text-sm text-foreground/55">
                {selectedApp.is_protected ? (
                  <>
                    <LockSimple size={28} weight="fill" className="vx-text-warn" />
                    <span>Thành phần cốt lõi đã được Khiên 8 lớp khóa cứng bảo vệ tuyệt đối.</span>
                  </>
                ) : (
                  <span>Không tìm thấy tàn dư nào còn sót lại.</span>
                )}
              </div>
            ) : (
              <div className="flex flex-col gap-1">
                {remnants.map((r) => (
                  <div key={r.id} className="flex items-start gap-3 rounded-xl px-3 py-2 transition-colors hover:bg-ink/[0.04]">
                    <Checkbox
                      checked={r.selected}
                      onChange={(v) => setRemnants((prev) => prev.map((x) => (x.id === r.id ? { ...x, selected: v } : x)))}
                      className="mt-0.5"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="vx-pill-info rounded px-1.5 py-px text-[11px] font-semibold">{r.scope}</span>
                        <span className="vx-pill-ok rounded px-1.5 py-px text-[10.5px] font-semibold">{r.confidence}</span>
                        <span className="ml-auto text-xs font-semibold text-foreground/80 tabular-nums">{r.size_text}</span>
                      </div>
                      <div className="mt-1 truncate font-mono text-[11.5px] text-foreground/65" title={r.display_path}>
                        {r.display_path}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* DEDICATED PINNED ACTION FOOTER — ZERO CLIPPING AT ANY WINDOW SIZE */}
          {selectedApp && !selectedApp.is_protected && (
            <div className="flex shrink-0 flex-wrap items-center justify-between gap-2.5 border-t border-ink/8 bg-surface/90 px-4 py-3">
              <div className="text-xs text-foreground/55 tabular-nums">
                Tự sao lưu <code className="font-mono">.REG</code> trước khi xóa
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button variant="amber" size="sm" loading={remBusy} icon={<RocketLaunch size={14} weight="fill" />} onClick={runFullUninstall}>
                  Gỡ gốc + Quét sót
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  disabled={!checkedRemnants.length || remBusy}
                  icon={<Trash size={14} weight="fill" />}
                  onClick={wipeCheckedRemnants}
                >
                  Diệt ({checkedRemnants.length}){checkedBytes > 0 ? ` · ${fmtBytes(checkedBytes)}` : ""}
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
