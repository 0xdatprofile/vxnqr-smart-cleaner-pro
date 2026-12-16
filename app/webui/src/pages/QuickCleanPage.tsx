import { useEffect, useMemo, useState } from "react";
import {
  ArrowsClockwise,
  Broom,
  CaretDown,
  CheckCircle,
  CircleNotch,
  Cube,
  Eye,
  File,
  Folder,
  FolderOpen,
  MagnifyingGlass,
  Scales,
  ShieldCheck,
  Sparkle,
  Stop,
  Warning,
  X,
} from "@phosphor-icons/react";
import {
  api,
  fmtBytes,
  fmtExactBytes,
  fmtNum,
  GROUP_COLORS,
  onVxEvent,
  type CleanSummary,
  type QuickCat,
  type QuickCategoryDetail,
  type QuickDetailItem,
} from "../api";
import BigNum from "../components/BigNum";
import Button from "../components/Button";
import Checkbox from "../components/Checkbox";
import { askConfirm } from "../components/ConfirmModal";
import GroupCard from "../components/GroupCard";

function fmtDateShort(ts?: number): string {
  if (!ts || ts <= 0) return "";
  const d = new Date(ts * 1000);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const yyyy = d.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}

export default function QuickCleanPage({ dockerVhdx }: { dockerVhdx: boolean }) {
  const [cats, setCats] = useState<QuickCat[]>([]);
  const [sel, setSel] = useState<Set<string>>(new Set());
  // Bỏ chọn lẻ từng tệp bên trong hộp thoại Chi tiết: { [catId]: { [filePath]: fileBytes } }
  const [excludedByCat, setExcludedByCat] = useState<Record<string, Record<string, number>>>({});
  const [mode, setMode] = useState<"idle" | "scan" | "clean">("idle");
  const [status, setStatus] = useState("");
  const [ratio, setRatio] = useState(0);
  const [result, setResult] = useState<CleanSummary | null>(null);
  const [showCleanGroups, setShowCleanGroups] = useState(false);

  // Hộp thoại soi chi tiết từng tệp & thư mục nguồn
  const [detailCat, setDetailCat] = useState<QuickCat | null>(null);
  const [detailData, setDetailData] = useState<QuickCategoryDetail | null>(null);
  const [detailTab, setDetailTab] = useState<"files" | "folders">("files");
  const [detailQuery, setDetailQuery] = useState("");
  const [loadingDetail, setLoadingDetail] = useState(false);

  const pickDefaults = (list: QuickCat[]) => new Set(list.filter((c) => c.def).map((c) => c.id));

  const runScan = async (keepResult = false) => {
    if (!keepResult) setResult(null);
    setExcludedByCat({});
    setMode("scan");
    setStatus("Đang đo chuẩn byte vật lý trên ổ cho 18 danh mục (Khiên 8 lớp BẬT)...");
    setCats((cs) => cs.map((c) => ({ ...c, done: false })));
    const stopped = await api.quick_scan();
    setMode("idle");
    setStatus(stopped ? "Đã dừng quét." : "");
  };

  useEffect(() => {
    const off = onVxEvent((e) => {
      if (e.t === "q_cat") setCats((cs) => cs.map((c) => (c.id === e.cat.id ? e.cat : c)));
      else if (e.t === "q_status") setStatus(e.text);
      else if (e.t === "q_prog") {
        setRatio(e.ratio);
        setStatus(e.text);
      }
    });
    api.quick_rules().then((list) => {
      setCats(list);
      setSel(pickDefaults(list));
      runScan();
    });
    return off;
  }, []);

  useEffect(() => {
    if (!detailCat) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setDetailCat(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [detailCat]);

  const openDetails = async (c: QuickCat) => {
    if (!c.items && c.size === 0) return;
    setDetailCat(c);
    setDetailData(null);
    setDetailQuery("");
    setDetailTab("files");
    setLoadingDetail(true);
    const d = await api.quick_detail(c.id);
    setDetailData(d);
    setLoadingDetail(false);
  };

  const getExcludedBytes = (catId: string): number => {
    const m = excludedByCat[catId];
    if (!m) return 0;
    return Object.values(m).reduce((s, b) => s + b, 0);
  };

  const getExcludedCount = (catId: string): number => {
    const m = excludedByCat[catId];
    return m ? Object.keys(m).length : 0;
  };

  const effectiveCatSize = (c: QuickCat): number => Math.max(0, c.size - getExcludedBytes(c.id));

  const toggleIds = (ids: string[], on: boolean) => {
    setSel((prev) => {
      const next = new Set(prev);
      for (const id of ids) {
        if (on) next.add(id);
        else next.delete(id);
      }
      return next;
    });
    if (on) {
      // Khi tích lại nguyên danh mục thì bỏ danh sách giữ lẻ trước đó
      setExcludedByCat((prev) => {
        const next = { ...prev };
        for (const id of ids) delete next[id];
        return next;
      });
    }
  };

  const toggleDetailFile = (cat: QuickCat, item: QuickDetailItem, checked: boolean) => {
    const k = item.key || item.path;
    setExcludedByCat((prev) => {
      const cur = { ...(prev[cat.id] || {}) };
      if (checked) delete cur[k];
      else cur[k] = item.size;
      return { ...prev, [cat.id]: cur };
    });
    if (checked && !sel.has(cat.id)) {
      setSel((prev) => new Set(prev).add(cat.id));
    }
  };

  const nonEmptyCats = useMemo(() => cats.filter((c) => c.size > 0 || c.count > 0), [cats]);
  const chosen = useMemo(() => nonEmptyCats.filter((c) => sel.has(c.id) && effectiveCatSize(c) > 0), [nonEmptyCats, sel, excludedByCat]);
  const foundBytes = useMemo(() => cats.reduce((s, c) => s + c.size, 0), [cats]);
  const totalPhantom = useMemo(() => cats.reduce((s, c) => s + (c.phantom_bytes || 0), 0), [cats]);
  const foundCount = useMemo(() => cats.reduce((s, c) => s + c.count, 0), [cats]);
  const totalShield = useMemo(() => cats.reduce((s, c) => s + c.shield, 0), [cats]);
  const selSize = useMemo(() => chosen.reduce((s, c) => s + effectiveCatSize(c), 0), [chosen, excludedByCat]);
  const totalExcludedFiles = useMemo(
    () => chosen.reduce((s, c) => s + getExcludedCount(c.id), 0),
    [chosen, excludedByCat]
  );
  const allOn = nonEmptyCats.length > 0 && nonEmptyCats.every((c) => sel.has(c.id) && getExcludedCount(c.id) === 0);

  const { activeGroups, cleanGroups } = useMemo(() => {
    const m = new Map<string, QuickCat[]>();
    for (const c of cats) m.set(c.group, [...(m.get(c.group) ?? []), c]);
    const entries = [...m.entries()].map(([group, items]) => ({
      group,
      items: [...items].sort((a, b) => b.size - a.size),
      totalSize: items.reduce((s, c) => s + c.size, 0),
      totalCount: items.reduce((s, c) => s + c.count, 0),
      pending: items.some((c) => !c.done),
    }));
    const active = entries
      .filter((g) => g.totalSize > 0 || g.totalCount > 0 || (mode === "scan" && g.pending))
      .sort((a, b) => b.totalSize - a.totalSize);
    const clean = entries.filter((g) => g.totalSize === 0 && g.totalCount === 0 && !(mode === "scan" && g.pending));
    return { activeGroups: active, cleanGroups: clean };
  }, [cats, mode]);

  const runClean = async () => {
    const allExcludedPaths = chosen.flatMap((c) => Object.keys(excludedByCat[c.id] || {}));
    const ok = await askConfirm({
      title: `Dọn sạch thực tế ${fmtBytes(selSize)} trên ổ cứng?`,
      danger: true,
      okLabel: "Bắt đầu dọn dẹp",
      body: (
        <div className="flex flex-col gap-3 text-sm">
          <div className="vx-pill-ok flex items-center gap-2 rounded-xl px-3 py-2 text-[13px] font-medium">
            <ShieldCheck size={17} weight="fill" className="shrink-0" />
            Đo chuẩn 100% byte vật lý thực chiếm trên ổ · Khóa cứng tệp .md, AI/IDE, Cookie, DB-WAL & trình duyệt đang mở.
          </div>
          {allExcludedPaths.length > 0 && (
            <div className="vx-pill-info rounded-xl px-3 py-2 text-xs font-medium">
              Sẽ giữ lại an toàn <b>{allExcludedPaths.length}</b> mục bạn đã chủ động bỏ tích trong bảng Chi tiết.
            </div>
          )}
          <ul className="flex flex-col gap-2">
            {chosen.map((c) => {
              const eff = effectiveCatSize(c);
              const kept = getExcludedCount(c.id);
              return (
                <li key={c.id} className="flex items-center gap-2.5">
                  <span className="size-2 shrink-0 rounded-full" style={{ background: GROUP_COLORS[c.group] ?? "var(--accent)" }} />
                  <span className="flex-1 truncate text-foreground/85">
                    {c.name}
                    {kept > 0 && <span className="ml-1.5 text-xs text-accent-cyan">(giữ lại {kept} mục)</span>}
                  </span>
                  <span className="font-semibold text-foreground tabular-nums">{fmtBytes(eff)}</span>
                </li>
              );
            })}
          </ul>
        </div>
      ),
    });
    if (!ok) return;
    setMode("clean");
    setRatio(0);
    setStatus("Đang dọn dẹp & đối soát dung lượng trống thực tế trên ổ cứng...");
    const summary = await api.quick_clean(
      chosen.map((c) => c.id),
      allExcludedPaths
    );
    setResult(summary);
    await runScan(true);
  };

  const runDockerCompact = async () => {
    const ok = await askConfirm({
      title: "Thu nhỏ ổ ảo Docker (docker_data.vhdx)?",
      okLabel: "Thu nhỏ ngay",
      body: <p className="text-sm text-foreground/70">Docker Desktop và WSL2 sẽ tạm tắt trong 1–2 phút để DiskPart thu hồi dung lượng trống về ổ C:.</p>,
    });
    if (!ok) return;
    setStatus("Đang thu nhỏ ổ ảo Docker VHDX...");
    const res = await api.docker_compact();
    setStatus(res.msg);
  };

  const busy = mode !== "idle";

  const filteredModalFiles = useMemo(() => {
    if (!detailData) return [];
    const q = detailQuery.trim().toLowerCase();
    if (!q) return detailData.files;
    return detailData.files.filter(
      (f) =>
        f.name.toLowerCase().includes(q) ||
        f.path.toLowerCase().includes(q) ||
        (f.source || "").toLowerCase().includes(q)
    );
  }, [detailData, detailQuery]);

  const filteredModalFolders = useMemo(() => {
    if (!detailData) return [];
    const q = detailQuery.trim().toLowerCase();
    if (!q) return detailData.folders;
    return detailData.folders.filter((f) => f.label.toLowerCase().includes(q) || f.path.toLowerCase().includes(q));
  }, [detailData, detailQuery]);

  const renderGroupCard = (g: (typeof activeGroups)[number], gi: number, expandDefault = false) => {
    const nonEmptyItems = g.items.filter((c) => c.size > 0 || c.count > 0);
    const onItems = nonEmptyItems.filter((c) => sel.has(c.id) && effectiveCatSize(c) > 0);
    const onSize = onItems.reduce((s, c) => s + effectiveCatSize(c), 0);
    const groupBusy = mode === "scan" && g.pending;
    const isEmptyGroup = !groupBusy && g.totalSize === 0 && g.totalCount === 0;

    return (
      <GroupCard
        key={g.group}
        group={g.group}
        index={gi}
        defaultOpen={expandDefault}
        check={
          isEmptyGroup
            ? undefined
            : {
                checked: nonEmptyItems.length > 0 && onItems.length === nonEmptyItems.length && onSize === g.totalSize,
                mixed: onSize > 0 && onSize < g.totalSize,
                onChange: (v) => toggleIds(nonEmptyItems.map((c) => c.id), v),
              }
        }
        right={
          groupBusy ? (
            <CircleNotch size={16} className="animate-spin text-foreground/45" />
          ) : isEmptyGroup ? (
            <span className="vx-pill-ok rounded-full px-2.5 py-0.5 text-[11px] font-semibold">Đã sạch</span>
          ) : onSize > 0 ? (
            <>
              {onSize < g.totalSize && <span className="text-xs text-foreground/45">/ {fmtBytes(g.totalSize)}</span>}
              <span className="font-semibold text-foreground" title={fmtExactBytes(onSize)}>
                {fmtBytes(onSize)}
              </span>
            </>
          ) : (
            <span className="text-foreground/65" title={fmtExactBytes(g.totalSize)}>
              {fmtBytes(g.totalSize)}
            </span>
          )
        }
      >
        {g.items.map((c) => {
          const empty = c.done && c.size === 0 && c.count === 0;
          const keptCnt = getExcludedCount(c.id);
          const effSz = effectiveCatSize(c);
          const isChecked = sel.has(c.id) && effSz > 0;
          return (
            <div
              key={c.id}
              className="group flex items-center gap-3 rounded-xl py-2 pr-2 pl-10 transition-colors duration-150 hover:bg-ink/[0.04]"
            >
              {empty ? (
                <span className="flex w-5 shrink-0 justify-center text-ok/75">
                  <CheckCircle size={16} weight="fill" />
                </span>
              ) : (
                <Checkbox
                  checked={isChecked && keptCnt === 0}
                  mixed={isChecked && keptCnt > 0}
                  onChange={(v) => toggleIds([c.id], v)}
                />
              )}
              <div
                onClick={() => (c.items > 0 ? openDetails(c) : !empty && toggleIds([c.id], !isChecked))}
                className={`min-w-0 flex-1 ${c.items > 0 || !empty ? "cursor-pointer" : ""}`}
              >
                <div className={`truncate text-[13.5px] font-medium ${empty ? "text-foreground/45" : "text-foreground/95"}`}>
                  {c.name}
                </div>
                <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11.5px] text-foreground/50">
                  {c.description && <span className="truncate">{c.description}</span>}
                  {c.phantom_bytes >= 1024 ** 2 && (
                    <span className="vx-text-info font-medium">
                      · Đã trừ {fmtBytes(c.phantom_bytes)} ảo (danh nghĩa {fmtBytes(c.logical_size)})
                    </span>
                  )}
                  {keptCnt > 0 && isChecked && (
                    <span className="vx-text-ok font-medium">· Giữ lại {keptCnt} tệp đã bỏ tích</span>
                  )}
                </div>
              </div>
              {c.shield > 0 && (
                <span
                  title={`Khiên 8 lớp đã khóa bảo vệ ${c.shield} mục nhạy cảm`}
                  className="vx-pill-warn shrink-0 rounded-md px-2 py-0.5 text-[11px] font-semibold tabular-nums"
                >
                  Khiên {c.shield}
                </span>
              )}
              {c.error && (
                <span title={c.error}>
                  <Warning size={17} weight="fill" className="text-warn" />
                </span>
              )}
              <div className="flex shrink-0 items-baseline justify-end gap-2 tabular-nums">
                {!c.done && mode === "scan" ? (
                  <CircleNotch size={15} className="animate-spin text-foreground/45" />
                ) : empty ? (
                  <span className="text-xs text-foreground/35">0 B</span>
                ) : (
                  <>
                    {c.count > 0 && <span className="text-xs text-foreground/45">{fmtNum(c.count)} tệp</span>}
                    <span
                      className="min-w-[72px] text-right font-semibold text-foreground"
                      title={`Thực chiếm trên ổ: ${fmtExactBytes(isChecked ? effSz : c.size)}`}
                    >
                      {fmtBytes(isChecked ? effSz : c.size)}
                    </span>
                  </>
                )}
              </div>
              {c.items > 0 ? (
                <button
                  type="button"
                  onClick={() => openDetails(c)}
                  title="Soi GB từng tệp & chọn lọc giữ/xóa lẻ"
                  className="flex h-7 shrink-0 cursor-pointer items-center gap-1 rounded-lg border border-ink/10 bg-surface/60 px-2.5 text-[11.5px] font-medium text-foreground/75 transition-colors hover:border-accent/50 hover:text-foreground"
                >
                  <Eye size={13} weight="bold" />
                  Soi tệp
                </button>
              ) : (
                <span className="w-[74px] shrink-0" />
              )}
            </div>
          );
        })}
      </GroupCard>
    );
  };

  return (
    <div className="vx-page flex flex-col gap-5">
      {/* HERO CARD */}
      <section className="vx-card vx-card-pad vx-rise rounded-3xl">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0 flex-1">
            <BigNum
              label={
                mode === "scan"
                  ? "Đang đo byte vật lý trên ổ"
                  : mode === "clean"
                    ? "Đang dọn & đối soát ổ cứng"
                    : "Dung lượng thực tế sẽ giải phóng"
              }
              bytes={mode === "scan" ? foundBytes : selSize}
              accent={mode === "idle" && selSize > 0}
            />
            <div className="mt-3 flex flex-wrap items-center gap-2 text-[13px] text-foreground/60 tabular-nums">
              <span className="whitespace-nowrap">
                Thực chiếm <b className="text-foreground" title={fmtExactBytes(foundBytes)}>{fmtBytes(foundBytes)}</b> · {fmtNum(foundCount)} tệp
              </span>
              <span className="vx-pill-ok inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                <Scales size={13} weight="fill" />
                Chuẩn byte vật lý (0% GB ảo)
              </span>
              {totalPhantom >= 1024 ** 2 && (
                <span
                  title="Đã tự động loại trừ lỗ rỗng của tệp Sparse, tệp nén WOF & tệp Hardlink dùng chung để không bao giờ báo khống GB!"
                  className="vx-pill-info inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap"
                >
                  Đã trừ {fmtBytes(totalPhantom)} ảo (Sparse / Hardlink)
                </span>
              )}
              {totalShield > 0 && (
                <span className="vx-pill-warn inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                  <ShieldCheck size={13} weight="fill" />
                  Khiên chặn {fmtNum(totalShield)} mục nhạy cảm
                </span>
              )}
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2.5">
            {busy ? (
              <Button variant="secondary" icon={<Stop size={17} weight="fill" />} onClick={() => api.quick_cancel()}>
                Dừng
              </Button>
            ) : (
              <Button variant="secondary" icon={<ArrowsClockwise size={17} weight="bold" />} onClick={() => runScan()}>
                Quét lại
              </Button>
            )}
            <Button icon={<Broom size={18} weight="fill" />} disabled={busy || !selSize} onClick={runClean}>
              Dọn {selSize > 0 ? fmtBytes(selSize) : "dẹp"}
            </Button>
          </div>
        </div>

        {/* SEGMENTED CATEGORY BAR */}
        <div className="mt-6 flex h-2.5 gap-[3px] overflow-hidden rounded-full bg-ink/[0.07]">
          {mode === "clean" ? (
            <div
              className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan transition-[width] duration-300"
              style={{ width: `${Math.max(4, ratio * 100)}%` }}
            />
          ) : (
            foundBytes > 0 &&
            cats
              .filter((c) => c.size > 0)
              .map((c) => (
                <div
                  key={c.id}
                  title={`${c.name}: ${fmtBytes(c.size)} thực chiếm`}
                  className="h-full rounded-full transition-opacity duration-300"
                  style={{
                    width: `${(c.size / foundBytes) * 100}%`,
                    minWidth: 4,
                    background: GROUP_COLORS[c.group] ?? "var(--accent)",
                    opacity: sel.has(c.id) && effectiveCatSize(c) > 0 ? 1 : 0.2,
                  }}
                />
              ))
          )}
        </div>

        {/* LIVE STATUS & REAL OS DISK FREE VERIFICATION */}
        {(busy || result || status) && (
          <div className="mt-3.5 flex min-h-5 items-center gap-2 text-[13.5px] text-foreground/65">
            {busy ? (
              <>
                <CircleNotch size={15} className="shrink-0 animate-spin text-accent" />
                <span className="truncate">{status}</span>
              </>
            ) : result ? (
              <>
                <CheckCircle size={17} weight="fill" className="shrink-0 text-ok" />
                <span className="truncate text-foreground/90">
                  Đã dọn thực tế <b>{fmtBytes(result.freed_bytes)}</b> ({fmtNum(result.deleted_files)} tệp)
                  {result.disk_free_after ? ` · Ổ C: trống thực tế ${fmtBytes(result.disk_free_after)}` : ""}
                  {result.kept_by_user ? ` · giữ lại ${fmtNum(result.kept_by_user)} tệp bạn chọn` : ""}
                  {result.skipped_files > 0 && ` · bỏ qua ${fmtNum(result.skipped_files)} mục đang mở`}
                </span>
              </>
            ) : (
              <span className="truncate">{status}</span>
            )}
          </div>
        )}
      </section>

      {/* TOOLBAR */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-1">
        <div className="flex items-center gap-3">
          <Checkbox
            checked={allOn}
            mixed={selSize > 0 && !allOn}
            disabled={!nonEmptyCats.length}
            onChange={(v) => {
              setExcludedByCat({});
              setSel(v ? new Set(nonEmptyCats.map((c) => c.id)) : new Set());
            }}
          >
            <span className="text-[13.5px] font-medium text-foreground/85">
              Chọn tất cả danh mục có rác ({nonEmptyCats.length})
            </span>
          </Checkbox>
          {totalExcludedFiles > 0 && (
            <span className="vx-pill-info rounded-full px-2.5 py-0.5 text-xs font-medium">
              Đang giữ lại {totalExcludedFiles} tệp lẻ
            </span>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          {dockerVhdx && (
            <Button variant="ghost" size="sm" icon={<Cube size={15} weight="fill" />} onClick={runDockerCompact}>
              Thu nhỏ Docker VHDX
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setExcludedByCat({});
              setSel(pickDefaults(cats));
            }}
          >
            Mặc định an toàn
          </Button>
        </div>
      </div>

      {/* ACTIVE GROUPS WITH JUNK */}
      <div className="flex flex-col gap-3 pb-4">
        {activeGroups.length === 0 && !busy ? (
          <div className="vx-card flex items-center gap-3 rounded-2xl px-5 py-5 text-sm text-foreground/75">
            <Sparkle size={22} weight="fill" className="shrink-0 text-ok" />
            Máy tính của bạn đang rất sạch! Không phát hiện tệp rác an toàn nào cần dọn.
          </div>
        ) : (
          activeGroups.map((g, gi) => renderGroupCard(g, gi, gi === 0 && mode === "idle" && g.totalSize > 0))
        )}

        {/* COLLAPSIBLE CLEAN 0 B GROUPS */}
        {cleanGroups.length > 0 && (
          <div className="mt-1">
            <button
              type="button"
              onClick={() => setShowCleanGroups((v) => !v)}
              className="flex cursor-pointer items-center gap-2 rounded-xl px-2 py-1.5 text-xs font-medium text-foreground/50 transition-colors hover:bg-ink/[0.04] hover:text-foreground/80"
            >
              <CheckCircle size={15} weight="fill" className="text-ok" />
              <span>Đã sạch hoàn toàn ({cleanGroups.length} nhóm · 0 B)</span>
              <CaretDown size={13} weight="bold" className={`transition-transform duration-150 ${showCleanGroups ? "rotate-180" : ""}`} />
            </button>
            {showCleanGroups && (
              <div className="mt-2 flex flex-col gap-2.5">
                {cleanGroups.map((g, gi) => renderGroupCard(g, gi, false))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* UPGRADED PER-FILE & PER-FOLDER TRANSPARENCY INSPECTOR MODAL */}
      {detailCat && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--overlay)] p-4 backdrop-blur-sm sm:p-6"
          onClick={() => setDetailCat(null)}
        >
          <div
            className="vx-pop flex max-h-[84vh] w-full max-w-3xl flex-col rounded-3xl border border-ink/12 bg-surface p-5 shadow-[var(--shadow-modal)] sm:p-6"
            onClick={(e) => e.stopPropagation()}
          >
            {/* MODAL HEADER */}
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <h3 className="truncate text-[16.5px] font-semibold text-foreground">{detailCat.name}</h3>
                <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-foreground/60 tabular-nums">
                  <span>
                    Tổng thực chiếm: <b className="text-foreground" title={fmtExactBytes(detailCat.size)}>{fmtBytes(detailCat.size)}</b> · {fmtNum(detailCat.count)} tệp
                  </span>
                  {getExcludedCount(detailCat.id) > 0 && (
                    <span className="vx-pill-ok rounded-full px-2 py-0.5 font-semibold">
                      Đã chọn dọn {fmtBytes(effectiveCatSize(detailCat))} (giữ lại {getExcludedCount(detailCat.id)} mục)
                    </span>
                  )}
                  {detailCat.phantom_bytes >= 1024 ** 2 && (
                    <span className="vx-pill-info rounded-full px-2 py-0.5 font-semibold">
                      Đã khử {fmtBytes(detailCat.phantom_bytes)} ảo (danh nghĩa {fmtBytes(detailCat.logical_size)})
                    </span>
                  )}
                </div>
              </div>
              <button
                type="button"
                onClick={() => setDetailCat(null)}
                className="flex size-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/55 hover:bg-ink/8 hover:text-foreground"
              >
                <X size={18} />
              </button>
            </div>

            {/* MODAL TOOLBAR: TABS + SEARCH + SELECT ALL */}
            <div className="mt-4 flex flex-wrap items-center gap-2.5">
              <div className="flex rounded-xl border border-ink/10 p-1 text-xs">
                <button
                  type="button"
                  onClick={() => setDetailTab("files")}
                  className={`h-7 cursor-pointer rounded-lg px-3 font-medium transition-colors ${
                    detailTab === "files" ? "vx-pill-ok font-semibold" : "text-foreground/60 hover:text-foreground"
                  }`}
                >
                  Từng tệp lớn nhất {detailData ? `(${detailData.files.length})` : ""}
                </button>
                <button
                  type="button"
                  onClick={() => setDetailTab("folders")}
                  className={`h-7 cursor-pointer rounded-lg px-3 font-medium transition-colors ${
                    detailTab === "folders" ? "vx-pill-ok font-semibold" : "text-foreground/60 hover:text-foreground"
                  }`}
                >
                  Theo thư mục nguồn {detailData ? `(${detailData.folders.length} · khớp 100%)` : ""}
                </button>
              </div>

              <div className="relative min-w-[180px] flex-1">
                <MagnifyingGlass size={14} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-foreground/45" />
                <input
                  value={detailQuery}
                  onChange={(e) => setDetailQuery(e.target.value)}
                  placeholder="Tìm tên tệp, đuôi .bin/.tmp/.log hoặc thư mục..."
                  className="h-8 w-full rounded-xl border border-ink/10 bg-background/80 pr-7 pl-8 text-xs text-foreground outline-none focus:border-accent"
                />
                {detailQuery && (
                  <button
                    type="button"
                    onClick={() => setDetailQuery("")}
                    className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer text-foreground/45 hover:text-foreground"
                  >
                    <X size={12} />
                  </button>
                )}
              </div>

              {detailTab === "files" && detailData && detailData.files.length > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    const hasExcl = getExcludedCount(detailCat.id) > 0;
                    if (hasExcl) {
                      setExcludedByCat((prev) => {
                        const next = { ...prev };
                        delete next[detailCat.id];
                        return next;
                      });
                    } else {
                      const allMap = Object.fromEntries(detailData.files.map((f) => [f.key || f.path, f.size]));
                      setExcludedByCat((prev) => ({ ...prev, [detailCat.id]: allMap }));
                    }
                  }}
                >
                  {getExcludedCount(detailCat.id) > 0 ? "Chọn lại tất cả" : "Bỏ tích trang này"}
                </Button>
              )}
            </div>

            {/* RECONCILIATION BANNER — EXPLAINS EXACTLY HOW BYTES SUM UP */}
            {detailData && (
              <div className="mt-2.5 rounded-xl border border-ink/8 bg-ink/[0.03] px-3.5 py-2 text-xs text-foreground/65 tabular-nums">
                {detailTab === "files" ? (
                  detailData.total_items > detailData.files.length ? (
                    <>
                      Đang hiển thị <b>{fmtNum(detailData.files.length)}</b> / {fmtNum(detailData.total_items)} tệp lớn nhất — chiếm{" "}
                      <b className="text-foreground">{fmtBytes(detailData.shown_size)}</b> trên tổng{" "}
                      <b className="text-foreground">{fmtBytes(detailData.total_size)}</b>. Bỏ tích tệp bất kỳ để giữ lại, hoặc bấm tab{" "}
                      <b>Theo thư mục nguồn</b> để xem gom đủ 100% toàn bộ tệp.
                    </>
                  ) : (
                    <>
                      Hiển thị đầy đủ 100% (<b>{fmtNum(detailData.files.length)}</b> mục · tổng thực chiếm{" "}
                      <b className="text-foreground">{fmtBytes(detailData.total_size)}</b>). Bạn có thể bỏ tích bất kỳ tệp nào muốn giữ lại.
                    </>
                  )
                ) : (
                  <>
                    Bảng đối soát 100% theo thư mục nguồn: cộng toàn bộ <b>{detailData.folders.length}</b> nguồn khớp chính xác{" "}
                    <b className="text-accent">{fmtBytes(detailData.total_size)}</b> ({fmtExactBytes(detailData.total_size)}).
                  </>
                )}
              </div>
            )}

            {/* MODAL LIST */}
            <div className="mt-3 min-h-0 flex-1 overflow-y-auto pr-1">
              {loadingDetail ? (
                <div className="flex flex-col items-center justify-center gap-2 py-12 text-xs text-foreground/55">
                  <CircleNotch size={22} className="animate-spin text-accent" />
                  Đang đọc bảng phân bổ dung lượng vật lý từng tệp...
                </div>
              ) : detailTab === "files" ? (
                filteredModalFiles.length === 0 ? (
                  <div className="py-10 text-center text-sm text-foreground/50">Không tìm thấy tệp nào khớp từ khóa.</div>
                ) : (
                  <div className="flex flex-col gap-1">
                    {filteredModalFiles.map((it, idx) => {
                      const itemKey = it.key || it.path;
                      const isKept = Boolean(excludedByCat[detailCat.id]?.[itemKey] !== undefined);
                      const checked = sel.has(detailCat.id) && !isKept;
                      const maxSz = filteredModalFiles[0]?.size || 1;
                      const pct = detailCat.size > 0 ? Math.min(100, (it.size / detailCat.size) * 100) : 0;
                      const barPct = maxSz > 0 ? Math.min(100, (it.size / maxSz) * 100) : 0;
                      const hasSparseDiff = Boolean(it.logical_size && it.logical_size > it.size * 1.08 && it.logical_size - it.size >= 65536);
                      const dtStr = fmtDateShort(it.mtime);

                      return (
                        <div
                          key={`${itemKey}-${idx}`}
                          className={`flex items-center gap-2.5 rounded-xl px-3 py-2 transition-colors hover:bg-ink/[0.04] ${
                            isKept ? "opacity-55" : ""
                          }`}
                        >
                          <Checkbox checked={checked} onChange={(v) => toggleDetailFile(detailCat, it, v)} />
                          {it.is_dir ? (
                            <Folder size={16} weight="fill" className="shrink-0 text-accent-cyan" />
                          ) : (
                            <File size={16} weight="fill" className="shrink-0 text-foreground/45" />
                          )}
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="truncate text-[13px] font-medium text-foreground/95" title={it.name}>
                                {it.name}
                              </span>
                              {it.is_dir && it.n > 1 && (
                                <span className="vx-pill-muted shrink-0 rounded px-1.5 py-px text-[10.5px] font-medium">
                                  {fmtNum(it.n)} tệp
                                </span>
                              )}
                              {hasSparseDiff && (
                                <span
                                  title={`Kích thước danh nghĩa ${fmtBytes(it.logical_size!)}, nhưng thực chiếm trên ổ chỉ ${fmtBytes(it.size)} (tệp Sparse/Nén)`}
                                  className="vx-pill-info shrink-0 rounded px-1.5 py-px text-[10px] font-semibold"
                                >
                                  Sparse/Nén (danh nghĩa {fmtBytes(it.logical_size!)})
                                </span>
                              )}
                              {isKept && (
                                <span className="vx-pill-warn shrink-0 rounded px-1.5 py-px text-[10px] font-bold">
                                  GIỮ LẠI
                                </span>
                              )}
                            </div>
                            <div className="mt-0.5 truncate font-mono text-[11px] text-foreground/45" title={it.path}>
                              {it.source ? `${it.source} · ` : ""}
                              {dtStr ? `${dtStr} · ` : ""}
                              {it.path}
                            </div>
                          </div>

                          <div className="hidden h-1.5 w-16 shrink-0 overflow-hidden rounded-full bg-ink/[0.07] sm:block">
                            <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan" style={{ width: `${barPct}%` }} />
                          </div>

                          <div className="w-24 shrink-0 text-right tabular-nums" title={fmtExactBytes(it.size)}>
                            <div className="text-[13px] font-semibold text-foreground">{fmtBytes(it.size)}</div>
                            <div className="text-[10.5px] text-foreground/45">
                              {pct < 0.1 ? "<0.1%" : pct < 10 ? `${pct.toFixed(1)}%` : `${Math.round(pct)}%`}
                            </div>
                          </div>

                          {it.openable !== false ? (
                            <button
                              type="button"
                              title="Mở vị trí thực tế trong File Explorer"
                              onClick={() => api.open_path(it.path, !it.is_dir)}
                              className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-foreground"
                            >
                              <FolderOpen size={15} weight="fill" />
                            </button>
                          ) : (
                            <span className="w-7 shrink-0" />
                          )}
                        </div>
                      );
                    })}
                  </div>
                )
              ) : (
                <div className="flex flex-col gap-1.5">
                  {filteredModalFolders.map((f, idx) => {
                    const pct = detailCat.size > 0 ? Math.min(100, (f.size / detailCat.size) * 100) : 0;
                    const hasDiff = f.logical_size > f.size * 1.08 && f.logical_size - f.size >= 1024 ** 2;
                    return (
                      <div key={`${f.label}-${idx}`} className="flex items-center gap-3 rounded-xl px-3 py-2.5 hover:bg-ink/[0.04]">
                        <Folder size={18} weight="fill" className="shrink-0 text-accent-cyan" />
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2">
                            <span className="truncate text-[13.5px] font-semibold text-foreground">{f.label}</span>
                            <span className="vx-pill-muted shrink-0 rounded px-1.5 py-px text-[10.5px] font-medium tabular-nums">
                              {fmtNum(f.files)} tệp
                            </span>
                            {hasDiff && (
                              <span className="vx-pill-info shrink-0 rounded px-1.5 py-px text-[10px] font-semibold">
                                Danh nghĩa {fmtBytes(f.logical_size)}
                              </span>
                            )}
                          </div>
                          {f.path && (
                            <div className="mt-0.5 truncate font-mono text-[11px] text-foreground/45" title={f.path}>
                              {f.path}
                            </div>
                          )}
                        </div>
                        <div className="hidden h-1.5 w-20 shrink-0 overflow-hidden rounded-full bg-ink/[0.07] sm:block">
                          <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan" style={{ width: `${pct}%` }} />
                        </div>
                        <div className="w-24 shrink-0 text-right tabular-nums" title={fmtExactBytes(f.size)}>
                          <div className="text-[13.5px] font-semibold text-foreground">{fmtBytes(f.size)}</div>
                          <div className="text-[10.5px] text-foreground/45">
                            {pct < 10 ? `${pct.toFixed(1)}%` : `${Math.round(pct)}%`}
                          </div>
                        </div>
                        {f.path ? (
                          <button
                            type="button"
                            title="Mở thư mục nguồn trong File Explorer"
                            onClick={() => api.open_path(f.path, false)}
                            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-foreground"
                          >
                            <FolderOpen size={15} weight="fill" />
                          </button>
                        ) : (
                          <span className="w-7 shrink-0" />
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
