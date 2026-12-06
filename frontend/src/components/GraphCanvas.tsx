import {
  ArrowRight,
  CheckCircle2,
  CircleDashed,
  FileText,
  Hand,
  Loader2,
  MinusCircle,
  Play,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useMemo } from "react";
import { agentMeta } from "../lib/agents";
import { classNames, timestamp } from "../lib/format";
import type { AgentId, RunDetail, RunEvent, StageNode, StageStatus } from "../types";

const NODE_W = 216;
const NODE_H = 112;
const GAP_X = 58;
const GAP_Y = 60;
const PAD = 32;
const COLS = 4;

interface Position {
  id: string;
  x: number;
  y: number;
  row: number;
  col: number;
}

function layout(nodes: StageNode[]): { positions: Position[]; width: number; height: number } {
  const positions: Position[] = nodes.map((node, index) => {
    const row = Math.floor(index / COLS);
    const colInRow = index % COLS;
    const col = row % 2 === 0 ? colInRow : Math.min(COLS, nodes.length - row * COLS) - 1 - colInRow;
    return {
      id: node.id,
      x: PAD + col * (NODE_W + GAP_X),
      y: PAD + row * (NODE_H + GAP_Y),
      row,
      col,
    };
  });
  const rows = Math.max(1, Math.ceil(nodes.length / COLS));
  const cols = Math.min(COLS, Math.max(1, nodes.length));
  return {
    positions,
    width: PAD * 2 + cols * NODE_W + (cols - 1) * GAP_X,
    height: PAD * 2 + rows * NODE_H + (rows - 1) * GAP_Y,
  };
}

function edgePath(from: Position, to: Position): { d: string; horizontal: boolean } {
  if (from.row === to.row) {
    const rightward = to.x > from.x;
    const x1 = from.x + (rightward ? NODE_W : 0);
    const y1 = from.y + NODE_H / 2;
    const x2 = to.x + (rightward ? 0 : NODE_W);
    const y2 = to.y + NODE_H / 2;
    const bend = 64 * (rightward ? 1 : -1);
    return {
      d: `M ${x1} ${y1} C ${x1 + bend} ${y1}, ${x2 - bend} ${y2}, ${x2} ${y2}`,
      horizontal: true,
    };
  }
  const x1 = from.x + NODE_W / 2;
  const y1 = from.y + NODE_H;
  const x2 = to.x + NODE_W / 2;
  const y2 = to.y;
  const bend = Math.max(22, (y2 - y1) / 2);
  return {
    d: `M ${x1} ${y1} C ${x1} ${y1 + bend}, ${x2} ${y2 - bend}, ${x2} ${y2}`,
    horizontal: false,
  };
}

function nodeStyle(status: StageStatus, accent: string, dimmed: boolean) {
  const opacity = dimmed ? 0.22 : 1;
  switch (status) {
    case "active":
      return {
        opacity,
        borderColor: `${accent}88`,
        backgroundColor: "#1F2937",
        boxShadow: `0 0 30px -10px ${accent}cc, inset 0 0 0 1px ${accent}22`,
      };
    case "awaiting":
      return {
        opacity,
        borderColor: "rgba(245,158,11,0.55)",
        backgroundColor: "rgba(245,158,11,0.06)",
        boxShadow: "0 0 30px -12px rgba(245,158,11,0.8)",
      };
    case "done":
      return { opacity, borderColor: "rgba(255,255,255,0.10)", backgroundColor: "#1F2937" };
    case "failed":
      return {
        opacity,
        borderColor: "rgba(248,113,113,0.6)",
        backgroundColor: "rgba(248,113,113,0.06)",
      };
    case "cancelled":
      return { opacity, borderColor: "rgba(255,255,255,0.08)", backgroundColor: "#1a2332" };
    default:
      return {
        opacity,
        borderColor: "rgba(255,255,255,0.06)",
        backgroundColor: "rgba(31,41,55,0.5)",
      };
  }
}

const STATUS_COPY: Record<StageStatus, string> = {
  pending: "Queued for a later stage",
  active: "In progress…",
  awaiting: "Waiting for a human decision",
  done: "Completed",
  failed: "Failed",
  cancelled: "Cancelled",
};

function StageIcon({ status, color }: { status: StageStatus; color: string }) {
  if (status === "active") return <Loader2 size={12} className="animate-spin" style={{ color }} />;
  if (status === "awaiting") return <Hand size={12} className="text-hitl" />;
  if (status === "done") return <CheckCircle2 size={12} className="text-eng/80" />;
  if (status === "failed") return <XCircle size={12} className="text-red-400" />;
  if (status === "cancelled") return <MinusCircle size={12} className="text-muted" />;
  return <CircleDashed size={12} className="text-muted/60" />;
}

function AgentThread({ events }: { events: RunEvent[] }) {
  const messages = useMemo(
    () => events.filter((event) => event.type === "agent.message").slice(-2),
    [events],
  );
  if (messages.length === 0) return null;
  return (
    <div className="pointer-events-none absolute bottom-3 right-3 z-10 hidden w-[286px] flex-col gap-2 md:flex">
      <div className="flex items-center gap-1.5 px-1 text-[8px] font-semibold uppercase tracking-[0.14em] text-muted">
        <span className="h-1 w-1 animate-pulse rounded-full bg-ux" />
        Agent handoffs
      </div>
      {messages.map((event) => {
        const from = agentMeta(String(event.payload.agent ?? "orchestrator"));
        const to = agentMeta(String(event.payload.to ?? "orchestrator"));
        return (
          <div key={event.seq} className="glass animate-fade-up rounded-xl p-2.5 shadow-panel">
            <div className="flex items-center gap-1.5 text-[9px] font-semibold uppercase tracking-wider">
              <span style={{ color: from.color }}>{from.short}</span>
              <ArrowRight size={9} className="text-muted" />
              <span style={{ color: to.color }}>{to.short}</span>
              <span className="ml-auto font-mono text-[8px] font-normal normal-case text-muted">
                {timestamp(event.created_at)}
              </span>
            </div>
            <p className="mt-1.5 line-clamp-2 text-[10px] leading-relaxed text-ink/80">
              {String(event.payload.message ?? "")}
            </p>
          </div>
        );
      })}
    </div>
  );
}

