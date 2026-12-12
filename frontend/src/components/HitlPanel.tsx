import { ArrowUp, Binary, CircleDollarSign, Clock, Hand, Loader2, Mail } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNow } from "../hooks";
import { AGENTS, agentMeta } from "../lib/agents";
import {
  classNames,
  elapsedSeconds,
  formatClock,
  formatMoney,
  percent,
  timestamp,
} from "../lib/format";
import type { AgentId, EmailProposalResult, Gate, RunDetail, RunEvent } from "../types";
import { ProgressBar, SectionLabel } from "./ui";

type Decide = (action: "accept" | "revise" | "reject", proposalId?: string, note?: string) => void;

type SendProposal = (email: string, proposalId?: string) => Promise<EmailProposalResult>;

function EmailControls({ onSend }: { onSend: (email: string) => Promise<EmailProposalResult> }) {
  const [email, setEmail] = useState("miraclesanjana@gmail.com");
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: "ok" | "warn" | "error"; text: string } | null>(null);

  const submit = async () => {
    const recipient = email.trim();
    if (!recipient || busy) return;
    setBusy(true);
    setFeedback(null);
    try {
      const result = await onSend(recipient);
      if (result.status === "sent") {
        setFeedback({ kind: "ok", text: `Sent “${result.proposal_name ?? "proposal"}” to ${result.to}.` });
      } else if (result.status === "saved") {
        setFeedback({ kind: "warn", text: `SMTP not configured — saved to outbox instead of sending to ${result.to}.` });
      } else {
        setFeedback({ kind: "error", text: `Delivery failed (${result.detail}) — saved to outbox instead.` });
      }
    } catch (err) {
      setFeedback({ kind: "error", text: err instanceof Error ? err.message : "Could not send the proposal email." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mt-3 border-t border-white/[0.06] pt-3">
      <div className="flex items-center gap-1.5 text-[9px] font-semibold uppercase tracking-wider text-muted">
        <Mail size={10} />
        Email this proposal
      </div>
      <div className="mt-2 flex items-center gap-1.5">
        <input
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          disabled={busy}
          aria-label="Proposal recipient email"
          className="min-w-0 flex-1 rounded-lg border border-white/10 bg-canvas/60 px-2 py-1.5 text-[10px] outline-none transition focus:border-strategy/60 disabled:opacity-50"
        />
        <button
          onClick={() => void submit()}
          disabled={busy || !email.trim()}
          className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-strategy px-2.5 py-1.5 text-[10px] font-semibold text-white transition hover:brightness-110 disabled:opacity-40"
        >
          {busy ? <Loader2 size={11} className="animate-spin" /> : <Mail size={11} />}
          {busy ? "Sending…" : "Send"}
        </button>
      </div>
      {feedback && (
        <p
          className={classNames(
            "mt-2 rounded-lg border px-2 py-1.5 text-[9px] leading-relaxed",
            feedback.kind === "ok" && "border-eng/40 bg-eng/10 text-eng",
            feedback.kind === "warn" && "border-hitl/40 bg-hitl/10 text-hitl",
            feedback.kind === "error" && "border-red-500/40 bg-red-500/10 text-red-300",
          )}
        >
          {feedback.text}
        </p>
      )}
    </div>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-lg border border-white/[0.06] bg-canvas/40 px-2 py-1.5">
      <div className="flex items-center gap-1 text-[8px] uppercase tracking-wider text-muted">
        <Icon size={9} />
        {label}
      </div>
      <div className="mt-1 truncate font-mono text-[12px] text-ink">{value}</div>
    </div>
  );
}

function TokenTracker({ run }: { run: RunDetail | null }) {
  const active = Boolean(run && !["completed", "failed", "cancelled"].includes(run.status));
  const now = useNow(active);
  const elapsed = elapsedSeconds(run?.metrics.started_at, run?.metrics.finished_at, now);
  const agentRuntimes = AGENTS.filter((agent) => agent.id !== "orchestrator").map((meta) => ({
    meta,
    runtime: run?.agents[meta.id],
  }));
  const reporting = agentRuntimes.filter((item) => (item.runtime?.confidence ?? 0) > 0);
  const meanConfidence = reporting.length
    ? reporting.reduce((sum, item) => sum + (item.runtime?.confidence ?? 0), 0) / reporting.length
    : 0;
  const efficiency = run?.metrics.efficiency ?? 0;
  const tokensIn = run?.tokens_in ?? 0;
  const tokensOut = run?.tokens_out ?? 0;

  return (
    <div className="border-b border-white/[0.06] px-3 py-3">
      <div className="grid grid-cols-3 gap-1.5">
        <Stat icon={Clock} label="Iteration" value={formatClock(elapsed)} />
        <Stat icon={CircleDollarSign} label="Cost" value={formatMoney(run?.metrics.cost_usd ?? 0)} />
        <Stat icon={Binary} label="Tokens" value={(tokensIn + tokensOut).toLocaleString()} />
      </div>

      <div className="mt-3 space-y-2">
        <div>
          <div className="flex items-center justify-between text-[9px]">
            <span className="text-muted">Token efficiency</span>
            <span className="font-mono text-ink/70">{percent(efficiency)}</span>
          </div>
          <div className="mt-1">
            <ProgressBar value={efficiency} color="#06B6D4" height={4} />
          </div>
        </div>
        <div>
          <div className="flex items-center justify-between text-[9px]">
            <span className="text-muted">Mean confidence</span>
            <span className="font-mono text-ink/70">{percent(meanConfidence)}</span>
          </div>
          <div className="mt-1">
            <ProgressBar value={meanConfidence} color="#10B981" height={4} />
          </div>
        </div>
      </div>

      <div className="mt-3 space-y-1.5">
        {agentRuntimes.map(({ meta, runtime }) => {
          const value = runtime?.confidence ?? 0;
          return (
            <div key={meta.id} className="flex items-center gap-2">
              <span className="w-[62px] shrink-0 truncate text-[9px] text-muted">{meta.short}</span>
              <div className="flex-1">
                <ProgressBar value={value} color={meta.color} height={3} />
              </div>
              <span className="w-7 text-right font-mono text-[8px] text-muted">
                {Math.round(value * 100)}%
              </span>
            </div>
          );
        })}
      </div>

      {run && (
        <div className="mt-2.5 flex items-center justify-between font-mono text-[8px] text-muted">
          <span>
            {tokensIn.toLocaleString()} in / {tokensOut.toLocaleString()} out
          </span>
          <span>{run.llm_mode === "live" ? "metered" : "estimated"}</span>
        </div>
      )}
    </div>
  );
}

function GateCard({
  gate,
  onDecide,
  busy,
  onSendProposal,
}: {
  gate: Gate;
  onDecide: Decide;
  busy: boolean;
  onSendProposal: SendProposal;
}) {
  const initial = gate.options.find((option) => option.recommended)?.id ?? gate.options[0]?.id ?? "";
  const [selected, setSelected] = useState(initial);
  const [note, setNote] = useState("");
  const [noteOpen, setNoteOpen] = useState(false);

  useEffect(() => {
    setSelected(gate.options.find((option) => option.recommended)?.id ?? gate.options[0]?.id ?? "");
    setNote("");
    setNoteOpen(false);
    // Reset only when a different gate arrives.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gate.id]);

  const option = gate.options.find((item) => item.id === selected);
  const wantsRevision = noteOpen || option?.id === "revise";

  return (
    <div className="m-3 animate-fade-up rounded-xl border border-hitl/40 bg-hitl/[0.06] p-3 shadow-glow-amber">
      <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wider text-hitl">
        <Hand size={12} />
        Human decision required
      </div>
      <h3 className="mt-1.5 text-[13px] font-semibold tracking-tight">{gate.title}</h3>
      <p className="mt-1 text-[10px] leading-relaxed text-muted">{gate.prompt}</p>

      <div className="mt-2.5 space-y-1.5">
        {gate.options.map((item) => (
          <label
            key={item.id}
            className={classNames(
              "flex cursor-pointer gap-2 rounded-lg border p-2 transition",
              selected === item.id
                ? "border-hitl/50 bg-hitl/[0.08]"
                : "border-white/[0.06] bg-canvas/30 hover:border-white/15",
            )}
          >
            <input
              type="radio"
              name="gate-option"
              checked={selected === item.id}
              onChange={() => {
                setSelected(item.id);
                if (item.id !== "revise") setNoteOpen(false);
              }}
              className="mt-0.5 accent-[#F59E0B]"
            />
            <span className="min-w-0">
              <span className="flex items-center gap-1.5 text-[11px] font-medium">
                {item.label}
                {item.recommended && (
                  <span className="rounded bg-hitl/15 px-1 py-0.5 text-[8px] uppercase tracking-wide text-hitl">
                    Rec
                  </span>
                )}
              </span>
              <span className="mt-0.5 block text-[9px] leading-relaxed text-muted">{item.description}</span>
              {item.meta && <span className="mt-0.5 block font-mono text-[9px] text-ink/60">{item.meta}</span>}
            </span>
          </label>
        ))}
      </div>

      {(noteOpen || option?.id === "revise") && (
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          rows={2}
          placeholder="What should change? The run stays paused."
          className="mt-2 w-full resize-none rounded-lg border border-white/10 bg-canvas/60 p-2 text-[10px] outline-none transition focus:border-hitl/60"
        />
      )}

      <div className="mt-2.5 flex items-center gap-1.5">
        <button
          disabled={busy}
          onClick={() => (wantsRevision ? onDecide("revise", undefined, note) : onDecide("accept", option?.id, note))}
          className="flex-1 rounded-lg bg-hitl px-2.5 py-1.5 text-[10px] font-semibold text-canvas transition hover:brightness-110 disabled:opacity-40"
        >
          {wantsRevision ? "Send revision note" : "Accept & continue"}
        </button>
        <button
          disabled={busy}
          onClick={() => setNoteOpen((value) => !value)}
          className="rounded-lg border border-white/10 px-2.5 py-1.5 text-[10px] text-muted transition hover:text-ink"
        >
          Note
        </button>
        <button
          disabled={busy}
          onClick={() => onDecide("reject", undefined, note || "Rejected in console")}
          className="rounded-lg border border-white/10 px-2.5 py-1.5 text-[10px] text-red-300/80 transition hover:text-red-300"
        >
          Reject
        </button>
      </div>

      {gate.id === "gate_proposal" && (
        <EmailControls onSend={(email) => onSendProposal(email, option?.id)} />
      )}
    </div>
  );
}

interface Entry {
  key: string;
  time: string;
  name: string;
  color: string;
  text: string;
}

function describe(event: RunEvent): Entry | null {
  const payload = event.payload;
  const base = { key: `${event.run_id}-${event.seq}`, time: timestamp(event.created_at) };
  const entry = (agent: AgentId, text: string): Entry => {
    const meta = agentMeta(agent);
    return { ...base, name: meta.short, color: meta.color, text };
  };
  switch (event.type) {
    case "run.started":
      return entry(
        "orchestrator",
        `Run started · ${payload.stages} stages · ${payload.sources} sources · ${payload.llm_mode} mode`,
      );
    case "stage.started":
      return entry(payload.agent as AgentId, `Started ${payload.title}`);
    case "stage.completed":
      return entry(
        payload.agent as AgentId,
        `Completed ${payload.title}${payload.summary ? ` · ${payload.summary}` : ""}`,
      );
    case "agent.message":
      return entry((payload.agent ?? "orchestrator") as AgentId, String(payload.message ?? ""));
    case "proposal.created": {
      const recommended = (payload.proposals as Array<{ name: string; recommended: boolean }> | undefined)?.find(
        (proposal) => proposal.recommended,
      );
      return entry(
        "strategy",
        `Generated ${payload.proposals?.length ?? 0} proposals · recommended: ${recommended?.name ?? payload.recommended}`,
      );
    }
    case "estimate.ready":
      return entry("engineering", `Estimates ready for ${payload.estimates?.length ?? 0} proposals`);
    case "gate.requested":
      return entry("orchestrator", `Human review requested · ${payload.title}`);
    case "gate.resolved":
      return entry(
        "orchestrator",
        `Decision: ${payload.action}${payload.proposal_id ? ` → ${payload.proposal_id}` : ""}${
          payload.note ? ` · ${payload.note}` : ""
        }`,
      );
    case "gate.revised":
      return entry("orchestrator", `Revision requested · ${payload.note || "no note"}`);
    case "run.completed":
      return entry("orchestrator", `Run completed · ${payload.artifacts} artifacts delivered`);
    case "run.failed":
      return entry("orchestrator", `Run failed · ${payload.error}`);
    case "run.cancelled":
      return entry("orchestrator", `Run cancelled · ${payload.reason}`);
    case "command.received":
      return entry("orchestrator", `You: ${payload.text}`);
    case "command.reply":
      return entry("orchestrator", String(payload.message ?? ""));
    case "mail.sent":
      return entry(
        "orchestrator",
        `Proposal emailed to ${payload.to} · ${payload.proposal_name ?? payload.proposal_id ?? ""}`,
      );
    case "mail.saved":
      return entry("orchestrator", `Proposal saved to outbox (SMTP not configured) · ${payload.to ?? ""}`);
    case "mail.failed":
      return entry("orchestrator", `Proposal email failed · ${payload.detail ?? "unknown error"}`);
    default:
      return null;
  }
}

function Ledger({ events, run }: { events: RunEvent[]; run: RunDetail | null }) {
  const entries = useMemo(
    () => events.map(describe).filter((entry): entry is Entry => Boolean(entry)),
    [events],
  );
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = scroller.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [entries.length]);

  return (
    <div className="px-3 py-3">
      <div className="flex items-center justify-between px-1">
        <SectionLabel>Activity ledger</SectionLabel>
        <span className="font-mono text-[8px] text-muted">{entries.length} events</span>
      </div>
      <div ref={scroller} className="mt-2 max-h-[330px] space-y-1 overflow-y-auto pr-0.5">
        {entries.length === 0 && (
          <p className="rounded-lg border border-dashed border-white/10 p-3 text-[10px] leading-relaxed text-muted">
            {run
              ? "Events will appear here as agents work."
              : "Start a run to see the agent handoff trail."}
          </p>
        )}
        {entries.map((entry) => (
          <div
            key={entry.key}
            className="flex gap-2 rounded-md border-l-2 bg-white/[0.02] py-1.5 pl-2 pr-1.5"
            style={{ borderLeftColor: `${entry.color}99` }}
          >
            <span className="mt-0.5 shrink-0 font-mono text-[8px] text-muted/80">{entry.time}</span>
            <div className="min-w-0">
              <div className="text-[9px] font-semibold" style={{ color: entry.color }}>
                {entry.name}
              </div>
              <p className="mt-0.5 break-words text-[10px] leading-relaxed text-ink/75">{entry.text}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function CommandInput({
  onSend,
  disabled,
}: {
  onSend: (text: string) => Promise<void> | void;
  disabled: boolean;
}) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    const value = text.trim();
    if (!value || busy) return;
    setBusy(true);
    try {
      await onSend(value);
      setText("");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="border-t border-white/[0.06] p-3">
      <div className="rounded-xl border border-white/10 bg-canvas/70 p-2 transition focus-within:border-strategy/60 focus-within:shadow-[0_0_0_3px_rgba(139,92,246,0.12)]">
        <textarea
          rows={2}
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void submit();
            }
          }}
          disabled={disabled}
          placeholder="Ask, approve or request changes…"
          className="w-full resize-none bg-transparent text-[11px] leading-relaxed text-ink placeholder:text-muted/60 focus:outline-none disabled:opacity-50"
        />
        <div className="flex items-center justify-between">
          <span className="text-[8px] text-muted">Enter to send · Shift+Enter for newline</span>
          <button
            onClick={() => void submit()}
            disabled={!text.trim() || busy || disabled}
            className="grid h-6 w-6 place-items-center rounded-md bg-strategy text-white transition hover:brightness-110 disabled:opacity-30"
            aria-label="Send command"
          >
            {busy ? <Loader2 size={11} className="animate-spin" /> : <ArrowUp size={12} />}
          </button>
        </div>
      </div>
    </div>
  );
}

interface Props {
  run: RunDetail | null;
  events: RunEvent[];
  onDecide: Decide;
  onCommand: (text: string) => Promise<void> | void;
  onSendProposal: SendProposal;
  busy: boolean;
}

export function HitlPanel({ run, events, onDecide, onCommand, onSendProposal, busy }: Props) {
  const awaiting = run?.status === "awaiting_decision";
  return (
    <aside className="flex w-full shrink-0 flex-col border-t border-white/[0.06] bg-layer/60 xl:h-full xl:w-[370px] xl:border-l xl:border-t-0">
      <div className="flex items-center justify-between border-b border-white/[0.06] px-4 py-3">
        <div>
          <h2 className="text-[11px] font-semibold uppercase tracking-[0.14em]">HITL Console</h2>
          <p className="mt-0.5 text-[9px] text-muted">Human-in-the-loop prompt console</p>
        </div>
        <span
          className={classNames(
            "inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[9px] font-medium",
            awaiting
              ? "border-hitl/40 bg-hitl/10 text-hitl"
              : "border-white/10 bg-white/[0.03] text-muted",
          )}
        >
          <span
            className={classNames(
              "h-1.5 w-1.5 rounded-full",
              awaiting ? "bg-hitl" : run?.status === "running" ? "animate-pulse bg-ux" : "bg-muted/60",
            )}
          />
          {awaiting ? "Decision needed" : run?.status === "running" ? "Live" : "Standby"}
        </span>
      </div>

      <TokenTracker run={run} />

      <div className="min-h-0 flex-1 overflow-y-auto">
        {run?.gate && (
          <GateCard gate={run.gate} onDecide={onDecide} busy={busy} onSendProposal={onSendProposal} />
        )}
        {(run?.status === "completed" || run?.gate?.id === "gate_demo") && (
          <div className="m-3 rounded-xl border border-white/10 bg-canvas/40 p-3">
            <EmailControls onSend={(email) => onSendProposal(email)} />
          </div>
        )}
        <Ledger events={events} run={run} />
      </div>

      <CommandInput onSend={onCommand} disabled={!run} />
    </aside>
  );
}
