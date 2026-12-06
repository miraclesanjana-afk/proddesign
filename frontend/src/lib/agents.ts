import type { AgentId, AgentStatus } from "../types";

export interface AgentMeta {
  id: AgentId;
  name: string;
  short: string;
  role: string;
  color: string;
}

export const AGENTS: AgentMeta[] = [
  { id: "strategy", name: "Product Strategy", short: "Strategy", role: "Research · PRD · proposals", color: "#8B5CF6" },
  { id: "research", name: "Research & RAG", short: "Research", role: "Grounding · knowledge design", color: "#8B5CF6" },
  { id: "ux", name: "UI/UX Design", short: "UI/UX", role: "Wireframes · components", color: "#06B6D4" },
  { id: "engineering", name: "Engineering & Dev", short: "Engineering", role: "Contracts · estimates", color: "#10B981" },
  { id: "demo", name: "Demo & Validation", short: "Demo", role: "Demo build · QA gates", color: "#10B981" },
  { id: "orchestrator", name: "Orchestrator", short: "Orchestrator", role: "Routing · human gates", color: "#9CA3AF" },
];

export const AGENT_BY_ID: Record<AgentId, AgentMeta> = AGENTS.reduce(
  (accumulator, agent) => ({ ...accumulator, [agent.id]: agent }),
  {} as Record<AgentId, AgentMeta>,
);

export function agentMeta(id: string): AgentMeta {
  return AGENT_BY_ID[id as AgentId] ?? AGENT_BY_ID.orchestrator;
}

export const STATUS_LABEL: Record<AgentStatus, string> = {
  idle: "Idle",
  thinking: "Thinking",
  awaiting: "Awaiting approval",
};
