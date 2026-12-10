import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowsClockwise,
  CaretRight,
  CircleNotch,
  File,
  Folder,
  FolderOpen,
  Lightning,
  LockSimple,
  MagnifyingGlass,
  Stop,
  Trash,
  Warning,
} from "@phosphor-icons/react";
import {
  api,
  fmtBytes,
  onVxEvent,
  topLevel,
  type DiskDirNode,
  type DiskGroup,
  type DiskRow,
  type DiskScanDone,
  type DriveVol,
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
  const [busy, setBusy] = useState<"" | "scan" | "delete">("");
  const [status, setStatus] = useState("");
  const [info, setInfo] = useState<DiskScanDone | null>(null);
  const [groups, setGroups] = useState<DiskGroup[]>([]);
  const [dirNode, setDirNode] = useState<DiskDirNode | null>(null);
  const [bigFiles, setBigFiles] = useState<DiskRow[]>([]);
  const [treeTab, setTreeTab] = useState<"dir" | "big">("dir");
  const [openMap, setOpenMap] = useState<Record<string, DiskRow[]>>({});
  const [sel, setSel] = useState<Record<Mode, SelMap>>({ deep: {}, tree: {} });
  const [permDelete, setPermDelete] = useState(false);

  useEffect(() => {
    api.disk_drives().then((list) => {
      setDrives(list);
      setRoot((list.find((d) => d.sys) ?? list[0])?.root ?? "C:\\");
    });
    return onVxEvent((e) => {
      if (e.t === "d_status") setStatus(e.text);
    });
  }, []);

  const reloadData = async (path: string) => {
    const [g, d, b] = await Promise.all([api.disk_suggestions(), api.disk_dir(path), api.disk_big_files()]);
    setGroups(g);
    setDirNode(d);
    setBigFiles(b);
  };

  const runScan = async () => {
    if (busy) {
      await api.disk_cancel();
      return;
    }
    setBusy("scan");
    setOpenMap({});
    setStatus(`Đang đọc bảng NTFS $MFT toàn ổ ${root}...`);
    const res = await api.disk_scan(root);
    setBusy("");
    if (!res) {
      setStatus("Đã dừng quét ổ đĩa.");
      return;
    }
    setInfo(res);
    setSel({ deep: res.sel, tree: {} });
    setStatus(
      `${res.stopped ? "Đã dừng" : "Hoàn tất"} trong ${res.secs}s (${res.engine}) · đọc ${fmtBytes(res.scanned)} / đã dùng ${fmtBytes(res.used)}`
    );
    await reloadData(res.root);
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
            <div className="flex items-center gap-2 rounded-xl bg-rose-500/12 px-3 py-2 text-[13px] font-medium text-rose-400">
              <Warning size={17} weight="fill" className="shrink-0" />
              Có {riskyPaths.length} mục dữ liệu quan trọng — hãy đọc kỹ cảnh báo trước khi xác nhận.
            </div>
          )}
          {overflowMsg && (
            <div className="flex items-center gap-2 rounded-xl bg-amber-500/12 px-3 py-2 text-[13px] font-medium text-amber-400">
              <Warning size={17} weight="fill" className="shrink-0" />
              {overflowMsg}
            </div>
          )}
          <p className="text-foreground/60">
            {paths.length} mục · {permDelete ? "Xóa trực tiếp, không thể khôi phục." : "Có thể khôi phục từ Thùng rác Windows."}
          </p>
          <ul className="flex flex-col gap-1.5">
            {ordered.slice(0, 8).map((p) => (
              <li key={p} className="flex flex-col">
                <div className="flex gap-3">
                  <span className="flex-1 truncate font-mono text-xs text-foreground/85">{p}</span>
                  <span className="text-xs font-medium text-foreground/65 tabular-nums">{fmtBytes(map[p] || 0)}</span>
                </div>
                {risks[p] && <span className="text-xs text-rose-400">{risks[p]}</span>}
              </li>
            ))}
          </ul>
          {paths.length > 8 && <span className="text-xs text-foreground/45">và {paths.length - 8} mục khác...</span>}
        </div>
      ),
    });
    if (!ok) return;

    setBusy("delete");
    const res = await api.disk_delete(paths, mode === "tree", !permDelete);
    const freed = res.done.reduce((s, p) => s + (map[p] || 0), 0);
    const dropFilter = (m: SelMap) =>
      Object.fromEntries(Object.entries(m).filter(([p]) => !res.done.includes(p) && !res.failed.includes(p)));
    setSel((prev) => ({ deep: dropFilter(prev.deep), tree: dropFilter(prev.tree) }));
    setStatus(
      `${permDelete ? "Đã xóa" : "Đã chuyển Thùng rác"} ${res.done.length} mục (${fmtBytes(freed)})` +
        (res.failed.length ? ` · bỏ qua ${res.failed.length} mục đang khóa.` : ".")
    );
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
        style={depth ? { paddingLeft: 12 + depth * 20 } : undefined}
        className={`flex items-center gap-3 rounded-xl px-3 transition-colors duration-150 hover:bg-ink/[0.04] ${
          isTree ? "py-1.5" : "py-2"
        } ${isTree && r.kids ? "cursor-pointer" : ""}`}
      >
        {isTree && (
          <span className="-mr-1 flex w-4 shrink-0 justify-center text-foreground/45">
            {r.kids && <CaretRight size={13} weight="bold" className={`transition-transform duration-150 ${isOpen ? "rotate-90" : ""}`} />}
          </span>
        )}
        {r.deletable ? (
          <Checkbox checked={r.path in curSel} onChange={(v) => toggleRows([r], v)} />
        ) : showLocks && r.path ? (
          <span title="Thư mục hệ thống / AI được Khiên khóa bảo vệ" className="flex w-5 shrink-0 justify-center text-amber-400/75">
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
            <div className={`truncate text-[12px] ${r.deletable ? "text-warn" : "text-foreground/45"}`}>{r.note}</div>
          )}
        </div>
        <div className="h-1.5 w-20 shrink-0 overflow-hidden rounded-full bg-ink/[0.07]">
          <div className="h-full rounded-full bg-gradient-to-r from-accent to-accent-cyan" style={{ width: `${pct}%` }} />
        </div>
        <span className="w-20 shrink-0 text-right text-[13.5px] font-medium tabular-nums">{fmtBytes(r.size)}</span>
        {isTree && (
          <span className="w-11 shrink-0 text-right text-xs text-foreground/50 tabular-nums">
            {pct < 10 ? pct.toFixed(1) : Math.round(pct)}%
          </span>
        )}
        {r.path ? (
          <button
            type="button"
            title="Mở trong File Explorer"
            onClick={(e) => {
              e.stopPropagation();
              api.open_path(r.path, Boolean(r.file));
            }}
            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/45 hover:bg-ink/8 hover:text-foreground"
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
            className="flex size-7 shrink-0 cursor-pointer items-center justify-center rounded-lg text-foreground/45 hover:bg-rose-500/12 hover:text-rose-400"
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

  const curDrive = drives.find((d) => d.root === root);
  const canReclaim = groups.reduce((s, g) => s + g.can, 0);
  const usedBytes = curDrive ? curDrive.used : 0;
  const lowSpace = curDrive ? curDrive.free < curDrive.total * 0.1 : false;

  return (
    <div className={`mx-auto flex flex-col gap-5 px-8 py-7 ${mode === "tree" ? "max-w-5xl" : "max-w-4xl"}`}>
      {/* HERO CONTROL CARD */}
      <section className="vx-card vx-rise rounded-3xl p-7">
        <div className="flex items-end justify-between gap-6">
          <div className="min-w-0">
            <BigNum
              label={info ? (mode === "deep" ? "Gợi ý giải phóng chuyên sâu" : `Toàn bộ ổ ${info.root}`) : `Ổ ${root} đang sử dụng`}
              bytes={info ? (mode === "deep" ? canReclaim : info.scanned) : usedBytes}
              accent={Boolean(info && mode === "deep" && canReclaim > 0)}
            />
            <div className="mt-3 flex items-center gap-2.5 text-[13.5px] text-foreground/55 tabular-nums">
              {curDrive && <span>Trống {fmtBytes(curDrive.free)} / {fmtBytes(curDrive.total)}</span>}
              <span className="inline-flex items-center gap-1 rounded-full bg-cyan-500/12 px-2.5 py-0.5 text-xs font-medium text-accent-cyan">
                <Lightning size={12} weight="fill" />
                Đọc trực tiếp bảng NTFS $MFT
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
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

        <div className="mt-7 h-2.5 overflow-hidden rounded-full bg-ink/[0.06]">
          <div
            className={`h-full rounded-full transition-[width] duration-500 ${lowSpace ? "bg-rose-500" : "bg-gradient-to-r from-accent to-accent-cyan"}`}
            style={{ width: `${curDrive ? (curDrive.used / curDrive.total) * 100 : 0}%` }}
          />
        </div>

        {(busy || status) && (
          <div className="mt-3.5 flex h-5 items-center gap-2 text-[13.5px] text-foreground/60">
            {busy && <CircleNotch size={15} className="shrink-0 animate-spin text-accent" />}
            <span className="truncate">{status}</span>
          </div>
        )}
      </section>

      {/* BODY: DEEP SUGGESTIONS OR INTERACTIVE TREE */}
      {info && mode === "deep" && (
        <div className="flex flex-col gap-3 pb-20">
          {groups.length === 0 ? (
            <div className="vx-card rounded-2xl px-5 py-4 text-foreground/55">Ổ đĩa đã rất gọn, không còn mục lớn cần gợi ý.</div>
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
                        <span className="text-xs text-foreground/35">/ {fmtBytes(g.total)}</span>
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

      {info && mode === "tree" && (
        <div className="vx-card vx-rise mb-20 flex flex-col overflow-hidden rounded-2xl">
          <div className="flex items-center justify-between gap-4 border-b border-ink/8 px-4 py-3">
            <span className="truncate text-sm text-foreground/75">
              {dirNode && (
                <>
                  {dirNode.name} · <b className="font-semibold text-foreground tabular-nums">{fmtBytes(dirNode.total)}</b>
                </>
              )}
            </span>
            <div className="flex rounded-xl border border-ink/10 p-1">
              {(
                [
                  ["dir", "Cây thư mục"],
                  ["big", "File lớn nhất"],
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

      {/* STICKY FLOATING ACTION BAR */}
      {info && (
        <div className="sticky bottom-4 z-20">
          <div className="flex items-center gap-3 rounded-2xl border border-ink/12 bg-bar/90 px-5 py-3 shadow-[var(--shadow-float)] backdrop-blur-xl">
            <span className="flex-1 text-sm text-foreground/70 tabular-nums">
              {effPaths.length ? (
                <>
                  Đã chọn <b className="text-foreground">{effPaths.length}</b> mục · <b className="text-accent">{fmtBytes(effBytes)}</b>
                </>
              ) : (
                "Tích chọn các mục cần giải phóng dung lượng"
              )}
            </span>
            <Button variant="ghost" size="sm" disabled={!effPaths.length} onClick={() => setSel((p) => ({ ...p, [mode]: {} }))}>
              Bỏ chọn
            </Button>
            <Checkbox checked={permDelete} onChange={setPermDelete} disabled={Boolean(busy)}>
              <span className="text-[13px] whitespace-nowrap text-foreground/75">Xóa vĩnh viễn</span>
            </Checkbox>
            <Button
              variant="danger"
              size="sm"
              disabled={!effPaths.length || Boolean(busy)}
              icon={<Trash size={16} weight="fill" />}
              onClick={() => executeDelete(effPaths, curSel)}
            >
              Xóa {effPaths.length ? fmtBytes(effBytes) : ""}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
