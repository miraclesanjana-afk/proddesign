import { Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { classNames } from "../lib/format";
import type { RunStatus } from "../types";

export function ProgressBar({
  value,
  color = "#8B5CF6",
  height = 6,
}: {
  value: number;
  color?: string;
  height?: number;
}) {
  const width = Math.max(0, Math.min(1, Number.isFinite(value) ? value : 0)) * 100;
  return (
    <div className="w-full overflow-hidden rounded-full bg-white/[0.07]" style={{ height }}>
      <div
        className="h-full rounded-full transition-[width] duration-700 ease-out"
        style={{ width: `${width}%`, backgroundColor: color, boxShadow: `0 0 10px ${color}66` }}
      />
    </div>
  );
}

const RUN_STATUS: Record<RunStatus, { label: string; color: string }> = {
  queued: { label: "Queued", color: "#9CA3AF" },
  running: { label: "Running", color: "#06B6D4" },
  awaiting_decision: { label: "Awaiting decision", color: "#F59E0B" },
  completed: { label: "Completed", color: "#10B981" },
  failed: { label: "Failed", color: "#F87171" },
  cancelled: { label: "Cancelled", color: "#9CA3AF" },
};

export function RunStatusPill({ status }: { status: RunStatus }) {
  const meta = RUN_STATUS[status];
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-[10px] font-medium"
      style={{ color: meta.color, borderColor: `${meta.color}44`, backgroundColor: `${meta.color}14` }}
    >
      <span
        className={classNames("h-1.5 w-1.5 rounded-full", status === "running" && "animate-pulse")}
        style={{ backgroundColor: meta.color, boxShadow: status === "running" ? `0 0 6px ${meta.color}` : undefined }}
      />
      {meta.label}
    </span>
  );
}

export function Spinner({ size = 14, className }: { size?: number; className?: string }) {
  return <Loader2 size={size} className={classNames("animate-spin", className)} />;
}

export function SectionLabel({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={classNames("text-[10px] font-semibold uppercase tracking-[0.14em] text-muted", className)}>
      {children}
    </span>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return (
    <kbd className="rounded border border-white/10 bg-canvas/60 px-1.5 py-0.5 font-mono text-[9px] text-muted">
      {children}
    </kbd>
  );
}
