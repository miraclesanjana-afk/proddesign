import { AlertTriangle, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { AgentSidebar } from "./components/AgentSidebar";
import { CenterStage } from "./components/CenterStage";
import { HitlPanel } from "./components/HitlPanel";
import { InspectorDrawer } from "./components/InspectorDrawer";
import { IntakeModal } from "./components/IntakeModal";
import { TopBar } from "./components/TopBar";
import { useRunStream } from "./hooks";
import type { AgentId, ProjectSummary, RunDetail, RunEvent } from "./types";

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong";
}

export default function App() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState<string | null>(null);
  const [run, setRun] = useState<RunDetail | null>(null);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<AgentId | null>(null);
  const [inspectStage, setInspectStage] = useState<string | null>(null);
  const [tab, setTab] = useState<"graph" | "mockup">("graph");
  const [intakeOpen, setIntakeOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);

  const addEvent = useCallback((event: RunEvent) => {
    setEvents((previous) =>
      previous.some((item) => item.seq === event.seq) ? previous : [...previous, event].slice(-600),
    );
  }, []);
  useRunStream(run?.id ?? null, addEvent);

  const refreshProjects = useCallback(async (): Promise<ProjectSummary[]> => {
    try {
      const items = await api.projects();
      setProjects(items);
      return items;
    } catch (err) {
      setError(errorMessage(err));
      return [];
    }
  }, []);

  const openProject = useCallback(async (id: string) => {
    setProjectId(id);
    setSelectedAgent(null);
    setInspectStage(null);
    setTab("graph");
    setError(null);
    try {
      const project = await api.project(id);
      setEvents([]);
      const latest = project.runs[0];
      setRun(latest ? await api.run(latest.id) : null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const items = await refreshProjects();
        if (!cancelled && items.length > 0) await openProject(items[0].id);
      } finally {
        if (!cancelled) setLoaded(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [refreshProjects, openProject]);

  const runId = run?.id ?? null;
  const runStatus = run?.status ?? null;

  const demoAutoSwitchedFor = useRef<string | null>(null);

  // Show the demo as soon as it exists (once per run), so finishing a
  // proposal acceptance never leaves the user staring at the graph tab.
  useEffect(() => {
    if (run?.demo && demoAutoSwitchedFor.current !== run.id) {
      demoAutoSwitchedFor.current = run.id;
      setTab("mockup");
    }
  }, [run?.demo, run?.id]);

  useEffect(() => {
    if (!runId || !runStatus || !["queued", "running", "awaiting_decision"].includes(runStatus)) return;
    const timer = window.setInterval(() => {
      api
        .run(runId)
        .then(setRun)
        .catch(() => undefined);
    }, 1800);
    return () => window.clearInterval(timer);
  }, [runId, runStatus]);

  useEffect(() => {
    if (runStatus) void refreshProjects();
  }, [runStatus, refreshProjects]);

  const startRun = async () => {
    if (!projectId) {
      setIntakeOpen(true);
      return;
    }
    setStarting(true);
    setError(null);
    try {
      const detail = await api.startRun(projectId);
      setRun(detail);
      setEvents([]);
      setTab("graph");
      await refreshProjects();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setStarting(false);
    }
  };

  const handleDecide = async (
    action: "accept" | "revise" | "reject",
    proposalId?: string,
    note?: string,
  ) => {
    if (!run?.gate) return;
    setBusy(true);
    setError(null);
    try {
      const detail = await api.decide(run.id, {
        gate: run.gate.id,
        action,
        proposal_id: proposalId ?? null,
        note: note ?? "",
      });
      setRun(detail);
      await refreshProjects();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleSendProposal = async (email: string, proposalId?: string) => {
    if (!run) throw new Error("No active run to email a proposal from.");
    return api.emailProposal(run.id, { to: email, proposal_id: proposalId ?? null });
  };

  const handleCommand = async (text: string) => {
    if (!run) return;
    try {
      const result = await api.command(run.id, text);
      setRun(result.run);
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const handleCreated = (detail: RunDetail, newProjectId: string) => {
    setIntakeOpen(false);
    setProjectId(newProjectId);
    setRun(detail);
    setEvents([]);
    setTab("graph");
    void refreshProjects();
  };

  const selectAgent = (agent: AgentId) => {
    setSelectedAgent((current) => (current === agent ? null : agent));
  };

  const runActive = starting || run?.status === "running" || run?.status === "queued";

  if (!loaded) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 animate-pulse rounded-xl bg-gradient-to-br from-strategy to-ux shadow-glow-violet" />
          <p className="text-xs text-muted">Connecting to AgentForge…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <TopBar
        projects={projects}
        projectId={projectId}
        onSelectProject={(id) => void openProject(id)}
        onNewProject={() => setIntakeOpen(true)}
        onRun={() => void startRun()}
        runStatus={runStatus}
        running={runActive}
        llmMode={run?.llm_mode ?? "mock"}
      />

      <div className="flex min-h-0 flex-1 flex-col xl:h-[calc(100vh-3.5rem)] xl:flex-row xl:overflow-hidden">
        <AgentSidebar
          agents={run?.agents ?? {}}
          collapsed={sidebarCollapsed}
          onToggleCollapsed={() => setSidebarCollapsed((value) => !value)}
          selectedAgent={selectedAgent}
          onSelectAgent={selectAgent}
          llmMode={run?.llm_mode ?? "mock"}
          tokensIn={run?.tokens_in ?? 0}
          tokensOut={run?.tokens_out ?? 0}
          costUsd={run?.cost_usd ?? 0}
        />
        <CenterStage
          run={run}
          tab={tab}
          onTabChange={setTab}
          events={events}
          selectedAgent={selectedAgent}
          onInspect={setInspectStage}
          onStart={() => void startRun()}
          starting={starting}
        />
        <HitlPanel
          run={run}
          events={events}
          onDecide={(action, proposalId, note) => void handleDecide(action, proposalId, note)}
          onCommand={handleCommand}
          onSendProposal={handleSendProposal}
          busy={busy}
        />
      </div>

      <IntakeModal open={intakeOpen} onClose={() => setIntakeOpen(false)} onCreated={handleCreated} />

      {inspectStage && run && (
        <InspectorDrawer
          run={run}
          stageId={inspectStage}
          onClose={() => setInspectStage(null)}
          onOpenPreview={() => {
            setInspectStage(null);
            setTab("mockup");
          }}
        />
      )}

      {error && (
        <div className="fixed bottom-4 left-4 z-50 flex max-w-md items-start gap-2 rounded-lg border border-red-500/40 bg-[#2a1215] px-3 py-2 text-xs text-red-200 shadow-panel">
          <AlertTriangle size={14} className="mt-0.5 shrink-0" />
          <span className="flex-1 leading-relaxed">{error}</span>
          <button onClick={() => setError(null)} className="text-red-300/70 transition hover:text-red-200">
            <X size={13} />
          </button>
        </div>
      )}
    </div>
  );
}
