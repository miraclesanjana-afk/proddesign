import { Check, Copy, Download, ExternalLink, FileText, X } from "lucide-react";
import { useEffect, useState } from "react";
import { api, artifactUrl } from "../api";
import { agentMeta } from "../lib/agents";
import { classNames } from "../lib/format";
import type { RunDetail } from "../types";
import { AgentAvatar } from "./AgentAvatar";
import { ProgressBar, SectionLabel, Spinner } from "./ui";

interface Props {
  run: RunDetail;
  stageId: string;
  onClose: () => void;
  onOpenPreview: () => void;
}

export function InspectorDrawer({ run, stageId, onClose, onOpenPreview }: Props) {
  const stage = run.graph.nodes.find((node) => node.id === stageId);
  const [selected, setSelected] = useState<string | null>(stage?.artifacts[0] ?? null);
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const next = run.graph.nodes.find((node) => node.id === stageId);
    setSelected(next?.artifacts[0] ?? null);
    // Only reset when the inspected stage changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stageId]);

  useEffect(() => {
    if (!selected) {
      setContent("");
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .artifact(run.id, selected)
      .then((text) => {
        if (!cancelled) setContent(text);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load the artifact");
          setContent("");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [run.id, selected]);

  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  if (!stage) return null;
  const meta = agentMeta(stage.agent);
  const isHtml = Boolean(selected?.endsWith(".html"));

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard may be blocked; the download link still works.
    }
  };

  return (
    <>
      <div className="fixed inset-0 z-30 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <aside className="fixed inset-y-0 right-0 z-40 flex w-full max-w-[640px] animate-slide-in flex-col border-l border-white/10 bg-layer shadow-panel">
        <header className="border-b border-white/[0.06] p-4">
          <div className="flex items-start gap-3">
            <AgentAvatar
              agent={stage.agent}
              status={stage.status === "active" ? "thinking" : stage.status === "awaiting" ? "awaiting" : "idle"}
              size={36}
            />
            <div className="min-w-0 flex-1">
              <div
                className="flex items-center gap-2 text-[9px] font-semibold uppercase tracking-wider"
                style={{ color: meta.color }}
              >
                {meta.name}
                <span className="text-muted">·</span>
                <span className="font-mono font-normal normal-case text-muted">{stage.status}</span>
              </div>
              <h2 className="mt-0.5 truncate text-sm font-semibold">{stage.title}</h2>
              <p className="mt-1 text-[10px] leading-relaxed text-muted">
                {stage.summary || "This stage has no summary yet."}
              </p>
            </div>
            <button onClick={onClose} className="rounded-md p-1 text-muted transition hover:text-ink" aria-label="Close inspector">
              <X size={15} />
            </button>
          </div>
          {stage.confidence != null && (
            <div className="mt-2 flex items-center gap-2 text-[9px] text-muted">
              Confidence
              <div className="w-24">
                <ProgressBar value={stage.confidence} color={meta.color} height={3} />
              </div>
              <span className="font-mono">{Math.round(stage.confidence * 100)}%</span>
            </div>
          )}
        </header>

        <div className="flex min-h-0 flex-1">
          <div className="flex w-[170px] shrink-0 flex-col border-r border-white/[0.06] p-2">
            <div className="px-1 py-1.5">
              <SectionLabel>Artifacts</SectionLabel>
            </div>
            <div className="min-h-0 flex-1 space-y-0.5 overflow-y-auto">
              {stage.artifacts.length === 0 && (
                <p className="px-1 py-2 text-[9px] leading-relaxed text-muted">
                  No artifacts yet. This stage has not completed.
                </p>
              )}
              {stage.artifacts.map((name) => (
                <button
                  key={name}
                  onClick={() => setSelected(name)}
                  className={classNames(
                    "flex w-full items-center gap-1.5 rounded-md px-1.5 py-1.5 text-left text-[9px] transition",
                    selected === name
                      ? "bg-white/[0.07] text-ink"
                      : "text-muted hover:bg-white/[0.03] hover:text-ink",
                  )}
                >
                  <FileText size={10} className="shrink-0" />
                  <span className="truncate">{name.split("/").slice(1).join("/") || name}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="flex min-w-0 flex-1 flex-col">
            <div className="flex items-center gap-1.5 border-b border-white/[0.06] px-3 py-2">
              <span className="truncate font-mono text-[9px] text-muted">
                {selected ?? "No artifact selected"}
              </span>
              <div className="ml-auto flex items-center gap-1">
                {isHtml && (
                  <button
                    onClick={onOpenPreview}
                    className="inline-flex items-center gap-1 rounded border border-white/10 px-1.5 py-1 text-[8px] text-muted transition hover:text-ink"
                  >
                    <ExternalLink size={9} />
                    Preview
                  </button>
                )}
                {selected && (
                  <button
                    onClick={() => void copy()}
                    className="inline-flex items-center gap-1 rounded border border-white/10 px-1.5 py-1 text-[8px] text-muted transition hover:text-ink"
                  >
                    {copied ? <Check size={9} /> : <Copy size={9} />}
                    {copied ? "Copied" : "Copy"}
                  </button>
                )}
                {selected && (
                  <a
                    href={`${artifactUrl(run.id, selected)}?download=1`}
                    download={selected.split("/").pop()}
                    className="inline-flex items-center gap-1 rounded border border-white/10 px-1.5 py-1 text-[8px] text-muted transition hover:text-ink"
                  >
                    <Download size={9} />
                    Download
                  </a>
                )}
              </div>
            </div>

            <div className="min-h-0 flex-1 overflow-auto p-3">
              {loading ? (
                <div className="flex items-center gap-2 text-[10px] text-muted">
                  <Spinner />
                  Loading artifact…
                </div>
              ) : error ? (
                <p className="text-[10px] text-red-300">{error}</p>
              ) : selected ? (
                <pre className="whitespace-pre-wrap break-words font-mono text-[9.5px] leading-relaxed text-ink/80">
                  {content}
                </pre>
              ) : (
                <p className="text-[10px] text-muted">Select an artifact to inspect it.</p>
              )}
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
