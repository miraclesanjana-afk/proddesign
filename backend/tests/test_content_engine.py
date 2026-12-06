"""Unit tests for brief analysis and the deterministic content engine.

    .venv\\Scripts\\python -m unittest discover -s backend\\tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.content.demo import build_demo  # noqa: E402
from app.content.engineering import build_openapi, build_sql, build_workflow  # noqa: E402
from app.content.rag_content import build_rag_pack  # noqa: E402
from app.content.strategy import build_estimates, build_proposals  # noqa: E402
from app.content.ux import build_ux  # noqa: E402
from app.domain import analyze_brief  # noqa: E402


def make_context(requirements: str, tech=None, apis=None, tools=None, sources=None):
    return analyze_brief(
        "Test Product",
        requirements,
        tools or ["Salesforce", "Slack"],
        tech or ["Python", "FastAPI", "React", "PostgreSQL"],
        apis or ["Salesforce REST API", "Twilio SMS"],
        sources or ["SOPs (PDF)", "historical export.csv"],
    )


class DomainAnalysisTests(unittest.TestCase):
    def test_hvac_domain(self):
        ctx = make_context("We dispatch HVAC technicians to work orders in the field.")
        self.assertEqual(ctx.primary, "Work Order")
        self.assertEqual(ctx.primary_plural, "Work Orders")
        self.assertEqual(ctx.primary_table, "work_orders")
        self.assertEqual(ctx.domain, "field service operations")

    def test_healthcare_domain(self):
        ctx = make_context("A patient clinic needs appointments and clinician scheduling.")
        self.assertEqual(ctx.domain, "patient care coordination")
        self.assertEqual(ctx.primary, "Appointment")

    def test_default_domain_and_tech(self):
        ctx = analyze_brief("Plain Product", "Improve a generic internal process.", [], [], [], [])
        self.assertEqual(ctx.domain, "business operations")
        self.assertEqual(ctx.primary, "Request")
        self.assertEqual(len(ctx.tech), 4)

    def test_integrations_deduplicated_by_system(self):
        ctx = make_context(
            "Support teams handle tickets.",
            apis=["Salesforce REST API"],
            tools=["Salesforce"],
            tech=["Python"],
        )
        self.assertEqual(ctx.integration_candidates, ["Salesforce REST API"])


class StrategyTests(unittest.TestCase):
    def setUp(self):
        self.ctx = make_context("HVAC dispatch for technicians and work orders.")

    def test_three_distinct_proposals_with_one_recommendation(self):
        proposals = build_proposals(self.ctx)
        self.assertGreaterEqual(len(proposals), 3)
        self.assertEqual(len({p["archetype"] for p in proposals}), len(proposals))
        self.assertEqual(sum(1 for p in proposals if p["recommended"]), 1)
        for proposal in proposals:
            self.assertTrue(proposal["scope"])
            self.assertTrue(proposal["risks"])

    def test_estimates_cover_every_proposal_and_increase_with_scope(self):
        proposals = build_proposals(self.ctx)
        estimates = build_estimates(self.ctx, proposals, source_count=2)
        self.assertEqual({p["id"] for p in proposals}, {e["proposal_id"] for e in estimates})
        by_archetype = {e["archetype"]: e["total"] for e in estimates}
        self.assertLess(by_archetype["lean"], by_archetype["balanced"])
        self.assertLess(by_archetype["balanced"], by_archetype["enterprise"])
        for estimate in estimates:
            self.assertGreater(estimate["cost_high"], estimate["cost_low"])


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        self.ctx = make_context("HVAC dispatch for technicians and work orders.")
        self.proposal = build_proposals(self.ctx)[1]

    def test_openapi_contains_core_paths(self):
        document = build_openapi(self.ctx)
        for fragment in ["/api/work_orders", "/api/technicians", "/api/knowledge/query", "components:"]:
            self.assertIn(fragment, document)

    def test_sql_contains_core_tables(self):
        schema = build_sql(self.ctx)
        for table in ["work_orders", "technicians", "customers", "audit_log"]:
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", schema)

    def test_workflow_is_end_to_end(self):
        workflow = build_workflow(self.ctx, self.proposal)
        self.assertGreaterEqual(len(workflow["steps"]), 8)
        self.assertIn("flowchart LR", workflow["mermaid"])
        self.assertEqual(len(workflow["epics"]), 5)

    def test_rag_pack_and_ux(self):
        pack = build_rag_pack(self.ctx, self.proposal)
        self.assertGreaterEqual(len(pack["sources"]), 5)
        self.assertTrue(pack["eval_queries"])
        ux = build_ux(self.ctx, self.proposal)
        self.assertGreaterEqual(len(ux["screens"]), 5)
        self.assertIn("dashboard", ux["wireframes"])

    def test_demo_bundle(self):
        estimate = build_estimates(self.ctx, [self.proposal], source_count=2)[0]
        demo = build_demo(self.ctx, self.proposal, estimate)
        self.assertIn("demo/index.html", demo["files"])
        self.assertIn("<!doctype html>", demo["files"]["demo/index.html"].lower())
        self.assertIn("FastAPI", demo["files"]["demo/server.py"])
        self.assertIn("export default", demo["files"]["demo/App.jsx"])


if __name__ == "__main__":
    unittest.main()
