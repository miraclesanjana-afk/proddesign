"""Product Strategy agent: PRD synthesis and the three business proposals."""

from __future__ import annotations

import json

from ..content.strategy import (
    build_prd,
    build_proposals,
    render_prd,
    render_proposals,
)
from .base import BaseAgent


class StrategyAgent(BaseAgent):
    id = "strategy"
    name = "Product Strategy"

    async def normalize(self) -> None:
        ctx = self.ctx
        product = ctx.product
        evidence = ctx.state.get("evidence", [])
        prd = build_prd(product, evidence)
        prd["summary"] = await self.narrate(
            "Sharpen the executive summary. Keep it to 2-3 sentences and name the main user, "
            "the core workflow and the measurable outcome.",
            product.req_excerpt,
            prd["summary"],
        )
        ctx.save_artifact("strategy/prd.md", render_prd(prd), "markdown", agent=self.id)
        ctx.state["prd"] = {
            "title": prd["title"],
            "summary": prd["summary"],
            "goals": len(prd["goals"]),
            "stories": len(prd["stories"]),
        }
        ctx.set_stage(
            "normalize",
            f"PRD ready · {len(prd['stories'])} stories · {len(prd['goals'])} goals",
            confidence=0.86,
        )
        ctx.handoff(
            self.id,
            "research",
            "Requirements are normalized. Keep the PRD in the knowledge pack alongside the source documents.",
        )

    async def propose(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposals = build_proposals(product)
        ctx.save_artifact("strategy/proposals.json", proposals, "json", agent=self.id)
        ctx.save_artifact("strategy/proposals.md", render_proposals(proposals, product), "markdown", agent=self.id)
        ctx.state["proposals"] = proposals
        recommended = next(item for item in proposals if item["recommended"])
        note = await self.narrate(
            "Explain the recommendation in three sentences: the trade-off, who it fits and what "
            "would have to be true to choose a different proposal.",
            json.dumps(
                [
                    {
                        "name": item["name"],
                        "overall": item["overall"],
                        "scores": item["scores"],
                        "team": item["team"],
                    }
                    for item in proposals
                ]
            ),
            (
                f"{recommended['name']} is recommended with a score of {recommended['overall']}/100. "
                f"It balances business fit ({recommended['scores']['business_fit']:.2f}) with feasibility "
                f"({recommended['scores']['feasibility']:.2f}) and keeps room to scale "
                f"({recommended['scores']['scalability']:.2f}). Choose Lean Launch instead if validating "
                "usage matters more than completeness; choose Enterprise Suite only if multi-tenant "
                "governance is a real near-term requirement."
            ),
        )
        ctx.state["recommendation_note"] = note
        ctx.save_artifact(
            "strategy/recommendation.md",
            f"# Recommendation\n\n**{recommended['name']}** · {recommended['overall']}/100\n\n{note}\n",
            "markdown",
            agent=self.id,
        )
        ctx.emit(
            "proposal.created",
            agent=self.id,
            proposals=[
                {
                    "id": item["id"],
                    "name": item["name"],
                    "tagline": item["tagline"],
                    "overall": item["overall"],
                    "recommended": item["recommended"],
                    "team": item["team"],
                }
                for item in proposals
            ],
            recommended=recommended["id"],
            note=note,
        )
        ctx.set_stage(
            "propose",
            f"{len(proposals)} proposals · recommended: {recommended['name']}",
            confidence=0.88,
        )
        ctx.handoff(
            self.id,
            "engineering",
            "Three proposals are ready. Estimate effort, cost and timeline for each.",
        )
