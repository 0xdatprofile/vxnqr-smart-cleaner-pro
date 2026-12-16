import { useEffect, useState, type ReactNode } from "react";
import {
  Brain,
  CaretDown,
  ChatCircleDots,
  Code,
  CopySimple,
  Cube,
  Desktop,
  DownloadSimple,
  FilmStrip,
  GameController,
  Globe,
  Hammer,
  Package,
  type Icon,
} from "@phosphor-icons/react";
import { GROUP_COLORS } from "../api";
import Checkbox from "./Checkbox";

const ICONS: Record<string, Icon> = {
  "File trùng": CopySimple,
  "Bản cập nhật & Bộ cài cũ": Package,
  "Trình duyệt": Globe,
  "Zalo PC": ChatCircleDots,
  "Hệ thống Windows": Desktop,
  "Lập trình & AI": Code,
  "Build code": Hammer,
  "Cache lập trình": Code,
  "AI & model": Brain,
  "Docker / máy ảo": Cube,
  "Tải về & bộ cài": DownloadSimple,
  "Video": FilmStrip,
  "Game": GameController,
  "Hệ thống": Desktop,
};

export default function GroupCard({
  group,
  right,
  check,
  children,
  index = 0,
  defaultOpen = false,
}: {
  group: string;
  right: ReactNode;
  check?: { checked: boolean; mixed: boolean; onChange: (v: boolean) => void };
  children: ReactNode;
  index?: number;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const IconComp = ICONS[group] ?? Package;
  const color = GROUP_COLORS[group] ?? "var(--accent)";

  useEffect(() => {
    if (defaultOpen) setOpen(true);
  }, [defaultOpen]);

  return (
    <section
      className="vx-card vx-rise overflow-hidden rounded-2xl"
      style={{ animationDelay: `${Math.min(index * 30, 180)}ms` }}
    >
      <div
        onClick={() => setOpen((o) => !o)}
        className="flex cursor-pointer items-center gap-3.5 px-4 py-3.5 transition-colors duration-150 hover:bg-ink/[0.03]"
      >
        {check ? <Checkbox {...check} /> : <span className="w-5 shrink-0" />}
        <span
          className="flex size-8 shrink-0 items-center justify-center rounded-lg"
          style={{ background: `${color}1C`, color }}
        >
          <IconComp size={18} weight="fill" />
        </span>
        <span className="flex-1 truncate text-[14.5px] font-semibold text-foreground">{group}</span>
        <div className="flex items-baseline gap-2 tabular-nums">{right}</div>
        <CaretDown
          size={15}
          weight="bold"
          className={`shrink-0 text-foreground/45 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
        />
      </div>
      {open && <div className="vx-rise border-t border-ink/[0.06] p-1.5">{children}</div>}
    </section>
  );
}
