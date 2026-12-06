import { ChevronDown, Cpu, Loader2, Play, Plus } from "lucide-react";
import type { ProjectSummary, RunStatus } from "../types";
import { RunStatusPill } from "./ui";

interface Props {
  projects: ProjectSummary[];
  projectId: string | null;
  onSelectProject: (id: string) => void;
  onNewProject: () => void;
  onRun: () => void;
  runStatus: RunStatus | null;
  running: boolean;
  llmMode: string;
}

export function TopBar({
  projects,
  projectId,
  onSelectProject,
  onNewProject,
  onRun,
  runStatus,
  running,
  llmMode,
}: Props) {
  const awaiting = runStatus === "awaiting_decision";
  const locked = running || awaiting;
  return (
    <header className="flex h-14 shrink-0 items-center gap-2.5 border-b border-white/[0.06] bg-canvas/90 px-3 backdrop-blur md:px-4">
      <div className="flex items-center gap-2.5">
        <div className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-strategy to-ux text-sm font-black text-canvas shadow-glow-violet">
          ◈
        </div>
        <div className="hidden sm:block">
          <div className="text-[13px] font-semibold leading-none tracking-tight">AgentForge</div>
          <div className="mt-1 text-[10px] leading-none text-muted">Multi-agent product design</div>
        </div>
      </div>

      <div className="mx-1 hidden h-6 w-px bg-white/10 sm:block" />

      <div className="relative min-w-0">
        <select
          value={projectId ?? ""}
          onChange={(event) => onSelectProject(event.target.value)}
          className="h-8 w-[150px] appearance-none truncate rounded-lg border border-white/10 bg-layer pl-2.5 pr-7 text-xs text-ink outline-none transition focus:border-strategy/60 sm:w-[210px]"
          aria-label="Select project"
        >
          {projects.length === 0 && <option value="">No projects yet</option>}
          {projects.map((project) => (
            <option key={project.id} value={project.id} className="bg-layer">
              {project.name}
            </option>
          ))}
        </select>
        <ChevronDown size={12} className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-muted" />
      </div>

      <button
        onClick={onNewProject}
        className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-white/10 px-2.5 text-xs text-muted transition hover:border-white/20 hover:text-ink"
      >
        <Plus size={14} />
        <span className="hidden md:inline">New project</span>
      </button>

      <div className="flex-1" />

      {runStatus && <RunStatusPill status={runStatus} />}

      <span className="hidden items-center gap-1.5 rounded-md border border-white/10 bg-layer px-2 py-1 text-[10px] text-muted sm:inline-flex">
        <Cpu size={11} />
        {llmMode === "live" ? "Live LLM" : "Mock LLM"}
      </span>

      <button
        onClick={onRun}
        disabled={locked || !projectId}
        title={awaiting ? "Resolve the pending decision first" : running ? "A run is already in progress" : "Run the multi-agent pipeline"}
        className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-strategy px-3 text-xs font-semibold text-white shadow-glow-violet transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {running ? <Loader2 size={14} className="animate-spin" /> : <Play size={13} fill="currentColor" />}
        <span className="hidden sm:inline">{running ? "Running" : awaiting ? "Resolve gate" : "Run pipeline"}</span>
      </button>
    </header>
  );
}
