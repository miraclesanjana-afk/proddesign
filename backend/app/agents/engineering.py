"""Engineering & Dev agent: estimates, architecture, contracts and workflow."""

from __future__ import annotations

from ..content.engineering import (
    build_architecture,
    build_openapi,
    build_sql,
    build_workflow,
    render_architecture,
    render_workflow,
)
from ..content.strategy import build_estimates, render_estimates
from .base import BaseAgent


class EngineeringAgent(BaseAgent):
    id = "engineering"
    name = "Engineering & Dev"

    async def estimate(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposals = ctx.state.get("proposals", [])
        estimates = build_estimates(product, proposals, len(ctx.sources))
        ctx.save_artifact("estimates/estimates.json", estimates, "json", agent=self.id)
        ctx.save_artifact("estimates/estimates.md", render_estimates(estimates, product), "markdown", agent=self.id)
        ctx.state["estimates"] = estimates
        ctx.emit(
            "estimate.ready",
            agent=self.id,
            estimates=[
                {
                    "proposal_id": item["proposal_id"],
                    "proposal_name": item["proposal_name"],
                    "effort_weeks": item["effort_weeks"],
                    "timeline_weeks": item["timeline_weeks"],
                    "cost_low": item["cost_low"],
                    "cost_high": item["cost_high"],
                    "confidence": item["confidence"],
                }
                for item in estimates
            ],
        )
        if estimates:
            shortest = min(item["timeline_weeks"] for item in estimates)
            longest = max(item["timeline_weeks"] for item in estimates)
            recommended = next((item for item in proposals if item.get("recommended")), proposals[0] if proposals else None)
            recommended_estimate = next(
                (item for item in estimates if recommended and item["proposal_id"] == recommended["id"]),
                estimates[0],
            )
            summary = (
                f"3 estimates · {shortest}–{longest} weeks · recommended "
                f"{recommended_estimate['timeline_weeks']} wks · "
                f"${recommended_estimate['cost_low']:,.0f}–${recommended_estimate['cost_high']:,.0f}"
            )
            confidence = sum(item["confidence"] for item in estimates) / len(estimates)
        else:
            summary = "No proposals to estimate"
            confidence = 0.5
        ctx.set_stage("estimate", summary, confidence=confidence)
        ctx.handoff(
            self.id,
            "orchestrator",
            "Estimates are ready. A human must choose a proposal before design continues.",
        )

    async def architecture(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposal = _accepted(ctx.state)
        architecture = build_architecture(product, proposal)
        openapi = build_openapi(product)
        sql = build_sql(product)
        ctx.save_artifact("architecture/architecture.md", render_architecture(architecture), "markdown", agent=self.id)
        ctx.save_artifact("architecture/openapi.yaml", openapi, "yaml", agent=self.id)
        ctx.save_artifact("architecture/schema.sql", sql, "sql", agent=self.id)
        ctx.state["architecture"] = {
            "summary": architecture["summary"],
            "components": len(architecture["components"]),
            "openapi": "architecture/openapi.yaml",
            "schema": "architecture/schema.sql",
        }
        ctx.set_stage(
            "architecture",
            f"{len(architecture['components'])} components · OpenAPI + SQL schema published",
            confidence=0.9,
        )
        ctx.handoff(
            self.id,
            "demo",
            "Service boundaries and contracts are stable enough to build the demo shell.",
        )

    async def workflow(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposal = _accepted(ctx.state)
        workflow = build_workflow(product, proposal)
        workflow["narrative"] = await self.narrate(
            "Summarize the end-to-end workflow in 3 sentences: trigger, who does the work, and how "
            "success is measured. Do not invent integrations.",
            product.req_excerpt,
            workflow["narrative"],
        )
        ctx.save_artifact("workflow/workflow.md", render_workflow(workflow), "markdown", agent=self.id)
        ctx.save_artifact("workflow/workflow.mmd", workflow["mermaid"], "mermaid", agent=self.id)
        stories = sum(len(epic["stories"]) for epic in workflow["epics"])
        ctx.state["workflow"] = {
            "steps": len(workflow["steps"]),
            "epics": len(workflow["epics"]),
            "stories": stories,
            "narrative": workflow["narrative"],
        }
        ctx.set_stage(
            "workflow",
            f"{len(workflow['steps'])} workflow steps · {len(workflow['epics'])} epics · {stories} stories",
            confidence=0.89,
        )
        ctx.handoff(
            self.id,
            "demo",
            "Workflow and backlog are ready. Build the demo against the accepted path.",
        )


def _accepted(state: dict) -> dict:
    proposal_id = state.get("accepted_proposal_id")
    for proposal in state.get("proposals", []):
        if proposal["id"] == proposal_id:
            return proposal
    proposals = state.get("proposals", [])
    return proposals[0] if proposals else {"id": "prop-lean", "name": "Lean Launch", "archetype": "lean"}
