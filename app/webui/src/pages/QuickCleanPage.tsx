import { useEffect, useMemo, useState } from "react";
import {
  ArrowsClockwise,
  Broom,
  CaretRight,
  CheckCircle,
  CircleNotch,
  Cube,
  FolderOpen,
  ShieldCheck,
  Stop,
  Warning,
  X,
} from "@phosphor-icons/react";
import { api, fmtBytes, fmtNum, GROUP_COLORS, onVxEvent, type CleanSummary, type QuickCat, type QuickDetailItem } from "../api";
import BigNum from "../components/BigNum";
import Button from "../components/Button";
import Checkbox from "../components/Checkbox";
import { askConfirm } from "../components/ConfirmModal";
import GroupCard from "../components/GroupCard";

export default function QuickCleanPage({ dockerVhdx }: { dockerVhdx: boolean }) {
  const [cats, setCats] = useState<QuickCat[]>([]);
  const [sel, setSel] = useState<Set<string>>(new Set());
  const [mode, setMode] = useState<"idle" | "scan" | "clean">("idle");
  const [status, setStatus] = useState("");
  const [ratio, setRatio] = useState(0);
  const [result, setResult] = useState<CleanSummary | null>(null);
  const [detailCat, setDetailCat] = useState<QuickCat | null>(null);
  const [detailItems, setDetailItems] = useState<QuickDetailItem[]>([]);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const pickDefaults = (list: QuickCat[]) => new Set(list.filter((c) => c.def).map((c) => c.id));

  const runScan = async (keepResult = false) => {
    if (!keepResult) setResult(null);
    setMode("scan");
    setStatus("Đang quét thông minh 16 danh mục (Khiên 8 lớp BẬT)...");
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

  const openDetails = async (c: QuickCat) => {
    setDetailCat(c);
    setDetailItems([]);
    setLoadingDetail(true);
    const items = await api.quick_items(c.id);
    setDetailItems(items);
    setLoadingDetail(false);
  };

  const toggleIds = (ids: string[], on: boolean) =>
    setSel((prev) => {
      const next = new Set(prev);
      for (const id of ids) {
        if (on) next.add(id);
        else next.delete(id);
      }
      return next;
    });

  const chosen = useMemo(() => cats.filter((c) => sel.has(c.id) && (c.size > 0 || c.count > 0)), [cats, sel]);
  const foundBytes = useMemo(() => cats.reduce((s, c) => s + c.size, 0), [cats]);
  const foundCount = useMemo(() => cats.reduce((s, c) => s + c.count, 0), [cats]);
  const totalShield = useMemo(() => cats.reduce((s, c) => s + c.shield, 0), [cats]);
  const selSize = useMemo(() => chosen.reduce((s, c) => s + c.size, 0), [chosen]);
  const allOn = cats.length > 0 && cats.every((c) => sel.has(c.id));

  const grouped = useMemo(() => {
    const m = new Map<string, QuickCat[]>();
    for (const c of cats) m.set(c.group, [...(m.get(c.group) ?? []), c]);
    return [...m.entries()];
  }, [cats]);

  const runClean = async () => {
    const ok = await askConfirm({
      title: `Dọn sạch an toàn ${fmtBytes(selSize)}?`,
      danger: true,
      okLabel: "Bắt đầu dọn dẹp",
      body: (
        <div className="flex flex-col gap-3 text-sm">
          <div className="flex items-center gap-2 rounded-xl bg-emerald-500/10 px-3 py-2 text-[13px] text-emerald-400">
            <ShieldCheck size={17} weight="fill" className="shrink-0" />
            Khiên 8 lớp đang khóa cứng 100% tệp .md, AI/IDE, Cookie, DB-WAL & trình duyệt đang mở.
          </div>
          <ul className="flex flex-col gap-2">
            {chosen.map((c) => (
              <li key={c.id} className="flex items-center gap-2.5">
                <span className="size-2 shrink-0 rounded-full" style={{ background: GROUP_COLORS[c.group] ?? "var(--accent)" }} />
                <span className="flex-1 truncate text-foreground/80">{c.name}</span>
                <span className="font-medium text-foreground tabular-nums">{fmtBytes(c.size)}</span>
              </li>
            ))}
          </ul>
        </div>
      ),
    });
    if (!ok) return;
    setMode("clean");
    setRatio(0);
    setStatus("Đang dọn dẹp các danh mục đã chọn...");
    const summary = await api.quick_clean(chosen.map((c) => c.id));
    setResult(summary);
    await runScan(true);
  };

  const runDockerCompact = async () => {
    const ok = await askConfirm({
      title: "Thu nhỏ ổ ảo Docker (docker_data.vhdx)?",
      okLabel: "Thu nhỏ ngay",
      body: <p className="text-sm text-foreground/65">Docker Desktop và WSL2 sẽ tạm tắt trong 1–2 phút để DiskPart thu hồi dung lượng trống về ổ C:.</p>,
    });
    if (!ok) return;
    setStatus("Đang thu nhỏ ổ ảo Docker VHDX...");
    const res = await api.docker_compact();
    setStatus(res.msg);
  };

  const busy = mode !== "idle";

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-5 px-8 py-7">
      {/* HERO CARD */}
      <section className="vx-card vx-rise rounded-3xl p-7">
        <div className="flex items-end justify-between gap-6">
          <div className="min-w-0">
            <BigNum
              label={mode === "scan" ? "Đang quét thông minh" : mode === "clean" ? "Đang dọn an toàn" : "Đã chọn để dọn"}
              bytes={mode === "scan" ? foundBytes : selSize}
              accent={mode === "idle" && selSize > 0}
            />
            <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13.5px] text-foreground/55 tabular-nums">
              <span>Tìm thấy <b className="text-foreground/85">{fmtBytes(foundBytes)}</b> · {fmtNum(foundCount)} mục</span>
              {totalShield > 0 && (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/12 px-2.5 py-0.5 text-xs font-medium text-amber-400">
                  <ShieldCheck size={13} weight="fill" />
                  Khiên đã chặn {fmtNum(totalShield)} mục nhạy cảm
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2.5">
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
              Dọn dẹp
            </Button>
          </div>
        </div>

        {/* SEGMENTED CATEGORY BAR */}
        <div className="mt-7 flex h-2.5 gap-[3px] overflow-hidden rounded-full bg-ink/[0.06]">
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
                  title={`${c.name}: ${fmtBytes(c.size)}`}
                  className="h-full rounded-full transition-opacity duration-300"
                  style={{
                    width: `${(c.size / foundBytes) * 100}%`,
                    minWidth: 4,
                    background: GROUP_COLORS[c.group] ?? "var(--accent)",
                    opacity: sel.has(c.id) ? 1 : 0.2,
                  }}
                />
              ))
          )}
        </div>

        {/* LIVE STATUS LINE */}
        {(busy || result || status) && (
          <div className="mt-3.5 flex h-5 items-center gap-2 text-[13.5px] text-foreground/60">
            {busy ? (
              <>
                <CircleNotch size={15} className="shrink-0 animate-spin text-accent" />
                <span className="truncate">{status}</span>
              </>
            ) : result ? (
              <>
                <CheckCircle size={17} weight="fill" className="shrink-0 text-ok" />
                <span className="truncate text-foreground/85">
                  Đã giải phóng <b>{fmtBytes(result.freed_bytes)}</b> · dọn {fmtNum(result.deleted_files)} mục
                  {result.skipped_files > 0 && ` · bỏ qua ${fmtNum(result.skipped_files)} mục đang mở/khóa`}
                </span>
              </>
            ) : (
              <span className="truncate">{status}</span>
            )}
          </div>
        )}
      </section>

      {/* TOOLBAR */}
      <div className="flex items-center justify-between px-1">
        <Checkbox checked={allOn} onChange={(v) => setSel(v ? new Set(cats.map((c) => c.id)) : new Set())}>
          <span className="text-[13.5px] font-medium text-foreground/85">Chọn tất cả danh mục</span>
        </Checkbox>
        <div className="flex items-center gap-1.5">
          {dockerVhdx && (
            <Button variant="ghost" size="sm" icon={<Cube size={15} weight="fill" />} onClick={runDockerCompact}>
              Thu nhỏ Docker VHDX
            </Button>
          )}
          <Button variant="ghost" size="sm" onClick={() => setSel(pickDefaults(cats))}>
            Mặc định an toàn
          </Button>
        </div>
      </div>

      {/* EXPANDABLE CATEGORY ACCORDIONS */}
      <div className="flex flex-col gap-3 pb-6">
        {grouped.map(([group, items], gi) => {
          const onItems = items.filter((c) => sel.has(c.id));
          const onSize = onItems.reduce((s, c) => s + c.size, 0);
          const totalSize = items.reduce((s, c) => s + c.size, 0);
          const groupBusy = mode === "scan" && items.some((c) => !c.done);

          return (
            <GroupCard
              key={group}
              group={group}
              index={gi}
              check={{
                checked: onItems.length === items.length,
                mixed: onItems.length > 0 && onItems.length < items.length,
                onChange: (v) => toggleIds(items.map((c) => c.id), v),
              }}
              right={
                groupBusy ? (
                  <CircleNotch size={16} className="animate-spin text-foreground/40" />
                ) : onSize > 0 ? (
                  <>
                    {onSize < totalSize && <span className="text-xs text-foreground/35">/ {fmtBytes(totalSize)}</span>}
                    <span className="font-semibold text-foreground">{fmtBytes(onSize)}</span>
                  </>
                ) : (
                  <span className={totalSize ? "text-foreground/60" : "text-foreground/30"}>{fmtBytes(totalSize)}</span>
                )
              }
            >
              {items.map((c) => {
                const empty = c.done && c.size === 0 && c.count === 0;
                return (
                  <div
                    key={c.id}
                    className="flex items-center gap-3 rounded-xl py-2 pr-2 pl-12 transition-colors duration-150 hover:bg-ink/[0.04]"
                  >
                    <Checkbox checked={sel.has(c.id)} onChange={(v) => toggleIds([c.id], v)} className="flex-1">
                      <div className="min-w-0">
                        <div className={`truncate text-[13.5px] ${empty ? "text-foreground/40" : "text-foreground/90"}`}>
                          {c.name}
                        </div>
                        {c.description && <div className="truncate text-[11.5px] text-foreground/45">{c.description}</div>}
                      </div>
                    </Checkbox>
                    {c.shield > 0 && (
                      <span
                        title={`Khiên 8 lớp đã khóa bảo vệ ${c.shield} mục nhạy cảm`}
                        className="rounded-md bg-amber-500/12 px-1.5 py-0.5 text-[11px] font-medium text-amber-400 tabular-nums"
                      >
                        Khiên {c.shield}
                      </span>
                    )}
                    {c.error && (
                      <span title={c.error}>
                        <Warning size={17} weight="fill" className="text-warn" />
                      </span>
                    )}
                    <div className="flex w-32 items-baseline justify-end gap-2 tabular-nums">
                      {!c.done && mode === "scan" ? (
                        <CircleNotch size={15} className="animate-spin text-foreground/40" />
                      ) : (
                        <>
                          {c.count > 0 && <span className="text-xs text-foreground/35">{fmtNum(c.count)}</span>}
                          <span className={c.size > 0 ? "font-medium text-foreground/90" : "text-foreground/30"}>
                            {fmtBytes(c.size)}
                          </span>
                        </>
                      )}
                    </div>
                    <button
                      type="button"
                      disabled={!c.items}
                      onClick={() => openDetails(c)}
                      title="Xem chi tiết từng tệp"
                      className="flex size-8 cursor-pointer items-center justify-center rounded-lg text-foreground/50 transition-colors enabled:hover:bg-ink/8 enabled:hover:text-foreground disabled:cursor-default disabled:opacity-20"
                    >
                      <CaretRight size={15} weight="bold" />
                    </button>
                  </div>
                );
              })}
            </GroupCard>
          );
        })}
      </div>

      {/* DETAIL INSPECTOR MODAL */}
      {detailCat && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--overlay)] p-6 backdrop-blur-sm"
          onClick={() => setDetailCat(null)}
        >
          <div
            className="vx-pop flex max-h-[78vh] w-full max-w-2xl flex-col rounded-3xl border border-ink/12 bg-surface p-6 shadow-[var(--shadow-modal)]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <h3 className="truncate text-[16px] font-semibold text-foreground">{detailCat.name}</h3>
                <p className="mt-1 text-xs text-foreground/50 tabular-nums">
                  {fmtBytes(detailCat.size)} · {fmtNum(detailCat.count)} mục (tối đa 300 mục lớn nhất)
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDetailCat(null)}
                className="flex size-8 cursor-pointer items-center justify-center rounded-lg text-foreground/55 hover:bg-ink/8 hover:text-foreground"
              >
                <X size={18} />
              </button>
            </div>
            <div className="mt-4 min-h-0 flex-1 overflow-y-auto pr-1">
              {loadingDetail ? (
                <div className="flex justify-center py-8">
                  <CircleNotch size={22} className="animate-spin text-accent" />
                </div>
              ) : (
                <div className="flex flex-col gap-1">
                  {detailItems.map((it, idx) => (
                    <div key={`${it.path}-${idx}`} className="flex items-center gap-3 rounded-xl px-3 py-2 hover:bg-ink/[0.04]">
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-[13.5px] text-foreground/90">{it.name}</div>
                        <div className="truncate font-mono text-[11.5px] text-foreground/45">{it.path}</div>
                      </div>
                      <span className="shrink-0 text-[13px] font-medium text-foreground/85 tabular-nums">{fmtBytes(it.size)}</span>
                      {it.n === 1 && (
                        <button
                          type="button"
                          title="Mở vị trí trong File Explorer"
                          onClick={() => api.open_path(it.path, true)}
                          className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/45 hover:bg-ink/8 hover:text-foreground"
                        >
                          <FolderOpen size={15} weight="fill" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
