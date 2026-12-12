import { Monitor, Network, ShieldCheck } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { classNames } from "../lib/format";
import type { AgentId, RunDetail, RunEvent } from "../types";
import { GraphCanvas } from "./GraphCanvas";
import { MockupPreview } from "./MockupPreview";

function TabButton({
  active,
  onClick,
  icon: Icon,
  label,
  badge,
}: {
  active: boolean;
  onClick: () => void;
  icon: LucideIcon;
  label: string;
  badge?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      className={classNames(
        "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-[10px] font-medium transition",
        active ? "bg-white/[0.07] text-ink shadow-sm" : "text-muted hover:text-ink",
      )}
    >
      <Icon size={12} />
      {label}
      {badge && (
        <span className="rounded-full bg-eng/20 px-1.5 py-px text-[8px] font-semibold uppercase tracking-wide text-eng">
          Demo ready
        </span>
      )}
    </button>
  );
}

interface Props {
  run: RunDetail | null;
  tab: "graph" | "mockup";
  onTabChange: (tab: "graph" | "mockup") => void;
  events: RunEvent[];
  selectedAgent: AgentId | null;
  onInspect: (stageId: string) => void;
  onStart: () => void;
  starting: boolean;
}

export function CenterStage({
  run,
  tab,
  onTabChange,
  events,
  selectedAgent,
  onInspect,
  onStart,
  starting,
}: Props) {
  const done = run ? run.stages.filter((stage) => stage.status === "done").length : 0;
  return (
    <section className="flex min-h-0 min-w-0 flex-1 flex-col bg-canvas">
      <div className="flex flex-wrap items-center gap-2 border-b border-white/[0.06] px-3 py-2.5">
        <div className="flex rounded-lg border border-white/10 bg-layer p-0.5">
          <TabButton
            active={tab === "graph"}
            onClick={() => onTabChange("graph")}
            icon={Network}
            label="Architecture graph"
          />
          <TabButton
            active={tab === "mockup"}
            onClick={() => onTabChange("mockup")}
            icon={Monitor}
            label="Product mockup"
            badge={Boolean(run?.demo)}
          />
        </div>
        <div className="ml-auto flex items-center gap-2">
          {run && (
            <span className="font-mono text-[9px] text-muted">
              {done}/{run.stages.length} stages
            </span>
          )}
          <div className="h-1 w-20 overflow-hidden rounded-full bg-white/10 sm:w-28">
            <div
              className="h-full rounded-full bg-gradient-to-r from-strategy to-ux transition-all duration-700"
              style={{ width: `${(run?.progress ?? 0) * 100}%` }}
            />
          </div>
          {run?.gate && (
            <span className="inline-flex items-center gap-1 rounded-full border border-hitl/40 bg-hitl/10 px-2 py-0.5 text-[9px] font-medium text-hitl">
              <ShieldCheck size={10} />
              Decision pending
            </span>
          )}
        </div>
      </div>
      {tab === "graph" ? (
        <GraphCanvas
          run={run}
          events={events}
          selectedAgent={selectedAgent}
          onInspect={onInspect}
          onStart={onStart}
          starting={starting}
        />
      ) : (
        <MockupPreview run={run} />
      )}
    </section>
  );
}
