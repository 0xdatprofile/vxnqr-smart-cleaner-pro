import type { ButtonHTMLAttributes, ReactNode } from "react";
import { CircleNotch } from "@phosphor-icons/react";

type Variant = "primary" | "secondary" | "ghost" | "danger" | "amber";

const VARIANTS: Record<Variant, string> = {
  primary: "vx-aurora-btn font-semibold hover:brightness-110",
  secondary: "border border-ink/12 bg-surface/60 text-foreground hover:border-accent/60 hover:bg-ink/[0.04]",
  amber: "border border-amber-500/40 bg-amber-500/12 text-warn hover:border-amber-500/75 hover:bg-amber-500/18",
  ghost: "text-foreground/65 hover:bg-ink/[0.05] hover:text-foreground",
  danger: "bg-rose-500 text-white font-semibold hover:bg-rose-600 shadow-[0_10px_24px_-10px_rgba(244,63,94,0.65)] disabled:bg-ink/[0.07] disabled:text-foreground/35 disabled:shadow-none",
};

export default function Button({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  className = "",
  children,
  disabled,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: "sm" | "md";
  loading?: boolean;
  icon?: ReactNode;
}) {
  const szCls = size === "sm" ? "h-8 px-3 text-[13px] rounded-lg gap-1.5" : "h-10 px-4 text-sm rounded-xl gap-2";
  return (
    <button
      type="button"
      {...rest}
      disabled={disabled || loading}
      className={`inline-flex shrink-0 cursor-pointer items-center justify-center font-medium transition-[transform,background-color,border-color,opacity,filter] duration-150 ease-[var(--ease-out)] enabled:active:scale-[0.97] disabled:cursor-default disabled:opacity-40 ${szCls} ${VARIANTS[variant]} ${className}`}
    >
      {loading ? <CircleNotch size={16} className="animate-spin" /> : icon}
      {children}
    </button>
  );
}
