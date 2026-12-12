import { AlertTriangle, ExternalLink, MonitorPlay } from "lucide-react";
import { previewUrl } from "../api";
import type { RunDetail } from "../types";

function emptyState(run: RunDetail | null): { title: string; body: string; hint: string; failed: boolean } {
  if (!run) {
    return {
      title: "The product mockup appears here",
      body: "Start the pipeline and the agents will design proposals from your brief. Once a proposal is accepted, this tab renders the interactive demo built from it.",
      hint: "No run yet — click “Run pipeline”",
      failed: false,
    };
  }
  if (run.status === "failed" || run.error) {
    return {
      title: "This run failed before the demo was built",
      body: run.error ?? "The run stopped unexpectedly. Start a new run to try again.",
      hint: "Check the activity ledger, then start a new run",
      failed: true,
    };
  }
  if (run.gate?.id === "gate_proposal") {
    return {
      title: "Accept a proposal to continue to the demo",
      body: "The agents have generated design proposals and are waiting for your decision in the HITL panel on the right. Accept one and the pipeline resumes — UX, architecture, workflow and this interactive demo are built from the accepted proposal.",
      hint: "Waiting for your proposal decision",
      failed: false,
    };
  }
  if (run.status === "cancelled") {
    return {
      title: "This run was cancelled",
      body: "The demo is only built for accepted proposals. Start a new run and accept a proposal at the review gate to reach the demo stage.",
      hint: "Start a new run to continue",
      failed: false,
    };
  }
  const active = run.stages.find((stage) => stage.status === "active" || stage.status === "awaiting");
  if (run.status === "running" || run.status === "queued") {
    return {
      title: "The demo is being built",
      body: active
        ? `The agents are currently on “${active.title}”. The interactive demo is assembled by the Demo & Validation agent from the accepted proposal and will appear here automatically.`
        : "The agents are working through the pipeline. The interactive demo will appear here automatically once the demo stage completes.",
      hint: active ? `Working on: ${active.title}` : "Pipeline running…",
      failed: false,
    };
  }
  if (run.gate?.id === "gate_demo") {
    return {
      title: "Demo ready for review",
      body: "The demo bundle has been built. Refresh the run or reopen this tab to view the interactive preview, then accept it in the HITL panel.",
      hint: "Demo built — awaiting your sign-off",
      failed: false,
    };
  }
  return {
    title: "The product mockup appears here",
    body: "Once the Demo & Validation agent assembles the bundle, this tab renders the interactive preview of the accepted proposal.",
    hint: "Waiting for the demo stage",
    failed: false,
  };
}

export function MockupPreview({ run }: { run: RunDetail | null }) {
  const ready = Boolean(run?.demo);
  if (!run || !ready) {
    const state = emptyState(run);
    return (
      <div className="dot-grid flex flex-1 items-center justify-center p-6">
        <div className="max-w-sm text-center">
          <div
            className={`mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl ${
              state.failed ? "bg-red-500/10 text-red-300" : "bg-ux/10 text-ux"
            }`}
          >
            {state.failed ? <AlertTriangle size={22} /> : <MonitorPlay size={22} />}
          </div>
          <h2 className="text-sm font-semibold tracking-tight">{state.title}</h2>
          <p className="mt-2 text-[11px] leading-relaxed text-muted">{state.body}</p>
          <div className="mt-4 flex items-center justify-center gap-1.5 text-[9px] text-muted">
            <span className={`h-1.5 w-1.5 rounded-full ${state.failed ? "bg-red-400" : "bg-muted/60"}`} />
            {state.hint}
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="flex min-h-[520px] flex-1 flex-col p-3">
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-white/10 bg-layer shadow-panel">
        <div className="flex items-center gap-2 border-b border-white/[0.06] px-3 py-2">
          <div className="flex gap-1.5">
            <span className="h-2 w-2 rounded-full bg-red-400/70" />
            <span className="h-2 w-2 rounded-full bg-hitl/70" />
            <span className="h-2 w-2 rounded-full bg-eng/70" />
          </div>
          <div className="mx-auto flex h-5 max-w-[300px] flex-1 items-center justify-center truncate rounded-md bg-canvas/60 px-2 font-mono text-[9px] text-muted">
            agentforge / runs / {run.id.slice(0, 12)} / demo
          </div>
          <a
            href={previewUrl(run.id)}
            target="_blank"
            rel="noreferrer"
            className="text-muted transition hover:text-ink"
            title="Open preview in a new tab"
          >
            <ExternalLink size={12} />
          </a>
        </div>
        <iframe
          title="Generated product demo"
          src={previewUrl(run.id)}
          sandbox="allow-scripts"
          className="min-h-[460px] flex-1 bg-canvas"
        />
      </div>
      <p className="mt-2 px-1 text-[9px] text-muted">{run.demo?.summary}</p>
    </div>
  );
}
