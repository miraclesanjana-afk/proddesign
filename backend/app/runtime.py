"""Shared run context: events, persistence, artifact writing and metrics."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .config import Settings
from .database import Database, now_iso
from .domain import ProductContext, analyze_brief
from .events import EventBus
from .llm import LLMClient, Usage

AGENT_META: dict[str, dict[str, str]] = {
    "orchestrator": {"name": "Orchestrator", "role": "Routes work and guards human gates", "accent": "#9CA3AF"},
    "strategy": {"name": "Product Strategy", "role": "Research, PRD and proposals", "accent": "#8B5CF6"},
    "research": {"name": "Research & RAG", "role": "Grounding and knowledge design", "accent": "#8B5CF6"},
    "ux": {"name": "UI/UX Design", "role": "Wireframes and component library", "accent": "#06B6D4"},
    "engineering": {"name": "Engineering & Dev", "role": "Architecture, contracts, estimates", "accent": "#10B981"},
    "demo": {"name": "Demo & Validation", "role": "Demo build and quality gates", "accent": "#10B981"},
}

PRICE_IN_PER_TOKEN = 0.15 / 1_000_000
PRICE_OUT_PER_TOKEN = 0.60 / 1_000_000


@dataclass
class RunContext:
    run_id: str
    state: dict[str, Any]
    db: Database
    bus: EventBus
    llm: LLMClient
    settings: Settings
    sources: list[dict[str, Any]]
    _product: ProductContext | None = field(default=None, init=False)

    @property
    def product(self) -> ProductContext:
        if self._product is None:
            brief = self.state["brief"]
            self._product = analyze_brief(
                self.state["project_name"],
                brief.get("business_requirements", ""),
                brief.get("tools_inventory", []),
                brief.get("target_technology", []),
                brief.get("required_apis", []),
                brief.get("data_sources", []),
            )
        return self._product

    # ------------------------------------------------------------------ events
    def emit(self, event_type: str, **payload: Any) -> dict[str, Any]:
        event = self.db.add_event(self.run_id, event_type, payload)
        self.bus.publish(self.run_id, event)
        return event

    def handoff(self, from_agent: str, to_agent: str, message: str) -> None:
        self.emit(
            "agent.message",
            agent=from_agent,
            to=to_agent,
            message=message,
            kind="handoff",
            from_name=AGENT_META.get(from_agent, {}).get("name", from_agent),
            to_name=AGENT_META.get(to_agent, {}).get("name", to_agent),
        )

    # ------------------------------------------------------------- persistence
    def progress(self) -> float:
        stages = self.state.get("stages", [])
        if not stages:
            return 0.0
        done = sum(1 for stage in stages if stage.get("status") == "done")
        return round(done / len(stages), 3)

    def persist(
        self,
        *,
        status: str | None = None,
        stage: str | None = None,
        progress: float | None = None,
    ) -> None:
        agents = self.state.get("agents", {})
        tokens_in = sum(int(info.get("tokens_in", 0)) for info in agents.values())
        tokens_out = sum(int(info.get("tokens_out", 0)) for info in agents.values())
        cost = float(self.state.get("metrics", {}).get("cost_usd", 0.0))
        self.db.update_run(
            self.run_id,
            state=self.state,
            status=status,
            stage=stage,
            progress=progress if progress is not None else self.progress(),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost,
        )

    # ------------------------------------------------------------------ agents
    def set_agent(
        self,
        agent_id: str,
        status: str,
        message: str | None = None,
        confidence: float | None = None,
    ) -> None:
        info = self.state.setdefault("agents", {}).setdefault(
            agent_id,
            {"status": "idle", "message": "", "tokens_in": 0, "tokens_out": 0, "confidence": 0.0},
        )
        info["status"] = status
        if message is not None:
            info["message"] = message
        if confidence is not None:
            info["confidence"] = round(confidence, 2)
        self.emit(
            "agent.status",
            agent=agent_id,
            status=status,
            message=info.get("message", ""),
            confidence=info.get("confidence", 0.0),
            name=AGENT_META.get(agent_id, {}).get("name", agent_id),
        )

    def set_stage(self, stage_id: str, summary: str, confidence: float) -> None:
        for stage in self.state.get("stages", []):
            if stage["id"] == stage_id:
                stage["summary"] = summary
                stage["confidence"] = round(confidence, 2)
                stage["status"] = "done"
                self.set_agent(stage["agent"], "idle", summary, confidence)
                return

    # --------------------------------------------------------------- artifacts
    def save_artifact(
        self,
        name: str,
        content: Any,
        kind: str,
        agent: str = "orchestrator",
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        text = content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False)
        path = self.settings.artifacts_dir / self.run_id / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        record = self.db.upsert_artifact(self.run_id, name, kind, str(path), meta)
        names = [item["name"] for item in self.state.setdefault("artifacts", [])]
        if name not in names:
            self.state["artifacts"].append({"name": name, "kind": kind})
        for stage in self.state.get("stages", []):
            if stage.get("status") == "active":
                stage.setdefault("artifacts", [])
                if name not in stage["artifacts"]:
                    stage["artifacts"].append(name)
                break
        self.emit("artifact.created", agent=agent, name=name, kind=kind, size=len(text))
        return record

    # ----------------------------------------------------------------- metrics
    def meter(
        self,
        agent_id: str,
        usage: Usage,
        output_text: str,
        context_text: str = "",
    ) -> None:
        tokens_in = usage.tokens_in or max(20, len(context_text) // 4)
        tokens_out = usage.tokens_out or max(20, len(output_text) // 4)
        info = self.state.setdefault("agents", {}).setdefault(
            agent_id,
            {"status": "idle", "message": "", "tokens_in": 0, "tokens_out": 0, "confidence": 0.0},
        )
        info["tokens_in"] = int(info.get("tokens_in", 0)) + tokens_in
        info["tokens_out"] = int(info.get("tokens_out", 0)) + tokens_out
        metrics = self.state.setdefault("metrics", {})
        metrics["cost_usd"] = round(
            float(metrics.get("cost_usd", 0.0))
            + tokens_in * PRICE_IN_PER_TOKEN
            + tokens_out * PRICE_OUT_PER_TOKEN,
            6,
        )
        total_in = sum(int(item.get("tokens_in", 0)) for item in self.state["agents"].values())
        total_out = sum(int(item.get("tokens_out", 0)) for item in self.state["agents"].values())
        metrics["efficiency"] = round(total_out / (total_in + total_out), 3) if total_in + total_out else 0.0
        self.emit(
            "cost.update",
            agent=agent_id,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            total_in=total_in,
            total_out=total_out,
            cost_usd=metrics["cost_usd"],
            efficiency=metrics["efficiency"],
            estimated=not self.llm.live,
        )

    async def narrate(self, agent: str, instruction: str, context: str, fallback: str) -> str:
        meta = AGENT_META.get(agent, AGENT_META["orchestrator"])
        text, usage = await self.llm.narrate(
            system=(
                f"You are the {meta['name']} agent ({meta['role']}) inside a multi-agent "
                "product design system. Be concrete, concise and decision-oriented."
            ),
            instruction=instruction,
            context=context,
            fallback=fallback,
        )
        self.meter(agent, usage, text, context)
        return text
