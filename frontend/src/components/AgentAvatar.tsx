import { Code2, Hexagon, LayoutGrid, Lightbulb, PlayCircle, Search } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { agentMeta } from "../lib/agents";
import type { AgentId, AgentStatus } from "../types";

const ICONS: Record<AgentId, LucideIcon> = {
  strategy: Lightbulb,
  research: Search,
  ux: LayoutGrid,
  engineering: Code2,
  demo: PlayCircle,
  orchestrator: Hexagon,
};

export function StatusDot({ status, color }: { status: AgentStatus; color: string }) {
  if (status === "awaiting") {
    return (
      <span
        className="absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-2 border-layer bg-canvas ring-2 ring-hitl"
        title="Awaiting human approval"
      />
    );
  }
  if (status === "thinking") {
    return (
      <span
        className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 animate-pulse-glow rounded-full border-2 border-layer"
        style={{ backgroundColor: color, boxShadow: `0 0 8px ${color}` }}
        title="Thinking"
      />
    );
  }
  return (
    <span
      className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-layer bg-muted"
      title="Idle"
    />
  );
}

export function AgentAvatar({
  agent,
  size = 40,
  status,
}: {
  agent: AgentId;
  size?: number;
  status?: AgentStatus;
}) {
  const meta = agentMeta(agent);
  const Icon = ICONS[agent] ?? Hexagon;
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <div
        className="flex h-full w-full items-center justify-center rounded-full border"
        style={{
          borderColor: `${meta.color}55`,
          backgroundColor: `${meta.color}18`,
          color: meta.color,
          boxShadow: status === "thinking" ? `0 0 18px -2px ${meta.color}88` : undefined,
        }}
      >
        <Icon size={Math.round(size * 0.44)} strokeWidth={1.8} />
      </div>
      <StatusDot status={status ?? "idle"} color={meta.color} />
    </div>
  );
}
