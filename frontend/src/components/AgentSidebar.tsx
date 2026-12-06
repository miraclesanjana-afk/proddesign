import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { AGENTS } from "../lib/agents";
import { classNames, formatMoney } from "../lib/format";
import type { AgentId, AgentRuntime } from "../types";
import { AgentAvatar } from "./AgentAvatar";

interface Props {
  agents: Record<string, AgentRuntime>;
  collapsed: boolean;
  onToggleCollapsed: () => void;
  selectedAgent: AgentId | null;
  onSelectAgent: (agent: AgentId) => void;
  llmMode: string;
  tokensIn: number;
  tokensOut: number;
  costUsd: number;
}

export function AgentSidebar({
  agents,
  collapsed,
  onToggleCollapsed,
  selectedAgent,
  onSelectAgent,
  llmMode,
  tokensIn,
  tokensOut,
  costUsd,
}: Props) {
  const activeCount = AGENTS.filter((agent) => agents[agent.id]?.status === "thinking").length;
  return (
    <aside
      className={classNames(
        "flex w-full shrink-0 flex-col border-b border-white/[0.06] bg-layer/80 transition-[width] duration-300 xl:h-full xl:border-b-0 xl:border-r",
        collapsed ? "xl:w-[78px]" : "xl:w-[268px]",
      )}
    >
      <div className="flex items-center justify-between gap-2 px-4 pt-4">
        <div className={collapsed ? "xl:hidden" : ""}>
          <h2 className="text-[11px] font-semibold uppercase tracking-[0.14em]">Agent roster</h2>
          <p className="mt-1 text-[10px] text-muted">
            {activeCount} active · {AGENTS.length} agents
          </p>
        </div>
        <button
          onClick={onToggleCollapsed}
          className="hidden h-7 w-7 place-items-center rounded-md border border-white/10 text-muted transition hover:text-ink xl:grid"
          title={collapsed ? "Expand roster" : "Collapse roster"}
        >
          {collapsed ? <PanelLeftOpen size={13} /> : <PanelLeftClose size={13} />}
        </button>
      </div>

      <div className="mt-3 flex gap-2 overflow-x-auto px-3 pb-4 xl:flex-col xl:overflow-y-auto">
        {AGENTS.map((agent) => {
          const runtime = agents[agent.id];
          const status = runtime?.status ?? "idle";
          const selected = selectedAgent === agent.id;
          return (
            <button
              key={agent.id}
              onClick={() => onSelectAgent(agent.id)}
              title={collapsed ? agent.name : undefined}
              className={classNames(
                "group flex shrink-0 items-center gap-3 rounded-xl border p-2 text-left transition",
                collapsed && "xl:justify-center xl:px-1",
                selected
                  ? "border-white/10 bg-white/[0.05]"
                  : "border-transparent hover:bg-white/[0.03]",
              )}
            >
              <AgentAvatar agent={agent.id} status={status} size={38} />
              <div className={classNames("min-w-0", collapsed && "xl:hidden")}>
                <div className="truncate text-[12px] font-medium">{agent.name}</div>
                <div className="mt-0.5 truncate text-[9px] text-muted">
                  {status === "thinking"
                    ? "Thinking…"
                    : status === "awaiting"
                      ? "Awaiting approval"
                      : agent.role}
                </div>
              </div>
            </button>
          );
        })}
      </div>

      <div
        className={classNames(
          "mt-auto hidden border-t border-white/[0.06] px-4 py-3 xl:block",
          collapsed && "xl:hidden",
        )}
      >
        <div className="flex items-center justify-between text-[9px] uppercase tracking-wider text-muted">
          <span>Session</span>
          <span className="font-mono text-ink/70">{llmMode === "live" ? "Live LLM" : "Mock LLM"}</span>
        </div>
        <div className="mt-2 grid grid-cols-2 gap-2 font-mono text-[10px]">
          <div className="rounded-lg bg-canvas/50 p-2">
            <div className="text-[8px] uppercase text-muted">Tokens</div>
            <div className="mt-1">{(tokensIn + tokensOut).toLocaleString()}</div>
          </div>
          <div className="rounded-lg bg-canvas/50 p-2">
            <div className="text-[8px] uppercase text-muted">Cost</div>
            <div className="mt-1">{formatMoney(costUsd)}</div>
          </div>
        </div>
      </div>
    </aside>
  );
}
