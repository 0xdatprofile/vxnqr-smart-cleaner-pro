import { useEffect, useRef, useState } from "react";
import { CaretUp, Check, CopySimple, TerminalWindow, Trash } from "@phosphor-icons/react";
import { api, onVxEvent, type ReqEntry } from "../api";

const TONE_TEXT: Record<ReqEntry["tone"], string> = {
  ok: "vx-text-ok",
  info: "vx-text-info",
  warn: "vx-text-warn",
  shield: "vx-text-warn",
  danger: "vx-text-bad",
  muted: "text-foreground/50",
};

const TONE_BADGE: Record<ReqEntry["tone"], string> = {
  ok: "vx-pill-ok",
  info: "vx-pill-info",
  warn: "vx-pill-warn",
  shield: "vx-pill-warn",
  danger: "vx-pill-bad",
  muted: "vx-pill-muted",
};

export default function ConsoleDrawer({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  const [logs, setLogs] = useState<ReqEntry[]>([]);
  const [copied, setCopied] = useState(false);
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

  const copyLogs = async () => {
    const txt = logs.map((r) => `${r.time} [${r.req}] [${r.badge}] ${r.label}${r.metric ? ` | ${r.metric}` : ""}`).join("\n");
    try {
      await navigator.clipboard.writeText(txt);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore clipboard errors
    }
  };

  const last = logs[logs.length - 1];

  return (
    <div className="shrink-0 border-t border-ink/8 bg-surface/90 backdrop-blur-md">
      <div
        onClick={onToggle}
        className="flex h-9 cursor-pointer items-center gap-2.5 px-4 transition-colors hover:bg-ink/[0.03]"
      >
        <span className="size-2 shrink-0 rounded-full bg-accent shadow-[0_0_8px_var(--accent)]" />
        <TerminalWindow size={15} weight="fill" className="shrink-0 text-accent-cyan" />
        <span className="shrink-0 text-[11px] font-semibold tracking-wider text-foreground/75 uppercase">
          Live Request Stream
        </span>
        <span className="min-w-0 flex-1 truncate font-mono text-[11.5px] text-foreground/60">
          {last ? `[${last.req}] ${last.badge}: ${last.label}${last.metric ? ` · ${last.metric}` : ""}` : "Sẵn sàng · Khiên bảo vệ 8 lớp đang hoạt động"}
        </span>
        <span className="vx-pill-info shrink-0 rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums">
          {logs.length} REQ
        </span>
        {open && logs.length > 0 && (
          <button
            type="button"
            title="Sao chép toàn bộ nhật ký"
            onClick={(e) => {
              e.stopPropagation();
              copyLogs();
            }}
            className="flex size-6 cursor-pointer items-center justify-center rounded-md text-foreground/55 hover:bg-ink/8 hover:text-foreground"
          >
            {copied ? <Check size={13} weight="bold" className="text-ok" /> : <CopySimple size={13} />}
          </button>
        )}
        {open && (
          <button
            type="button"
            title="Xóa nhật ký hiển thị"
            onClick={(e) => {
              e.stopPropagation();
              api.logs_clear();
              setLogs([]);
            }}
            className="flex size-6 cursor-pointer items-center justify-center rounded-md text-foreground/55 hover:bg-ink/8 hover:text-foreground"
          >
            <Trash size={13} />
          </button>
        )}
        <CaretUp
          size={14}
          weight="bold"
          className={`shrink-0 text-foreground/55 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
        />
      </div>

      {open && (
        <div
          ref={listRef}
          className="h-[min(184px,26vh)] overflow-y-auto border-t border-ink/6 bg-background/90 px-4 py-2 font-mono text-[11.5px] select-text"
        >
          {logs.length === 0 ? (
            <div className="py-4 text-center text-foreground/45">Chưa có luồng request nào trong phiên này.</div>
          ) : (
            logs.map((r, idx) => (
              <div key={`${r.req}-${idx}`} className="flex items-center gap-2.5 py-0.5 leading-relaxed">
                <span className="shrink-0 text-foreground/40">{r.time}</span>
                <span className={`w-20 shrink-0 rounded px-1.5 py-px text-center text-[10.5px] font-semibold ${TONE_BADGE[r.tone]}`}>
                  {r.badge}
                </span>
                <span className="w-16 shrink-0 text-foreground/55">{r.req}</span>
                <span className={`min-w-0 flex-1 truncate ${TONE_TEXT[r.tone]}`}>{r.label}</span>
                {r.metric && <span className="shrink-0 text-foreground/65 tabular-nums">{r.metric}</span>}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
