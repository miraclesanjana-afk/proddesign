"""End-to-end in-process smoke test.

Runs the full multi-agent pipeline against the seeded sample brief, accepts the
recommended proposal, accepts the demo, and verifies the artifact bundle.

    .venv\\Scripts\\python backend\\scripts\\smoke_test.py
"""

from __future__ import annotations

import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.database import Database  # noqa: E402
from app.events import EventBus  # noqa: E402
from app.llm import LLMClient  # noqa: E402
from app.main import SAMPLE_BRIEF, SAMPLE_SOURCES  # noqa: E402
from app.orchestrator import Orchestrator  # noqa: E402

REQUIRED_ARTIFACTS = {
    "research/evidence.md",
    "strategy/prd.md",
    "strategy/proposals.json",
    "strategy/proposals.md",
    "strategy/recommendation.md",
    "estimates/estimates.json",
    "estimates/estimates.md",
    "rag/rag-source-pack.md",
    "ux/ux-spec.md",
    "architecture/architecture.md",
    "architecture/openapi.yaml",
    "architecture/schema.sql",
    "workflow/workflow.md",
    "workflow/workflow.mmd",
    "demo/index.html",
    "demo/server.py",
    "demo/App.jsx",
    "validation/report.md",
    "summary.md",
}


async def wait_for(orchestrator: Orchestrator, run_id: str, predicate, timeout: float = 30.0) -> dict:
    waited = 0.0
    while waited < timeout:
        detail = orchestrator.get_run_detail(run_id)
        assert detail is not None
        if predicate(detail):
            return detail
        await asyncio.sleep(0.1)
        waited += 0.1
    raise AssertionError(f"Timed out waiting; last detail: {orchestrator.get_run_detail(run_id)}")


async def main() -> None:
    temp_dir = Path(tempfile.mkdtemp(prefix="agentforge-smoke-"))
    try:
        settings = Settings(data_dir=temp_dir)
        db = Database(settings.db_path)
        project = db.create_project("Aurora HVAC Field Ops", SAMPLE_BRIEF)
        for kind, label, content in SAMPLE_SOURCES:
            db.add_source(project["id"], kind, label, content)
        orchestrator = Orchestrator(db, EventBus(), LLMClient(settings), settings)

        run = await orchestrator.start_run(project["id"])
        run_id = run["id"]

        detail = await wait_for(orchestrator, run_id, lambda item: item["status"] == "awaiting_decision")
        assert detail["gate"]["id"] == "gate_proposal", detail["gate"]
        options = detail["gate"]["options"]
        assert len(options) >= 3, options
        chosen = next((option["id"] for option in options if option.get("recommended")), options[0]["id"])
        await orchestrator.decide(run_id, "gate_proposal", "accept", chosen, "smoke test")

        detail = await wait_for(orchestrator, run_id, lambda item: item["status"] == "awaiting_decision")
        assert detail["gate"]["id"] == "gate_demo", detail["gate"]
        await orchestrator.decide(run_id, "gate_demo", "accept", None, "smoke test")

        detail = await wait_for(orchestrator, run_id, lambda item: item["status"] == "completed")
        names = {artifact["name"] for artifact in detail["artifacts"]}
        missing = REQUIRED_ARTIFACTS - names
        assert not missing, f"Missing artifacts: {sorted(missing)}"
        assert len(detail["proposals"]) >= 3
        assert len(detail["estimates"]) == len(detail["proposals"])
        assert detail["accepted_proposal_id"]
        assert detail["validation"]["passed"] == detail["validation"]["total"], detail["validation"]
        preview = temp_dir / "artifacts" / run_id / "demo" / "index.html"
        assert preview.exists() and "Operations Console" in preview.read_text(encoding="utf-8")

        print(f"PASS  run={run_id}")
        print(f"      artifacts={len(names)}  proposals={len(detail['proposals'])}  "
              f"cost=${detail['metrics']['cost_usd']:.5f}  tokens={detail['tokens_in']}/{detail['tokens_out']}")
        print(f"      accepted={detail['accepted_proposal_id']}  checks={detail['validation']['passed']}/{detail['validation']['total']}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
