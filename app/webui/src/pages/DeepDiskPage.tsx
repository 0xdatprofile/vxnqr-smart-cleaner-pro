import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  ArrowsClockwise,
  Broom,
  CaretRight,
  ChartPieSlice,
  CircleNotch,
  Eye,
  File,
  Folder,
  FolderOpen,
  Lightning,
  LockSimple,
  MagnifyingGlass,
  Scales,
  Stop,
  Trash,
  TreeStructure,
  Warning,
  X,
} from "@phosphor-icons/react";
import {
  api,
  fmtBytes,
  fmtExactBytes,
  fmtNum,
  onVxEvent,
  topLevel,
  type DiskDirNode,
  type DiskGroup,
  type DiskRow,
  type DiskScanDone,
  type DriveVol,
  type FolderInspectResult,
} from "../api";
import BigNum from "../components/BigNum";
import Button from "../components/Button";
import Checkbox from "../components/Checkbox";
import { askConfirm } from "../components/ConfirmModal";
import GroupCard from "../components/GroupCard";

type Mode = "deep" | "tree";
type SelMap = Record<string, number>;

export default function DeepDiskPage({ mode }: { mode: Mode }) {
  const [drives, setDrives] = useState<DriveVol[]>([]);
  const [root, setRoot] = useState("");
  const [busy, setBusy] = useState<"" | "scan" | "delete" | "empty_rb">("");
  const [status, setStatus] = useState("");
  const [trashedPending, setTrashedPending] = useState(false);
  const [info, setInfo] = useState<DiskScanDone | null>(null);
  const [groups, setGroups] = useState<DiskGroup[]>([]);
  const [dirNode, setDirNode] = useState<DiskDirNode | null>(null);
  const [bigFiles, setBigFiles] = useState<DiskRow[]>([]);
  const [treeTab, setTreeTab] = useState<"dir" | "big">("dir");
  const [openMap, setOpenMap] = useState<Record<string, DiskRow[]>>({});
  const [sel, setSel] = useState<Record<Mode, SelMap>>({ deep: {}, tree: {} });
  const [permDelete, setPermDelete] = useState(false);

  // Hộp thoại soi Top 200 tệp lớn nhất bên trong bất kỳ thư mục nào
  const [inspectTarget, setInspectTarget] = useState<{ name: string; path: string } | null>(null);
  const [inspectData, setInspectData] = useState<FolderInspectResult | null>(null);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [inspectQuery, setInspectQuery] = useState("");

  useEffect(() => {
    api.disk_drives().then((list) => {
      setDrives(list);
      setRoot((list.find((d) => d.sys) ?? list[0])?.root ?? "C:\\");
    });
    return onVxEvent((e) => {
      if (e.t === "d_status") setStatus(e.text);
    });
  }, []);

  useEffect(() => {
    if (!inspectTarget) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setInspectTarget(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [inspectTarget]);

  const reloadData = async (path: string) => {
    const [g, d, b] = await Promise.all([api.disk_suggestions(), api.disk_dir(path), api.disk_big_files()]);
    setGroups(g);
    setDirNode(d);
    setBigFiles(b);
  };

  const openFolderInspector = async (r: DiskRow) => {
    if (!r.path) return;
    setInspectTarget({ name: r.name, path: r.path });
    setInspectData(null);
    setInspectQuery("");
    setInspectLoading(true);
    const res = await api.disk_inspect_folder(r.path);
    setInspectData(res);
    setInspectLoading(false);
  };

  const runScan = async () => {
    if (busy) {
      await api.disk_cancel();
      return;
    }
    setBusy("scan");
    setTrashedPending(false);
    setOpenMap({});
    setStatus(`Đang đọc trực tiếp cluster vật lý từ bảng NTFS $MFT ổ ${root}...`);
    const res = await api.disk_scan(root);
    setBusy("");
    if (!res) {
      setStatus("Đã dừng quét ổ đĩa.");
      return;
    }
    setInfo(res);
    setSel({ deep: res.sel, tree: {} });
    const phantomDeducted = Math.max(0, (res.logical_scanned ?? res.scanned) - (res.file_bytes ?? res.scanned));
    setStatus(
      `${res.stopped ? "Đã dừng" : "Hoàn tất"} trong ${res.secs}s · thực chiếm ${fmtBytes(res.scanned)} / ổ báo ${fmtBytes(res.used)}` +
        (phantomDeducted >= 256 * 1024 ** 2 ? ` (đã khử ${fmtBytes(phantomDeducted)} dung lượng ảo Sparse / Nén WOF)` : "")
    );
    await reloadData(res.root);
    api.disk_drives().then(setDrives);
  };

  const emptyRecycleNow = async () => {
    setBusy("empty_rb");
    const r = await api.disk_empty_recycle_bin();
    const list = await api.disk_drives();
    setDrives(list);
    setTrashedPending(false);
    const dNow = list.find((d) => d.root === root);
    setStatus(
      `Đã dọn sạch Thùng rác (+${fmtBytes(r.freed)})` +
        (dNow ? ` · Ổ ${root} trống thực tế ${fmtBytes(dNow.free)}.` : ".")
    );
    setBusy("");
  };

  const curSel = sel[mode];
  const effPaths = topLevel(Object.keys(curSel));
  const effBytes = effPaths.reduce((s, p) => s + (curSel[p] || 0), 0);

  const toggleRows = (rows: DiskRow[], on: boolean) =>
    setSel((prev) => {
      const next = { ...prev[mode] };
      for (const r of rows) {
        if (on) next[r.path] = r.size;
        else delete next[r.path];
      }
      return { ...prev, [mode]: next };
    });

  const executeDelete = async (paths: string[], map: SelMap, single = false) => {
    if (busy || !paths.length) return;
    const totalSz = paths.reduce((s, p) => s + (map[p] || 0), 0);
    const risks = await api.disk_risk(Object.fromEntries(paths.map((p) => [p, map[p] || 0])), !permDelete);
    const riskyPaths = paths.filter((p) => p in risks);
    const overflowMsg = risks[""];
    const ordered = [...riskyPaths, ...paths.filter((p) => !(p in risks))];

    const ok = await askConfirm({
      title: permDelete ? `Xóa vĩnh viễn ${fmtBytes(totalSz)}?` : `Chuyển ${fmtBytes(totalSz)} vào Thùng rác?`,
      danger: permDelete || riskyPaths.length > 0 || Boolean(overflowMsg),
      okLabel: permDelete ? "Xóa vĩnh viễn" : "Chuyển vào Thùng rác",
      requireText: (permDelete && !single) || riskyPaths.length > 0 || Boolean(overflowMsg) ? "ok" : undefined,
      body: (
        <div className="flex flex-col gap-2.5 text-sm">
          {riskyPaths.length > 0 && (
            <div className="vx-pill-bad flex items-center gap-2 rounded-xl px-3 py-2 text-[13px] font-medium">
              <Warning size={17} weight="fill" className="shrink-0" />
              Có {riskyPaths.length} mục dữ liệu quan trọng — hãy đọc kỹ cảnh báo trước khi xác nhận.
            </div>
          )}
          {overflowMsg && (
            <div className="vx-pill-warn flex items-center gap-2 rounded-xl px-3 py-2 text-[13px] font-medium">
              <Warning size={17} weight="fill" className="shrink-0" />
              {overflowMsg}
            </div>
          )}
          <p className="text-foreground/65">
            {paths.length} mục ·{" "}
            {permDelete
              ? "Xóa trực tiếp trên ổ cứng, thu hồi dung lượng trống ngay lập tức."
              : "Chuyển an toàn vào Thùng rác Windows (có thể khôi phục hoặc bấm Dọn Thùng rác ngay sau đó để thu hồi dung lượng trống)."}
          </p>
          <ul className="flex flex-col gap-1.5">
            {ordered.slice(0, 8).map((p) => (
              <li key={p} className="flex flex-col">
                <div className="flex gap-3">
                  <span className="flex-1 truncate font-mono text-xs text-foreground/85">{p}</span>
                  <span className="text-xs font-semibold text-foreground/75 tabular-nums">{fmtBytes(map[p] || 0)}</span>
                </div>
                {risks[p] && <span className="vx-text-bad text-xs">{risks[p]}</span>}
              </li>
            ))}
          </ul>
          {paths.length > 8 && <span className="text-xs text-foreground/50">và {paths.length - 8} mục khác...</span>}
        </div>
      ),
    });
    if (!ok) return;

    setBusy("delete");
    const res = await api.disk_delete(paths, mode === "tree", !permDelete);
    const freed = res.freed_bytes ?? res.done.reduce((s, p) => s + (map[p] || 0), 0);
    const dropFilter = (m: SelMap) =>
      Object.fromEntries(Object.entries(m).filter(([p]) => !res.done.includes(p) && !res.failed.includes(p)));
    setSel((prev) => ({ deep: dropFilter(prev.deep), tree: dropFilter(prev.tree) }));

    if (!permDelete && res.done.length > 0) {
      setTrashedPending(true);
      setStatus(
        `Đã chuyển ${res.done.length} mục (${fmtBytes(freed)}) vào Thùng rác` +
          (res.failed.length ? ` · bỏ qua ${res.failed.length} mục đang khóa.` : " · Bấm [Dọn Thùng rác ngay] để tăng GB trống trên ổ.")
      );
    } else {
      setTrashedPending(false);
      setStatus(
        `Đã xóa vĩnh viễn ${res.done.length} mục (+${fmtBytes(freed)})` +
          (res.disk_free_after ? ` · Ổ ${root} trống thực tế ${fmtBytes(res.disk_free_after)}` : "") +
          (res.failed.length ? ` · bỏ qua ${res.failed.length} mục đang khóa.` : ".")
      );
    }
    await reloadData(dirNode?.path ?? info?.root ?? root);
    api.disk_drives().then(setDrives);
    setBusy("");
  };

  const toggleTreeFolder = async (folderPath: string) => {
    if (folderPath in openMap) {
      setOpenMap((prev) => {
        const next = { ...prev };
        delete next[folderPath];
        return next;
      });
      return;
    }
    setOpenMap((prev) => ({ ...prev, [folderPath]: [] }));
    const node = await api.disk_dir(folderPath);
    if (node) {
      setOpenMap((prev) => ({ ...prev, [folderPath]: node.rows }));
    }
  };

  const renderRow = (r: DiskRow, maxBytes: number, depth?: number, showLocks = false): ReactNode => {
    const isTree = depth !== undefined;
    const pct = maxBytes > 0 ? Math.min(100, (r.size / maxBytes) * 100) : 0;
    const isOpen = r.path in openMap;
    return (
      <div
        key={r.path || `${r.name}-${r.size}`}
        onClick={isTree && r.kids ? () => toggleTreeFolder(r.path) : undefined}
        style={depth ? { paddingLeft: 12 + Math.min(depth, 8) * 18 } : undefined}
        className={`flex items-center gap-2.5 rounded-xl px-3 transition-colors duration-150 hover:bg-ink/[0.04] ${
          isTree ? "py-1.5" : "py-2"
        } ${isTree && r.kids ? "cursor-pointer" : ""}`}
      >
        {isTree && (
          <span className="-mr-0.5 flex w-4 shrink-0 justify-center text-foreground/45">
            {r.kids && <CaretRight size={13} weight="bold" className={`transition-transform duration-150 ${isOpen ? "rotate-90" : ""}`} />}
          </span>
        )}
        {r.deletable ? (
          <Checkbox checked={r.path in curSel} onChange={(v) => toggleRows([r], v)} />
        ) : showLocks && r.path ? (
          <span title="Thư mục hệ thống / AI được Khiên khóa bảo vệ" className="vx-text-warn flex w-5 shrink-0 justify-center opacity-80">
            <LockSimple size={15} weight="fill" />
          </span>
        ) : (
          <span className="w-5 shrink-0" />
        )}
        {isTree &&
          (r.kids || !r.file ? (
            <Folder size={17} weight="fill" className={`shrink-0 ${r.path ? "text-accent-cyan/85" : "text-foreground/30"}`} />
          ) : (
            <File size={17} weight="fill" className="shrink-0 text-foreground/45" />
          ))}
        <div className="min-w-0 flex-1">
          <div className={`truncate text-[13.5px] ${r.path ? "text-foreground/90" : "text-foreground/45"}`} title={r.path}>
            {r.name}
          </div>
          {r.note && (
            <div className={`truncate text-[12px] ${r.deletable ? "vx-text-warn" : "text-foreground/50"}`} title={r.note}>
              {r.note}
            </div>
          )}
        </div>
        <div className="hidden h-1.5 w-20 shrink-0 overflow-hidden rounded-full bg-ink/[0.07] sm:block">
          <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan" style={{ width: `${pct}%` }} />
        </div>
        <span
          className="w-20 shrink-0 text-right text-[13.5px] font-semibold tabular-nums"
          title={`Thực chiếm trên ổ: ${fmtExactBytes(r.size)}`}
        >
          {fmtBytes(r.size)}
        </span>
        {isTree && (
          <span className="w-11 shrink-0 text-right text-xs text-foreground/50 tabular-nums">
            {pct < 10 ? pct.toFixed(1) : Math.round(pct)}%
          </span>
        )}
        {r.path && !r.file ? (
          <button
            type="button"
            title="Soi danh sách các tệp nặng nhất bên trong thư mục này"
            onClick={(e) => {
              e.stopPropagation();
              openFolderInspector(r);
            }}
            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-accent-cyan"
          >
            <Eye size={16} weight="bold" />
          </button>
        ) : (
          <span className="w-7 shrink-0" />
        )}
        {r.path ? (
          <button
            type="button"
            title="Mở trong File Explorer"
            onClick={(e) => {
              e.stopPropagation();
              api.open_path(r.path, Boolean(r.file));
            }}
            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-foreground"
          >
            <FolderOpen size={16} weight="fill" />
          </button>
        ) : (
          <span className="w-7 shrink-0" />
        )}
        {r.path && r.deletable ? (
          <button
            type="button"
            title="Xóa riêng mục này"
            onClick={(e) => {
              e.stopPropagation();
              executeDelete([r.path], { [r.path]: r.size }, true);
            }}
            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-rose-500/12 hover:text-rose-500"
          >
            <Trash size={16} weight="fill" />
          </button>
        ) : (
          <span className="w-7 shrink-0" />
        )}
      </div>
    );
  };

  const renderTreeBranch = (rows: DiskRow[], maxBytes: number, depth: number): ReactNode[] =>
    rows.flatMap((r) => [
      renderRow(r, maxBytes, depth, true),
      ...(r.kids && openMap[r.path] ? renderTreeBranch(openMap[r.path], r.size, depth + 1) : []),
    ]);

  const filteredInspectFiles = useMemo(() => {
    if (!inspectData) return [];
    const q = inspectQuery.trim().toLowerCase();
    if (!q) return inspectData.items;
    return inspectData.items.filter((x) => x.name.toLowerCase().includes(q) || x.rel.toLowerCase().includes(q));
  }, [inspectData, inspectQuery]);

  const curDrive = drives.find((d) => d.root === root);
  const canReclaim = groups.reduce((s, g) => s + g.can, 0);
  const usedBytes = curDrive ? curDrive.used : 0;
  const lowSpace = curDrive ? curDrive.free < curDrive.total * 0.1 : false;
  const phantomSaved = info ? Math.max(0, (info.logical_scanned ?? info.scanned) - (info.file_bytes ?? info.scanned)) : 0;

  return (
    <div className="vx-page flex flex-col gap-5">
      {/* HERO CONTROL CARD */}
      <section className="vx-card vx-card-pad vx-rise rounded-3xl">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="min-w-0 flex-1">
            <BigNum
              label={
                info
                  ? mode === "deep"
                    ? "Gợi ý giải phóng chuyên sâu (thực chiếm)"
                    : `Thực chiếm toàn ổ ${info.root}`
                  : `Ổ ${root} đang sử dụng`
              }
              bytes={info ? (mode === "deep" ? canReclaim : info.scanned) : usedBytes}
              accent={Boolean(info && mode === "deep" && canReclaim > 0)}
            />
            <div className="mt-3 flex flex-wrap items-center gap-2 text-[13px] text-foreground/60 tabular-nums">
              {curDrive && (
                <span className="whitespace-nowrap">
                  Trống <b className="text-foreground/90">{fmtBytes(curDrive.free)}</b> / {fmtBytes(curDrive.total)}
                </span>
              )}
              <span className="vx-pill-info inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                <Lightning size={12} weight="fill" />
                Đo Cluster vật lý NTFS $MFT
              </span>
              {phantomSaved >= 256 * 1024 ** 2 && (
                <span
                  title="Đã loại trừ toàn bộ lỗ rỗng của tệp Sparse & phần tiết kiệm của nén hệ thống WOF LZX để không bao giờ vượt quá GB thực tế của ổ!"
                  className="vx-pill-ok inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap"
                >
                  <Scales size={12} weight="fill" />
                  Đã khử {fmtBytes(phantomSaved)} ảo (Sparse / WOF)
                </span>
              )}
            </div>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2.5">
            <select
              value={root}
              disabled={Boolean(busy)}
              onChange={(e) => setRoot(e.target.value)}
              className="h-10 cursor-pointer rounded-xl border border-ink/12 bg-surface px-3.5 text-sm font-medium text-foreground outline-none focus:border-accent"
            >
              {drives.map((d) => (
                <option key={d.root} value={d.root}>
                  {d.root} (trống {fmtBytes(d.free)})
                </option>
              ))}
            </select>
            <Button
              variant={busy ? "secondary" : "primary"}
              icon={busy ? <Stop size={17} weight="fill" /> : info ? <ArrowsClockwise size={17} weight="bold" /> : <MagnifyingGlass size={17} weight="bold" />}
              onClick={runScan}
            >
              {busy ? "Dừng" : info ? "Phân tích lại" : "Quét toàn ổ MFT"}
            </Button>
          </div>
        </div>

        <div className="mt-6 h-2.5 overflow-hidden rounded-full bg-ink/[0.07]">
          <div
            className={`h-full rounded-full transition-[width] duration-500 ${lowSpace ? "bg-rose-500" : "bg-gradient-to-r from-accent to-accent-cyan"}`}
            style={{ width: `${curDrive ? (curDrive.used / curDrive.total) * 100 : 0}%` }}
          />
        </div>

        {(busy || status) && (
          <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 text-[13.5px] text-foreground/65">
            <div className="flex min-w-0 items-center gap-2">
              {busy && <CircleNotch size={15} className="shrink-0 animate-spin text-accent" />}
              <span className="truncate">{status}</span>
            </div>
            {trashedPending && !busy && (
              <Button variant="amber" size="sm" icon={<Broom size={14} weight="fill" />} onClick={emptyRecycleNow}>
                Dọn Thùng rác ngay
              </Button>
            )}
          </div>
        )}
      </section>

      {/* BEFORE-SCAN ONBOARDING STATE */}
      {!info && !busy && (
        <section className="vx-card vx-rise flex flex-col items-center justify-center gap-3.5 rounded-3xl px-6 py-12 text-center">
          <span className="vx-pill-info flex size-12 items-center justify-center rounded-2xl">
            {mode === "tree" ? <TreeStructure size={26} weight="fill" /> : <ChartPieSlice size={26} weight="fill" />}
          </span>
          <div className="max-w-lg">
            <h2 className="text-[16px] font-semibold text-foreground">
              {mode === "tree"
                ? `Khám phá toàn bộ cây thư mục & Top tệp nặng nhất ổ ${root} (chuẩn Byte Vật Lý)`
                : `Phân tích chuyên sâu 8 nhóm chiếm dung lượng thật trên ổ ${root}`}
            </h2>
            <p className="mt-1.5 text-[13.5px] leading-relaxed text-foreground/55">
              {mode === "tree"
                ? "Đọc thẳng các Cluster vật lý được cấp phát trong bảng NTFS $MFT (khớp ~99.5% với This PC của Windows, khử sạch GB ảo của tệp Sparse & nén hệ thống WOF)."
                : "Tự động phân loại Build code dự án cũ (>30 ngày), Cache lập trình, Model AI, Docker/WSL2, Bộ cài & Video lớn — bấm biểu tượng con mắt trên từng thư mục để soi ngay các tệp nặng nhất bên trong."}
            </p>
          </div>
          <Button icon={<MagnifyingGlass size={17} weight="bold" />} onClick={runScan}>
            Bắt đầu quét toàn ổ {root}
          </Button>
        </section>
      )}

      {/* BODY: DEEP SUGGESTIONS */}
      {info && mode === "deep" && (
        <div className={`flex flex-col gap-3 ${effPaths.length ? "pb-20" : "pb-6"}`}>
          {groups.length === 0 ? (
            <div className="vx-card rounded-2xl px-5 py-4 text-foreground/60">Ổ đĩa đã rất gọn, không còn mục lớn cần gợi ý.</div>
          ) : (
            groups.map((g, i) => {
              const delRows = g.rows.filter((r) => r.deletable);
              const onRows = delRows.filter((r) => r.path in curSel);
              const onSize = onRows.reduce((s, r) => s + r.size, 0);
              return (
                <GroupCard
                  key={g.group}
                  group={g.group}
                  index={i}
                  defaultOpen={i === 0 || onRows.length > 0}
                  check={
                    delRows.length
                      ? {
                          checked: onRows.length === delRows.length,
                          mixed: onRows.length > 0 && onRows.length < delRows.length,
                          onChange: (v) => toggleRows(delRows, v),
                        }
                      : undefined
                  }
                  right={
                    onSize > 0 ? (
                      <>
                        {onSize < g.total && <span className="text-xs text-foreground/45">/ {fmtBytes(g.total)}</span>}
                        <span className="font-semibold text-foreground">{fmtBytes(onSize)}</span>
                      </>
                    ) : (
                      <span className="text-foreground/65">{fmtBytes(g.total)}</span>
                    )
                  }
                >
                  {g.rows.map((r) => renderRow(r, g.rows[0]?.size || 1))}
                </GroupCard>
              );
            })
          )}
        </div>
      )}

      {/* BODY: INTERACTIVE FOLDER TREE */}
      {info && mode === "tree" && (
        <div className={`vx-card vx-rise flex flex-col overflow-hidden rounded-2xl ${effPaths.length ? "mb-20" : "mb-6"}`}>
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-ink/8 px-4 py-3">
            <span className="truncate text-sm text-foreground/75">
              {dirNode && (
                <>
                  {dirNode.name} · <b className="font-semibold text-foreground tabular-nums">{fmtBytes(dirNode.total)}</b> thực chiếm
                </>
              )}
            </span>
            <div className="flex rounded-xl border border-ink/10 p-1">
              {(
                [
                  ["dir", "Cây thư mục"],
                  ["big", "Top file lớn nhất"],
                ] as const
              ).map(([k, lbl]) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setTreeTab(k)}
                  className={`h-7 cursor-pointer rounded-lg px-3 text-xs font-medium transition-colors ${
                    treeTab === k ? "bg-ink/10 text-foreground" : "text-foreground/55 hover:text-foreground"
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
          </div>
          <div className="flex flex-col p-2">
            {treeTab === "dir"
              ? renderTreeBranch(dirNode?.rows ?? [], dirNode?.total || 1, 0)
              : bigFiles.map((r) => renderRow(r, bigFiles[0]?.size || 1, undefined, true))}
          </div>
        </div>
      )}

      {/* SMART STICKY ACTION BAR */}
      {info && effPaths.length > 0 && (
        <div className="vx-rise sticky bottom-3 z-20">
          <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-ink/12 bg-bar/95 px-5 py-3 shadow-[var(--shadow-float)] backdrop-blur-xl">
            <span className="flex-1 text-sm text-foreground/75 tabular-nums">
              Đã chọn <b className="text-foreground">{effPaths.length}</b> mục · <b className="text-accent">{fmtBytes(effBytes)}</b> thực chiếm
            </span>
            <Button variant="ghost" size="sm" onClick={() => setSel((p) => ({ ...p, [mode]: {} }))}>
              Bỏ chọn
            </Button>
            <Checkbox checked={permDelete} onChange={setPermDelete} disabled={Boolean(busy)}>
              <span className="text-[13px] whitespace-nowrap text-foreground/75">Xóa vĩnh viễn</span>
            </Checkbox>
            <Button
              variant="danger"
              size="sm"
              disabled={Boolean(busy)}
              icon={<Trash size={16} weight="fill" />}
              onClick={() => executeDelete(effPaths, curSel)}
            >
              {permDelete ? "Xóa vĩnh viễn" : "Chuyển Thùng rác"} {fmtBytes(effBytes)}
            </Button>
          </div>
        </div>
      )}

      {/* FOLDER TOP-200 INDIVIDUAL FILES INSPECTOR MODAL */}
      {inspectTarget && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--overlay)] p-4 backdrop-blur-sm sm:p-6"
          onClick={() => setInspectTarget(null)}
        >
          <div
            className="vx-pop flex max-h-[82vh] w-full max-w-3xl flex-col rounded-3xl border border-ink/12 bg-surface p-5 shadow-[var(--shadow-modal)] sm:p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <h3 className="truncate text-[16px] font-semibold text-foreground">Soi tệp bên trong: {inspectTarget.name}</h3>
                <div className="mt-1 truncate font-mono text-xs text-foreground/45">{inspectTarget.path}</div>
                {inspectData && (
                  <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-foreground/65 tabular-nums">
                    <span>
                      Thực chiếm: <b className="text-foreground">{fmtBytes(inspectData.phys_total)}</b> · {fmtNum(inspectData.file_count)} tệp
                    </span>
                    {inspectData.logical_total > inspectData.phys_total + 4 * 1024 ** 2 && (
                      <span className="vx-pill-info rounded-full px-2 py-0.5 font-semibold">
                        Danh nghĩa {fmtBytes(inspectData.logical_total)} (tiết kiệm {fmtBytes(inspectData.logical_total - inspectData.phys_total)} Sparse/Nén)
                      </span>
                    )}
                  </div>
                )}
              </div>
              <button
                type="button"
                onClick={() => setInspectTarget(null)}
                className="flex size-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/55 hover:bg-ink/8 hover:text-foreground"
              >
                <X size={18} />
              </button>
            </div>

            <div className="relative mt-3.5">
              <MagnifyingGlass size={14} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-foreground/45" />
              <input
                value={inspectQuery}
                onChange={(e) => setInspectQuery(e.target.value)}
                placeholder="Tìm tên tệp hoặc đường dẫn con bên trong thư mục..."
                className="h-8 w-full rounded-xl border border-ink/10 bg-background/80 pr-7 pl-8 text-xs text-foreground outline-none focus:border-accent"
              />
            </div>

            <div className="mt-3 min-h-0 flex-1 overflow-y-auto pr-1">
              {inspectLoading ? (
                <div className="flex flex-col items-center justify-center gap-2 py-12 text-xs text-foreground/55">
                  <CircleNotch size={22} className="animate-spin text-accent" />
                  Đang đo byte vật lý từng tệp bên trong thư mục...
                </div>
              ) : filteredInspectFiles.length === 0 ? (
                <div className="py-10 text-center text-sm text-foreground/50">Không tìm thấy tệp nào.</div>
              ) : (
                <div className="flex flex-col gap-1">
                  {filteredInspectFiles.map((f, idx) => {
                    const maxSz = filteredInspectFiles[0]?.size || 1;
                    const barPct = maxSz > 0 ? Math.min(100, (f.size / maxSz) * 100) : 0;
                    const pct = inspectData && inspectData.phys_total > 0 ? Math.min(100, (f.size / inspectData.phys_total) * 100) : 0;
                    const sparse = f.logical_size > f.size * 1.08 && f.logical_size - f.size >= 65536;
                    return (
                      <div key={`${f.path}-${idx}`} className="flex items-center gap-3 rounded-xl px-3 py-2 hover:bg-ink/[0.04]">
                        <File size={16} weight="fill" className="shrink-0 text-foreground/45" />
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-1.5">
                            <span className="truncate text-[13px] font-medium text-foreground/95">{f.name}</span>
                            {sparse && (
                              <span className="vx-pill-info shrink-0 rounded px-1.5 py-px text-[10px] font-semibold">
                                Danh nghĩa {fmtBytes(f.logical_size)}
                              </span>
                            )}
                          </div>
                          <div className="truncate font-mono text-[11px] text-foreground/45" title={f.path}>
                            {f.rel}
                          </div>
                        </div>
                        <div className="hidden h-1.5 w-16 shrink-0 overflow-hidden rounded-full bg-ink/[0.07] sm:block">
                          <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan" style={{ width: `${barPct}%` }} />
                        </div>
                        <div className="w-24 shrink-0 text-right tabular-nums" title={fmtExactBytes(f.size)}>
                          <div className="text-[13px] font-semibold text-foreground">{fmtBytes(f.size)}</div>
                          <div className="text-[10.5px] text-foreground/45">
                            {pct < 0.1 ? "<0.1%" : pct < 10 ? `${pct.toFixed(1)}%` : `${Math.round(pct)}%`}
                          </div>
                        </div>
                        <button
                          type="button"
                          title="Mở tệp trong File Explorer"
                          onClick={() => api.open_path(f.path, true)}
                          className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/50 hover:bg-ink/8 hover:text-foreground"
                        >
                          <FolderOpen size={15} weight="fill" />
                        </button>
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
