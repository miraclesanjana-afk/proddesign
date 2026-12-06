"""Demo & Validation agent: builds the interactive demo and runs quality gates."""

from __future__ import annotations

from ..content.demo import build_demo
from .base import BaseAgent

KIND_BY_EXTENSION = {
    ".html": "html",
    ".py": "python",
    ".jsx": "jsx",
    ".json": "json",
    ".md": "markdown",
}


class DemoAgent(BaseAgent):
    id = "demo"
    name = "Demo & Validation"

    async def build(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposal = _accepted(ctx.state)
        estimate = _estimate_for(ctx.state, proposal["id"])
        demo = build_demo(product, proposal, estimate)
        for name, content in demo["files"].items():
            suffix = name[name.rfind(".") :] if "." in name else ""
            ctx.save_artifact(name, content, KIND_BY_EXTENSION.get(suffix, "text"), agent=self.id)
        ctx.state["demo"] = {
            "summary": demo["summary"],
            "preview": demo["preview"],
            "files": list(demo["files"].keys()),
        }
        ctx.set_stage(
            "demo",
            f"Interactive demo · {len(demo['files'])} files · preview ready",
            confidence=0.85,
        )
        ctx.handoff(
            self.id,
            "orchestrator",
            "Demo bundle assembled. Validation is next.",
        )

    async def validate(self) -> None:
        ctx = self.ctx
        state = ctx.state
        names = {item["name"] for item in state.get("artifacts", [])}
        proposal_ids = {item["id"] for item in state.get("proposals", [])}
        estimate_ids = {item["proposal_id"] for item in state.get("estimates", [])}
        workflow_steps = int((state.get("workflow") or {}).get("steps", 0))
        checks = [
            {"name": "At least three proposals", "passed": len(proposal_ids) >= 3, "detail": f"{len(proposal_ids)} proposals"},
            {"name": "Every proposal estimated", "passed": bool(proposal_ids) and proposal_ids <= estimate_ids, "detail": f"{len(estimate_ids)} estimates"},
            {"name": "Proposal accepted before design", "passed": bool(state.get("accepted_proposal_id")), "detail": state.get("accepted_proposal_id") or "none"},
            {"name": "RAG source pack generated", "passed": bool(state.get("rag_pack")), "detail": (state.get("rag_pack") or {}).get("title", "missing")},
            {"name": "UX spec and wireframes", "passed": bool(state.get("ux")), "detail": f"{len((state.get('ux') or {}).get('screens', []))} screens"},
            {"name": "API contract generated", "passed": "architecture/openapi.yaml" in names, "detail": "architecture/openapi.yaml"},
            {"name": "Data schema generated", "passed": "architecture/schema.sql" in names, "detail": "architecture/schema.sql"},
            {"name": "Workflow has at least 8 steps", "passed": workflow_steps >= 8, "detail": f"{workflow_steps} steps"},
            {"name": "Demo preview generated", "passed": "demo/index.html" in names, "detail": "demo/index.html"},
            {"name": "Brief sources ingested", "passed": bool(ctx.sources), "detail": f"{len(ctx.sources)} sources"},
        ]
        passed = sum(1 for check in checks if check["passed"])
        total = len(checks)
        lines = [
            "# Validation report",
            "",
            f"**Result:** {passed}/{total} checks passed",
            "",
            "| Check | Result | Detail |",
            "|---|---|---|",
        ]
        for check in checks:
            lines.append(f"| {check['name']} | {'PASS' if check['passed'] else 'WARN'} | {check['detail']} |")
        lines += [
            "",
            "## Notes",
            "",
            "- Structural checks are deterministic and run on the produced artifact bundle.",
            "- A failed source-ingestion check is a warning, not a blocker: runs without sources are supported.",
            "- Human review is still required before the demo is treated as accepted.",
            "",
        ]
        ctx.save_artifact("validation/report.md", "\n".join(lines), "markdown", agent=self.id)
        ctx.state["validation"] = {"checks": checks, "passed": passed, "total": total}
        confidence = round(passed / total, 2) if total else 0.5
        ctx.set_stage("validate", f"{passed}/{total} checks passed", confidence=confidence)
        ctx.handoff(
            self.id,
            "orchestrator",
            f"Validation finished at {passed}/{total}. Awaiting human sign-off.",
        )


def _accepted(state: dict) -> dict:
    proposal_id = state.get("accepted_proposal_id")
    for proposal in state.get("proposals", []):
        if proposal["id"] == proposal_id:
            return proposal
    proposals = state.get("proposals", [])
    return proposals[0] if proposals else {"id": "prop-lean", "name": "Lean Launch", "archetype": "lean"}


def _estimate_for(state: dict, proposal_id: str) -> dict:
    for estimate in state.get("estimates", []):
        if estimate["proposal_id"] == proposal_id:
            return estimate
    return {"timeline_weeks": 8, "team_size": 4, "cost_low": 50000, "cost_high": 90000}