interface Props {
  run: RunDetail | null;
  events: RunEvent[];
  selectedAgent: AgentId | null;
  onInspect: (stageId: string) => void;
  onStart: () => void;
  starting: boolean;
}

export function GraphCanvas({ run, events, selectedAgent, onInspect, onStart, starting }: Props) {
  const nodes = run?.graph.nodes ?? [];
  const { positions, width, height } = useMemo(() => layout(nodes), [nodes]);
  const positionById = useMemo(
    () => Object.fromEntries(positions.map((position) => [position.id, position])),
    [positions],
  );
  const nodeById = useMemo(() => Object.fromEntries(nodes.map((node) => [node.id, node])), [nodes]);

  if (!run) {
    return (
      <div className="dot-grid relative flex min-h-[520px] flex-1 items-center justify-center overflow-auto p-6">
        <div className="w-full max-w-md rounded-2xl border border-white/10 bg-layer/70 p-6 text-center shadow-panel backdrop-blur">
          <div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl bg-strategy/15 text-strategy">
            <Sparkles size={22} />
          </div>
          <h2 className="text-base font-semibold tracking-tight">Turn a brief into a product design</h2>
          <p className="mt-2 text-xs leading-relaxed text-muted">
            Provide business requirements, the tools you own, target technology, required APIs and the
            source of your data. Six agents will produce proposals, estimates, a RAG source plan, the
            end-to-end workflow and a working demo.
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-1.5">
            {["Requirements", "Tools", "Technology", "APIs", "Data sources"].map((label) => (
              <span
                key={label}
                className="rounded-full border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[9px] text-muted"
              >
                {label}
              </span>
            ))}
          </div>
          <button
            onClick={onStart}
            disabled={starting}
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-strategy px-4 py-2 text-xs font-semibold text-white shadow-glow-violet transition hover:brightness-110 disabled:opacity-50"
          >
            {starting ? <Loader2 size={13} className="animate-spin" /> : <Play size={12} fill="currentColor" />}
            {starting ? "Starting…" : "Start the pipeline"}
          </button>
          <p className="mt-3 text-[10px] text-muted">
            Human approval is required after proposals and before demo sign-off.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="relative flex min-h-[520px] flex-1">
      <div className="dot-grid absolute inset-0 overflow-auto">
        <div className="relative" style={{ width, height, minWidth: "100%" }}>
          <svg className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden>
          {run.graph.edges.map((edge) => {
            const from = positionById[edge.source];
            const to = positionById[edge.target];
            if (!from || !to) return null;
            const target = nodeById[edge.target];
            const color = agentMeta(target?.agent ?? "orchestrator").color;
            const { d } = edgePath(from, to);
            return (
              <g key={edge.id}>
                <path d={d} fill="none" stroke={color} strokeWidth={7} opacity={edge.active ? 0.08 : 0.03} />
                <path
                  d={d}
                  fill="none"
                  stroke={color}
                  strokeWidth={edge.active ? 1.6 : 1}
                  strokeDasharray={edge.active ? "7 7" : undefined}
                  className={edge.active ? "animate-dash" : undefined}
                  opacity={edge.active ? 0.9 : 0.3}
                />
              </g>
            );
          })}
        </svg>

        {nodes.map((node) => {
          const position = positionById[node.id];
          if (!position) return null;
          const meta = agentMeta(node.agent);
          const dimmed = Boolean(selectedAgent && node.agent !== selectedAgent);
          return (
            <button
              key={node.id}
              onClick={() => onInspect(node.id)}
              style={{
                left: position.x,
                top: position.y,
                width: NODE_W,
                height: NODE_H,
                ...nodeStyle(node.status, meta.color, dimmed),
              }}
              className={classNames(
                "group absolute rounded-xl border p-3 text-left transition-all duration-300 hover:!opacity-100",
                node.status === "active" && "animate-fade-up",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className="flex items-center gap-1.5 text-[9px] font-semibold uppercase tracking-wider"
                  style={{ color: meta.color }}
                >
                  <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: meta.color }} />
                  {meta.short}
                </span>
                {node.gate ? (
                  <span className="rounded border border-hitl/40 bg-hitl/10 px-1.5 py-0.5 text-[8px] font-semibold uppercase tracking-wide text-hitl">
                    HITL
                  </span>
                ) : (
                  <StageIcon status={node.status} color={meta.color} />
                )}
              </div>
              <div className="mt-2 line-clamp-2 text-[12px] font-medium leading-snug text-ink">
                {node.title}
              </div>
              <div className="mt-1 line-clamp-2 min-h-[24px] text-[9px] leading-relaxed text-muted">
                {node.summary || STATUS_COPY[node.status]}
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[9px] text-muted">
                <span className="inline-flex items-center gap-1">
                  <FileText size={9} />
                  {node.artifacts.length}
                </span>
                {node.confidence != null && (
                  <span className="rounded-full border border-white/10 px-1.5 py-0.5 font-mono text-[8px]">
                    {Math.round(node.confidence * 100)}%
                  </span>
                )}
              </div>
            </button>
          );
        })}
        </div>
      </div>
      <AgentThread events={events} />
    </div>
  );
}
