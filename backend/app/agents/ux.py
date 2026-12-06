"""UI/UX Design agent: screen inventory, component library and wireframes."""

from __future__ import annotations

from ..content.ux import build_ux, render_ux
from .base import BaseAgent


class UXAgent(BaseAgent):
    id = "ux"
    name = "UI/UX Design"

    async def design(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposal = _accepted(ctx.state)
        ux = build_ux(product, proposal)
        ctx.save_artifact("ux/ux-spec.md", render_ux(ux, product), "markdown", agent=self.id)
        ctx.save_artifact("ux/component-library.json", ux["component_library"], "json", agent=self.id)
        component_count = sum(len(items) for items in ux["component_library"].values())
        ctx.state["ux"] = {
            "screens": [screen["name"] for screen in ux["screens"]],
            "components": component_count,
            "wireframes": list(ux["wireframes"].keys()),
        }
        ctx.set_stage(
            "ux",
            f"{len(ux['screens'])} screens · {component_count} components · 2 wireframes",
            confidence=0.87,
        )
        ctx.handoff(
            self.id,
            "engineering",
            "Wireframes and the component library are ready. Align the API contract to the detail and intake screens.",
        )


def _accepted(state: dict) -> dict:
    proposal_id = state.get("accepted_proposal_id")
    for proposal in state.get("proposals", []):
        if proposal["id"] == proposal_id:
            return proposal
    proposals = state.get("proposals", [])
    return proposals[0] if proposals else {"id": "prop-lean", "name": "Lean Launch", "archetype": "lean"}
