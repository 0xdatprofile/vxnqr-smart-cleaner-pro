import { useEffect, useRef, useState } from "react";
import { CaretUp, TerminalWindow, Trash } from "@phosphor-icons/react";
import { api, onVxEvent, type ReqEntry } from "../api";

const TONE_CLS: Record<ReqEntry["tone"], string> = {
  ok: "text-emerald-400",
  info: "text-cyan-400",
  warn: "text-amber-400",
  shield: "text-amber-300",
  danger: "text-rose-400",
  muted: "text-foreground/45",
};

const BADGE_BG: Record<ReqEntry["tone"], string> = {
  ok: "bg-emerald-500/15 text-emerald-400",
  info: "bg-cyan-500/15 text-cyan-400",
  warn: "bg-amber-500/15 text-amber-300",
  shield: "bg-amber-500/18 text-amber-300",
  danger: "bg-rose-500/15 text-rose-400",
  muted: "bg-ink/8 text-foreground/50",
};

export default function ConsoleDrawer() {
  const [open, setOpen] = useState(false);
  const [logs, setLogs] = useState<ReqEntry[]>([]);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.logs_recent().then(setLogs);
    return onVxEvent((e) => {
      if (e.t === "req") {
        setLogs((prev) => [...prev.slice(-240), e.entry]);
      }
    });
  }, []);

  useEffect(() => {
    if (open && listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [logs, open]);

  const last = logs[logs.length - 1];

  return (
    <div className="shrink-0 border-t border-ink/8 bg-surface/85 backdrop-blur-md">
      <div
        onClick={() => setOpen((o) => !o)}
        className="flex h-9 cursor-pointer items-center gap-3 px-4 transition-colors hover:bg-ink/[0.03]"
      >
        <span className="size-2 shrink-0 rounded-full bg-accent shadow-[0_0_8px_var(--accent)]" />
        <TerminalWindow size={15} weight="fill" className="shrink-0 text-accent-cyan" />
        <span className="shrink-0 text-[11.5px] font-semibold tracking-wider text-foreground/75 uppercase">
          Live Request Stream
        </span>
        <span className="min-w-0 flex-1 truncate font-mono text-[11.5px] text-foreground/55">
          {last ? `[${last.req}] ${last.badge}: ${last.label}${last.metric ? ` · ${last.metric}` : ""}` : "Sẵn sàng · Khiên bảo vệ 8 lớp đang hoạt động"}
        </span>
        <span className="rounded-md bg-ink/[0.06] px-2 py-0.5 font-mono text-[11px] font-semibold text-accent-cyan tabular-nums">
          {logs.length} REQ
        </span>
        {open && (
          <button
            type="button"
            title="Xóa nhật ký hiển thị"
            onClick={(e) => {
              e.stopPropagation();
              api.logs_clear();
              setLogs([]);
            }}
            className="flex size-6 cursor-pointer items-center justify-center rounded-md text-foreground/45 hover:bg-ink/8 hover:text-foreground"
          >
            <Trash size={13} />
          </button>
        )}
        <CaretUp
          size={14}
          weight="bold"
          className={`shrink-0 text-foreground/50 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
        />
      </div>

      {open && (
        <div ref={listRef} className="h-44 overflow-y-auto border-t border-ink/6 bg-background/85 px-4 py-2 font-mono text-[11.5px]">
          {logs.length === 0 ? (
            <div className="py-4 text-center text-foreground/40">Chưa có luồng request nào trong phiên này.</div>
          ) : (
            logs.map((r, idx) => (
              <div key={`${r.req}-${idx}`} className="flex items-center gap-2.5 py-0.5 leading-relaxed">
                <span className="shrink-0 text-foreground/35">{r.time}</span>
                <span className={`w-20 shrink-0 rounded px-1.5 py-px text-center text-[10.5px] font-semibold ${BADGE_BG[r.tone]}`}>
                  {r.badge}
                </span>
                <span className="w-16 shrink-0 text-foreground/50">{r.req}</span>
                <span className={`min-w-0 flex-1 truncate ${TONE_CLS[r.tone]}`}>{r.label}</span>
                {r.metric && <span className="shrink-0 text-foreground/60 tabular-nums">{r.metric}</span>}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
