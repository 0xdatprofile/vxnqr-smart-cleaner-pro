import { useEffect, useRef, useState } from "react";
import { fmtBytes } from "../api";

function useSmoothBytes(target: number): number {
  const [val, setVal] = useState(target);
  const cur = useRef(target);

  useEffect(() => {
    const start = cur.current;
    const t0 = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const k = Math.max(0, Math.min(1, (now - t0) / 380));
      cur.current = start + (target - start) * (1 - (1 - k) ** 3);
      setVal(cur.current);
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target]);

  return val;
}

export default function BigNum({ label, bytes, accent = false }: { label: string; bytes: number; accent?: boolean }) {
  const [numPart, unitPart] = fmtBytes(Math.round(useSmoothBytes(bytes))).split(" ");
  return (
    <div className="min-w-0">
      <div className="text-[13px] font-medium tracking-wide text-foreground/55">{label}</div>
      <div className="mt-1.5 flex items-baseline gap-2 leading-none font-semibold tracking-tight tabular-nums">
        <span
          style={{ fontSize: "var(--bignum-size)" }}
          className={accent ? "bg-gradient-to-r from-accent to-accent-cyan bg-clip-text text-transparent" : "text-foreground"}
        >
          {numPart}
        </span>
        <span className="text-xl font-medium text-foreground/45 sm:text-2xl">{unitPart}</span>
      </div>
    </div>
  );
}
