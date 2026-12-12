import type {
  EmailProposalResult,
  Meta,
  Project,
  ProjectDetail,
  ProjectSummary,
  RunDetail,
  RunEvent,
} from "./types";

const BASE = "/api";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // keep the status text
    }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  meta: () => request<Meta>("/meta"),
  projects: () => request<ProjectSummary[]>("/projects"),
  project: (id: string) => request<ProjectDetail>(`/projects/${id}`),
  createProject: (payload: { name: string; brief: Record<string, unknown> }) =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify(payload) }),
  addSource: (projectId: string, payload: { kind: string; label: string; content: string }) =>
    request<{ id: string }>(`/projects/${projectId}/sources`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  startRun: (projectId: string) =>
    request<RunDetail>(`/projects/${projectId}/runs`, { method: "POST" }),
  run: (runId: string) => request<RunDetail>(`/runs/${runId}`),
  decide: (
    runId: string,
    payload: { gate: string; action: "accept" | "revise" | "reject"; proposal_id?: string | null; note?: string },
  ) =>
    request<RunDetail>(`/runs/${runId}/decision`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  command: (runId: string, text: string) =>
    request<{ reply: string; run: RunDetail }>(`/runs/${runId}/commands`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  emailProposal: (runId: string, payload: { to?: string | null; proposal_id?: string | null }) =>
    request<EmailProposalResult>(`/runs/${runId}/email-proposal`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  artifact: async (runId: string, name: string): Promise<string> => {
    const response = await fetch(`${BASE}/runs/${runId}/artifacts/${name}`);
    if (!response.ok) throw new Error(`Artifact unavailable (${response.status})`);
    return response.text();
  },
};

export function eventsUrl(runId: string, after = 0): string {
  return `${BASE}/runs/${runId}/events?after=${after}`;
}

export function previewUrl(runId: string): string {
  return `${BASE}/runs/${runId}/preview`;
}

export function artifactUrl(runId: string, name: string): string {
  return `${BASE}/runs/${runId}/artifacts/${name}`;
}

export type { RunEvent };
