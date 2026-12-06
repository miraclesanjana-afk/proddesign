"""Multi-agent orchestration: checkpointed stages, human gates and run lifecycle."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from .agents import DemoAgent, EngineeringAgent, ResearchAgent, StrategyAgent, UXAgent
from .config import Settings
from .database import Database, now_iso
from .events import EventBus
from .llm import LLMClient
from .runtime import AGENT_META, RunContext

STAGES: list[dict[str, Any]] = [
    {"id": "research", "title": "Knowledge Intake & Source Research", "agent": "research", "handler": "research"},
    {"id": "normalize", "title": "PRD & Requirement Synthesis", "agent": "strategy", "handler": "normalize"},
    {"id": "propose", "title": "Three Business Design Proposals", "agent": "strategy", "handler": "propose"},
    {"id": "estimate", "title": "Effort, Cost & Timeline Estimates", "agent": "engineering", "handler": "estimate"},
    {"id": "gate_proposal", "title": "Proposal Review", "agent": "orchestrator", "gate": True},
    {"id": "rag_plan", "title": "RAG Source Design", "agent": "research", "handler": "rag_plan"},
    {"id": "ux", "title": "UX Flows & Wireframes", "agent": "ux", "handler": "design"},
    {"id": "architecture", "title": "Solution Architecture & Contracts", "agent": "engineering", "handler": "architecture"},
    {"id": "workflow", "title": "End-to-End Workflow & Backlog", "agent": "engineering", "handler": "workflow"},
    {"id": "demo", "title": "Interactive Demo Build", "agent": "demo", "handler": "build"},
    {"id": "validate", "title": "Validation & Quality Gate", "agent": "demo", "handler": "validate"},
    {"id": "gate_demo", "title": "Demo Review", "agent": "orchestrator", "gate": True},
]

AGENT_CLASSES = {
    "strategy": StrategyAgent,
    "research": ResearchAgent,
    "ux": UXAgent,
    "engineering": EngineeringAgent,
    "demo": DemoAgent,
}


def _initial_state(project: dict[str, Any], llm_mode: str) -> dict[str, Any]:
    stages = [
        {
            "id": spec["id"],
            "title": spec["title"],
            "agent": spec["agent"],
            "gate": bool(spec.get("gate")),
            "status": "pending",
            "summary": "",
            "confidence": None,
            "artifacts": [],
        }
        for spec in STAGES
    ]
    agents = {
        key: {"status": "idle", "message": "", "tokens_in": 0, "tokens_out": 0, "confidence": 0.0}
        for key in AGENT_META
    }
    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "brief": project["brief"],
        "llm_mode": llm_mode,
        "stage_index": 0,
        "stages": stages,
        "agents": agents,
        "prd": None,
        "evidence": [],
        "chunk_count": 0,
        "proposals": [],
        "recommendation_note": "",
        "estimates": [],
        "accepted_proposal_id": None,
        "rag_pack": None,
        "ux": None,
        "architecture": None,
        "workflow": None,
        "demo": None,
        "validation": None,
        "decisions": {},
        "gate": None,
        "metrics": {
            "started_at": now_iso(),
            "finished_at": None,
            "cost_usd": 0.0,
            "efficiency": 0.0,
        },
        "artifacts": [],
        "error": None,
    }


def _accepted(state: dict[str, Any]) -> dict[str, Any] | None:
    proposal_id = state.get("accepted_proposal_id")
    for proposal in state.get("proposals", []):
        if proposal["id"] == proposal_id:
            return proposal
    return None


def _estimate_for(state: dict[str, Any], proposal_id: str | None) -> dict[str, Any] | None:
    for estimate in state.get("estimates", []):
        if estimate["proposal_id"] == proposal_id:
            return estimate
    return None


def build_graph(state: dict[str, Any]) -> dict[str, Any]:
    stages = state.get("stages", [])
    nodes = [
        {
            "id": stage["id"],
            "title": stage["title"],
            "agent": stage["agent"],
            "status": stage["status"],
            "summary": stage.get("summary", ""),
            "confidence": stage.get("confidence"),
            "artifacts": stage.get("artifacts", []),
            "gate": stage.get("gate", False),
        }
        for stage in stages
    ]
    edges = []
    for index in range(1, len(stages)):
        previous = stages[index - 1]
        current = stages[index]
        edges.append(
            {
                "id": f"edge-{previous['id']}-{current['id']}",
                "source": previous["id"],
                "target": current["id"],
                "active": current["status"] in {"active", "awaiting"}
                or previous["status"] == "done",
            }
        )
    return {"nodes": nodes, "edges": edges}


class Orchestrator:
    def __init__(self, db: Database, bus: EventBus, llm: LLMClient, settings: Settings) -> None:
        self.db = db
        self.bus = bus
        self.llm = llm
        self.settings = settings
        self.tasks: dict[str, asyncio.Task[None]] = {}

    # --------------------------------------------------------------- lifecycle
    async def start_run(self, project_id: str) -> dict[str, Any]:
        project = self.db.get_project(project_id)
        if not project:
            raise ValueError("Project not found")
        state = _initial_state(project, self.llm.mode)
        run = self.db.create_run(project_id, state)
        ctx = self._context(run["id"])
        ctx.emit(
            "run.started",
            project=project["name"],
            llm_mode=self.llm.mode,
            stages=len(STAGES),
            sources=len(ctx.sources),
        )
        ctx.persist(status="queued")
        self._spawn(run["id"])
        return self.get_run_detail(run["id"])  # type: ignore[return-value]

    async def resume(self, run_id: str) -> None:
        task = self.tasks.get(run_id)
        if task and not task.done():
            try:
                await task
            except Exception:
                pass
        self._spawn(run_id)

    async def recover(self) -> None:
        """Resume runs interrupted by a server restart."""
        for run in self.db.list_runs():
            if run["status"] in {"running", "queued"}:
                self._spawn(run["id"])

    def _spawn(self, run_id: str) -> None:
        existing = self.tasks.get(run_id)
        if existing and not existing.done():
            return
        task = asyncio.create_task(self._execute(run_id), name=f"run-{run_id}")
        self.tasks[run_id] = task

        def _cleanup(done: asyncio.Task[None]) -> None:
            if self.tasks.get(run_id) is done:
                self.tasks.pop(run_id, None)

        task.add_done_callback(_cleanup)

    def _context(self, run_id: str) -> RunContext:
        run = self.db.get_run(run_id)
        if not run:
            raise KeyError(f"Run {run_id} not found")
        project = self.db.get_project(run["project_id"])
        sources = self.db.list_sources(run["project_id"]) if project else []
        return RunContext(
            run_id=run_id,
            state=run["state"],
            db=self.db,
            bus=self.bus,
            llm=self.llm,
            settings=self.settings,
            sources=sources,
        )

    async def _execute(self, run_id: str) -> None:
        try:
            ctx = self._context(run_id)
            ctx.db.update_run(run_id, status="running")
            while ctx.state["stage_index"] < len(STAGES):
                index = ctx.state["stage_index"]
                spec = STAGES[index]
                stage = ctx.state["stages"][index]
                stage["status"] = "active"
                ctx.set_agent(spec["agent"], "thinking", f"Working on: {spec['title']}")
                ctx.emit(
                    "stage.started",
                    stage=spec["id"],
                    title=spec["title"],
                    agent=spec["agent"],
                    index=index,
                    total=len(STAGES),
                )
                ctx.persist(status="running", stage=spec["id"])
                if spec.get("gate"):
                    await self._open_gate(ctx, index, spec)
                    return
                agent = AGENT_CLASSES[spec["agent"]](ctx)
                await getattr(agent, spec["handler"])()
                stage["status"] = "done"
                ctx.state["stage_index"] = index + 1
                ctx.persist(status="running", stage=spec["id"])
                ctx.emit(
                    "stage.completed",
                    stage=spec["id"],
                    title=spec["title"],
                    agent=spec["agent"],
                    summary=stage.get("summary", ""),
                    confidence=stage.get("confidence"),
                )
            await self._finalize(ctx)
        except Exception as exc:  # noqa: BLE001 - a failed run must not kill the server
            message = f"{type(exc).__name__}: {exc}"
            try:
                run = self.db.get_run(run_id)
                state = run["state"] if run else {}
                state["error"] = message
                for stage in state.get("stages", []):
                    if stage.get("status") == "active":
                        stage["status"] = "failed"
                self.db.update_run(run_id, state=state, status="failed", error=message)
                self._emit_raw(run_id, "run.failed", {"error": message})
            except Exception:
                pass

    def _emit_raw(self, run_id: str, event_type: str, payload: dict[str, Any]) -> None:
        event = self.db.add_event(run_id, event_type, payload)
        self.bus.publish(run_id, event)

    # -------------------------------------------------------------------- gates
    def _gate_options(self, ctx: RunContext, gate_id: str) -> list[dict[str, Any]]:
        state = ctx.state
        if gate_id == "gate_proposal":
            options = []
            for proposal in state.get("proposals", []):
                estimate = _estimate_for(state, proposal["id"])
                if estimate:
                    meta = (
                        f"{estimate['timeline_weeks']} wks · "
                        f"${estimate['cost_low']:,.0f}–${estimate['cost_high']:,.0f} · "
                        f"{proposal['overall']}/100"
                    )
                else:
                    meta = f"{proposal['overall']}/100"
                options.append(
                    {
                        "id": proposal["id"],
                        "label": proposal["name"],
                        "description": proposal["tagline"],
                        "meta": meta,
                        "recommended": proposal["recommended"],
                    }
                )
            return options
        validation = state.get("validation") or {}
        return [
            {
                "id": "accept",
                "label": "Accept demo",
                "description": "The demo reflects the accepted proposal and is ready for handoff.",
                "meta": f"{validation.get('passed', 0)}/{validation.get('total', 0)} checks passed",
                "recommended": True,
            },
            {
                "id": "revise",
                "label": "Request changes",
                "description": "Add a note; the run stays paused for another review.",
                "meta": "Human intervention",
                "recommended": False,
            },
        ]

    async def _open_gate(self, ctx: RunContext, index: int, spec: dict[str, Any]) -> None:
        stage = ctx.state["stages"][index]
        if stage["status"] == "awaiting" and ctx.state.get("gate"):
            return
        options = self._gate_options(ctx, spec["id"])
        prompt = (
            "Choose the proposal to take through end-to-end design. Accepting resumes the pipeline; "
            "requesting changes keeps it paused."
            if spec["id"] == "gate_proposal"
            else "Review the demo bundle and validation report before sign-off."
        )
        gate = {
            "id": spec["id"],
            "title": spec["title"],
            "prompt": prompt,
            "options": options,
            "requested_at": now_iso(),
            "note": "",
        }
        ctx.state["gate"] = gate
        stage["status"] = "awaiting"
        ctx.set_agent("orchestrator", "awaiting", f"Human decision required: {spec['title']}")
        ctx.emit("gate.requested", gate=spec["id"], title=spec["title"], prompt=prompt, options=options)
        ctx.persist(status="awaiting_decision", stage=spec["id"])

    async def decide(
        self,
        run_id: str,
        gate: str,
        action: str,
        proposal_id: str | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        run = self.db.get_run(run_id)
        if not run:
            raise KeyError("Run not found")
        state = run["state"]
        pending = state.get("gate")
        if run["status"] != "awaiting_decision" or not pending or pending["id"] != gate:
            raise ValueError("No pending decision for this gate")
        self.db.add_decision(run_id, gate, action, proposal_id, note)
        ctx = self._context(run_id)

        if action == "revise":
            pending["note"] = note
            ctx.emit("gate.revised", gate=gate, note=note)
            ctx.emit(
                "agent.message",
                agent="orchestrator",
                to="strategy",
                message=f"Human requested changes: {note or 'no note provided'}",
                kind="intervention",
                from_name="Orchestrator",
                to_name="Product Strategy",
            )
            ctx.persist(status="awaiting_decision")
            return self.get_run_detail(run_id)  # type: ignore[return-value]

        if action == "reject":
            ctx.state["gate"] = None
            ctx.state["stages"][ctx.state["stage_index"]]["status"] = "cancelled"
            ctx.emit("gate.resolved", gate=gate, action="reject", note=note)
            ctx.persist(status="cancelled", stage="cancelled")
            ctx.emit("run.cancelled", reason=note or "Rejected by human")
            return self.get_run_detail(run_id)  # type: ignore[return-value]

        index = ctx.state["stage_index"]
        if gate == "gate_proposal":
            options = pending.get("options", [])
            valid = {option["id"] for option in options}
            chosen = proposal_id if proposal_id in valid else None
            if not chosen:
                chosen = next((option["id"] for option in options if option.get("recommended")), None)
            if not chosen and options:
                chosen = options[0]["id"]
            ctx.state["accepted_proposal_id"] = chosen
        else:
            chosen = "accept"
        ctx.state["decisions"][gate] = {
            "action": "accept",
            "proposal_id": chosen,
            "note": note,
            "at": now_iso(),
        }
        ctx.state["stages"][index]["status"] = "done"
        ctx.state["stage_index"] = index + 1
        ctx.state["gate"] = None
        ctx.emit("gate.resolved", gate=gate, action="accept", proposal_id=chosen, note=note)
        ctx.set_agent("orchestrator", "thinking", "Resuming after human approval")
        ctx.persist(status="running")
        await self.resume(run_id)
        return self.get_run_detail(run_id)  # type: ignore[return-value]

    # ----------------------------------------------------------------- commands
    async def command(self, run_id: str, text: str) -> dict[str, Any]:
        run = self.db.get_run(run_id)
        if not run:
            raise KeyError("Run not found")
        state = run["state"]
        gate = state.get("gate")
        self._emit_raw(run_id, "command.received", {"text": text, "author": "human"})
        lowered = text.strip().lower()
        reply = ""
        handled = False
        if gate and run["status"] == "awaiting_decision":
            if lowered.startswith(("accept", "approve")):
                numbers = re.findall(r"\d+", lowered)
                options = gate.get("options", [])
                chosen = None
                if numbers:
                    position = int(numbers[0]) - 1
                    if 0 <= position < len(options):
                        chosen = options[position]["id"]
                if not chosen:
                    chosen = next((option["id"] for option in options if option.get("recommended")), None)
                await self.decide(run_id, gate["id"], "accept", chosen, text)
                reply = f"Accepted {chosen}. The pipeline is resuming."
                handled = True
            elif lowered.startswith(("reject", "cancel")):
                await self.decide(run_id, gate["id"], "reject", None, text)
                reply = "Run cancelled by human decision."
                handled = True
            elif lowered.startswith(("revise", "change", "request")):
                await self.decide(run_id, gate["id"], "revise", None, text)
                reply = "Revision note recorded. The run stays paused for another review."
                handled = True
            else:
                reply = (
                    "A decision is pending. Reply 'accept 2' to choose proposal 2, "
                    "'revise <note>' to request changes, or 'reject' to stop."
                )
        elif run["status"] in {"queued", "running"}:
            reply = "Guidance recorded in the run ledger. The agents continue working on the current stage."
        elif run["status"] == "completed":
            reply = "This run is complete. Open an artifact from the graph or start a new run."
        elif run["status"] == "cancelled":
            reply = "This run was cancelled. Start a new run to continue."
        elif run["status"] == "failed":
            reply = "This run failed. Check the ledger for the error and start a new run."
        else:
            reply = "No action available for this run."
        if not handled:
            self._emit_raw(run_id, "command.reply", {"agent": "orchestrator", "message": reply})
        return {"reply": reply, "run": self.get_run_detail(run_id)}

    # ----------------------------------------------------------------- finalize
    async def _finalize(self, ctx: RunContext) -> None:
        state = ctx.state
        proposal = _accepted(state) or {"name": "none", "id": None}
        estimate = _estimate_for(state, state.get("accepted_proposal_id"))
        validation = state.get("validation") or {}
        lines = [
            f"# {state['project_name']} · Design Run Summary",
            "",
            f"**Accepted proposal:** {proposal['name']}",
        ]
        if estimate:
            lines += [
                f"**Estimate:** ${estimate['cost_low']:,.0f}–${estimate['cost_high']:,.0f} · "
                f"~{estimate['timeline_weeks']} weeks · {estimate['team_size']} people · "
                f"confidence {int(estimate['confidence'] * 100)}%",
            ]
        lines += [
            f"**Validation:** {validation.get('passed', 0)}/{validation.get('total', 0)} checks passed",
            "",
            "## Recommendation",
            "",
            state.get("recommendation_note", "No recommendation note was generated."),
            "",
            "## Delivered artifacts",
            "",
            *[f"- `{item['name']}` ({item['kind']})" for item in state.get("artifacts", [])],
            "",
            "## Decisions",
            "",
            *[
                f"- **{gate}**: {decision['action']}"
                + (f" → {decision['proposal_id']}" if decision.get("proposal_id") else "")
                + (f" · note: {decision['note']}" if decision.get("note") else "")
                for gate, decision in state.get("decisions", {}).items()
            ],
            "",
            "## Next steps",
            "",
            "1. Review the PRD, proposals and estimates with stakeholders.",
            "2. Confirm sandbox credentials for every integration.",
            "3. Hand the workflow, OpenAPI contract and demo bundle to engineering.",
            "4. Book the pilot kickoff and agree on success metrics.",
            "",
        ]
        ctx.save_artifact("summary.md", "\n".join(lines), "markdown", agent="orchestrator")
        state["metrics"]["finished_at"] = now_iso()
        ctx.set_agent("orchestrator", "idle", "Run complete")
        ctx.persist(status="completed", stage="completed", progress=1.0)
        ctx.emit(
            "run.completed",
            run_id=ctx.run_id,
            accepted=state.get("accepted_proposal_id"),
            artifacts=len(state.get("artifacts", [])),
        )

    # -------------------------------------------------------------- run detail
    def get_run_detail(self, run_id: str) -> dict[str, Any] | None:
        run = self.db.get_run(run_id)
        if not run:
            return None
        state = run["state"]
        artifacts = self.db.list_artifacts(run_id)
        return {
            "id": run["id"],
            "project_id": run["project_id"],
            "project_name": state.get("project_name"),
            "status": run["status"],
            "stage": run["stage"],
            "progress": run["progress"],
            "created_at": run["created_at"],
            "updated_at": run["updated_at"],
            "error": run["error"],
            "llm_mode": state.get("llm_mode", "mock"),
            "stages": state.get("stages", []),
            "agents": state.get("agents", {}),
            "metrics": state.get("metrics", {}),
            "proposals": state.get("proposals", []),
            "estimates": state.get("estimates", []),
            "accepted_proposal_id": state.get("accepted_proposal_id"),
            "gate": state.get("gate"),
            "validation": state.get("validation"),
            "rag_pack": state.get("rag_pack"),
            "ux": state.get("ux"),
            "workflow": state.get("workflow"),
            "demo": state.get("demo"),
            "prd": state.get("prd"),
            "decisions": state.get("decisions", {}),
            "tokens_in": run["tokens_in"],
            "tokens_out": run["tokens_out"],
            "cost_usd": run["cost_usd"],
            "artifacts": [
                {"name": item["name"], "kind": item["kind"], "meta": item["meta"]} for item in artifacts
            ],
            "graph": build_graph(state),
            "recommendation_note": state.get("recommendation_note", ""),
        }
