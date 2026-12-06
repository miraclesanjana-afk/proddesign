import { ExternalLink, MonitorPlay } from "lucide-react";
import { previewUrl } from "../api";
import type { RunDetail } from "../types";

export function MockupPreview({ run }: { run: RunDetail | null }) {
  const ready = Boolean(run?.demo);
  if (!run || !ready) {
    return (
      <div className="dot-grid flex flex-1 items-center justify-center p-6">
        <div className="max-w-sm text-center">
          <div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl bg-ux/10 text-ux">
            <MonitorPlay size={22} />
          </div>
          <h2 className="text-sm font-semibold tracking-tight">The product mockup appears here</h2>
          <p className="mt-2 text-[11px] leading-relaxed text-muted">
            Once the Demo &amp; Validation agent assembles the bundle, this tab renders the interactive
            preview of the accepted proposal.
          </p>
          <div className="mt-4 flex items-center justify-center gap-1.5 text-[9px] text-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-muted/60" />
            Waiting for the demo stage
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
