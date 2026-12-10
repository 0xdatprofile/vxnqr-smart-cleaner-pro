import { useEffect, useState, type ReactNode } from "react";
import Button from "./Button";

export interface ConfirmSpec {
  title: string;
  body: ReactNode;
  okLabel?: string;
  danger?: boolean;
  requireText?: string;
}

let openConfirmFn: ((spec: ConfirmSpec) => Promise<boolean>) | null = null;

export function askConfirm(spec: ConfirmSpec): Promise<boolean> {
  if (!openConfirmFn) return Promise.resolve(true);
  return openConfirmFn(spec);
}

export function ConfirmHost() {
  const [state, setState] = useState<{ spec: ConfirmSpec; resolve: (v: boolean) => void } | null>(null);
  const [typed, setTyped] = useState("");

  useEffect(() => {
    openConfirmFn = (spec) =>
      new Promise<boolean>((resolve) => {
        setTyped("");
        setState({ spec, resolve });
      });
    return () => {
      openConfirmFn = null;
    };
  }, []);

  useEffect(() => {
    if (!state) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        state.resolve(false);
        setState(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [state]);

  if (!state) return null;
  const { spec, resolve } = state;
  const locked = Boolean(spec.requireText && typed.trim().toLowerCase() !== spec.requireText.toLowerCase());

  const close = (v: boolean) => {
    resolve(v);
    setState(null);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--overlay)] p-6 backdrop-blur-sm"
      onClick={() => close(false)}
    >
      <div
        className="vx-pop flex max-h-[82vh] w-full max-w-lg flex-col rounded-3xl border border-ink/12 bg-surface p-6 shadow-[var(--shadow-modal)]"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 className="text-[17px] font-semibold tracking-tight text-foreground">{spec.title}</h3>
        <div className="mt-3 min-h-0 flex-1 overflow-y-auto pr-1">{spec.body}</div>
        {spec.requireText && (
          <div className="mt-4">
            <label className="text-xs text-foreground/60">
              Nhập <b className="font-mono text-foreground">{spec.requireText}</b> để xác nhận thao tác không hoàn tác:
            </label>
            <input
              autoFocus
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              placeholder={spec.requireText}
              className="mt-1.5 w-full rounded-xl border border-ink/14 bg-background px-3.5 py-2 text-sm text-foreground outline-none focus:border-accent"
            />
          </div>
        )}
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => close(false)}>
            Hủy
          </Button>
          <Button variant={spec.danger ? "danger" : "primary"} disabled={locked} onClick={() => close(true)}>
            {spec.okLabel || "Xác nhận"}
          </Button>
        </div>
      </div>
    </div>
  );
}
