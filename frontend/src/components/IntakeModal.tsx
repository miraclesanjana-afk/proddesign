import { AlertTriangle, Loader2, Sparkles, X } from "lucide-react";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { api } from "../api";
import { parseList } from "../lib/format";
import type { RunDetail } from "../types";

const INPUT =
  "w-full rounded-lg border border-white/10 bg-canvas/60 px-3 py-2 text-xs text-ink placeholder:text-muted/50 outline-none transition focus:border-strategy/60 focus:shadow-[0_0_0_3px_rgba(139,92,246,0.10)]";

function Field({
  label,
  hint,
  required,
  children,
}: {
  label: string;
  hint?: string;
  required?: boolean;
  children: ReactNode;
}) {
  return (
    <label className="block">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-[10px] font-medium uppercase tracking-wider text-ink/80">
          {label}
          {required && <span className="ml-0.5 text-strategy">*</span>}
        </span>
        {hint && <span className="text-[9px] text-muted">{hint}</span>}
      </div>
      <div className="mt-1.5">{children}</div>
    </label>
  );
}

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated: (run: RunDetail, projectId: string) => void;
}

export function IntakeModal({ open, onClose, onCreated }: Props) {
  const [name, setName] = useState("");
  const [requirements, setRequirements] = useState("");
  const [tools, setTools] = useState("");
  const [tech, setTech] = useState("");
  const [apis, setApis] = useState("");
  const [dataSources, setDataSources] = useState("");
  const [sourceText, setSourceText] = useState("");
  const [sourceLabel, setSourceLabel] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    const handler = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handler);
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", handler);
      document.body.style.overflow = previous;
    };
  }, [open, onClose]);

  if (!open) return null;

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!name.trim() || requirements.trim().length < 10) {
      setError("A project name and at least a short paragraph of requirements are required.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const project = await api.createProject({
        name: name.trim(),
        brief: {
          business_requirements: requirements.trim(),
          tools_inventory: parseList(tools),
          target_technology: parseList(tech),
          required_apis: parseList(apis),
          data_sources: parseList(dataSources),
        },
      });
      if (sourceText.trim()) {
        await api.addSource(project.id, {
          kind: "text",
          label: sourceLabel.trim() || "Pasted source material",
          content: sourceText.trim(),
        });
      }
      const run = await api.startRun(project.id);
      setName("");
      setRequirements("");
      setTools("");
      setTech("");
      setApis("");
      setDataSources("");
      setSourceText("");
      setSourceLabel("");
      onCreated(run, project.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the project");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/60 p-3 backdrop-blur-sm sm:p-6"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <form
        onSubmit={submit}
        className="my-auto w-full max-w-[720px] animate-fade-up rounded-2xl border border-white/10 bg-layer shadow-panel"
      >
        <div className="flex items-start justify-between gap-4 border-b border-white/[0.06] p-5">
          <div>
            <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-strategy">
              <Sparkles size={13} />
              New design run
            </div>
            <h2 className="mt-1 text-base font-semibold tracking-tight">Brief the agent team</h2>
            <p className="mt-1 text-[11px] leading-relaxed text-muted">
              Five inputs go in. Proposals, estimates, a RAG source plan, the workflow and a demo come out.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-muted transition hover:text-ink"
            aria-label="Close"
          >
            <X size={16} />
          </button>
        </div>

        <div className="space-y-4 p-5">
          <Field label="Project name" required>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              className={INPUT}
              placeholder="e.g. Aurora HVAC Field Ops"
              maxLength={120}
            />
          </Field>

          <Field label="Business requirements" hint="the problem, users and outcomes" required>
            <textarea
              value={requirements}
              onChange={(event) => setRequirements(event.target.value)}
              rows={4}
              className={INPUT}
              placeholder="Describe the business, the current pain, who uses the product and what success looks like…"
            />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Tools they possess" hint="comma separated">
              <input
                value={tools}
                onChange={(event) => setTools(event.target.value)}
                className={INPUT}
                placeholder="Salesforce, Jira, Slack, QuickBooks"
              />
            </Field>
            <Field label="Technology needed" hint="comma separated">
              <input
                value={tech}
                onChange={(event) => setTech(event.target.value)}
                className={INPUT}
                placeholder="Python, FastAPI, React, PostgreSQL"
              />
            </Field>
            <Field label="APIs needed" hint="comma separated">
              <input
                value={apis}
                onChange={(event) => setApis(event.target.value)}
                className={INPUT}
                placeholder="Stripe, Twilio, internal CRM API"
              />
            </Field>
            <Field label="Source of data" hint="one per line or comma separated">
              <textarea
                value={dataSources}
                onChange={(event) => setDataSources(event.target.value)}
                rows={2}
                className={INPUT}
                placeholder="Dispatch SOPs (PDF)&#10;Historical work orders (CSV)"
              />
            </Field>
          </div>

          <div className="rounded-xl border border-white/[0.06] bg-canvas/30 p-3">
            <Field label="Grounding material" hint="optional · pasted text">
              <input
                value={sourceLabel}
                onChange={(event) => setSourceLabel(event.target.value)}
                className={`${INPUT} mb-2`}
                placeholder="Source label, e.g. Discovery notes"
                maxLength={160}
              />
              <textarea
                value={sourceText}
                onChange={(event) => setSourceText(event.target.value)}
                rows={3}
                className={INPUT}
                placeholder="Paste notes, policies, API constraints or excerpts. They are chunked and retrieved with BM25 so proposals can cite them."
              />
            </Field>
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-[10px] leading-relaxed text-red-200">
              <AlertTriangle size={13} className="mt-0.5 shrink-0" />
              {error}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.06] p-5">
          <p className="text-[9px] text-muted">The pipeline pauses twice for human approval.</p>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-white/10 px-3 py-2 text-[11px] text-muted transition hover:text-ink"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center gap-2 rounded-lg bg-strategy px-4 py-2 text-[11px] font-semibold text-white shadow-glow-violet transition hover:brightness-110 disabled:opacity-50"
            >
              {busy ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />}
              {busy ? "Starting agents…" : "Create & run pipeline"}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
