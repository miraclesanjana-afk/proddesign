"""Deterministic generators for strategy artifacts: PRD, proposals and estimates."""

from __future__ import annotations

import math
from typing import Any

from ..domain import ProductContext


def _join(items: list[str], fallback: str = "none declared") -> str:
    return ", ".join(items) if items else fallback


def _md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


# --------------------------------------------------------------------------- PRD
def build_prd(ctx: ProductContext, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    stories = []
    story_templates = [
        ("{role}", f"see all assigned {ctx.primary_plural.lower()} in one prioritized queue", "nothing falls through the cracks"),
        ("{role}", f"open a {ctx.primary.lower()} and update its status in two clicks", "work stays current without paperwork"),
        ("{role}", f"search historical {ctx.primary_plural.lower()} and notes", "repeat issues resolve faster"),
        ("{role}", f"see {ctx.kpis[0].lower()} and {ctx.kpis[1].lower()} on a dashboard", "I can act on bottlenecks"),
        ("{role}", f"receive a notification when a {ctx.primary.lower()} needs me", "I respond within SLA"),
        ("{role}", f"ask the knowledge assistant how to handle an edge case", "I get a cited answer instead of guessing"),
    ]
    for index, (role_slot, want, outcome) in enumerate(story_templates):
        stories.append(
            {
                "id": f"US-{index + 1}",
                "role": ctx.roles[index % len(ctx.roles)],
                "story": f"As a {ctx.roles[index % len(ctx.roles)]}, I want to {want} so that {outcome}.",
            }
        )
    return {
        "title": f"{ctx.project_name} · Product Requirements Document",
        "summary": (
            f"{ctx.project_name} is a {ctx.domain} workspace that consolidates "
            f"{ctx.primary_plural.lower()}, integrates the systems the business already owns, "
            f"and gives every role a single queue of work."
        ),
        "problem": (
            f"The team currently coordinates {ctx.primary_plural.lower()} across "
            f"{_join(ctx.tools, 'spreadsheets and email')}. There is no shared source of truth, "
            f"status updates are manual, and reporting depends on ad-hoc exports. "
            f"Business context: {ctx.req_excerpt}"
        ),
        "goals": [
            f"Create one system of record for {ctx.primary_plural.lower()}.",
            f"Reduce manual coordination across {', '.join(ctx.roles)}.",
            f"Improve {ctx.kpis[0].lower()} and {ctx.kpis[1].lower()} measurably within 90 days.",
            "Keep the stack close to the team's existing technology and tools.",
        ],
        "non_goals": [
            "Replacing the customer's accounting or ERP system of record.",
            "Building a general-purpose workflow engine in v1.",
            "Offline-first mobile execution (tracked for a later phase).",
        ],
        "personas": [
            {
                "role": role,
                "needs": [
                    f"Daily queue of {ctx.primary_plural.lower()}",
                    "Clear status and ownership",
                    "Frictionless handoffs",
                ][: 2 + index % 2],
            }
            for index, role in enumerate(ctx.roles)
        ],
        "stories": stories,
        "success_metrics": ctx.kpis,
        "constraints": {
            "technology": ctx.tech,
            "available_tools": ctx.tools,
            "required_apis": ctx.apis,
            "data_sources": ctx.data_sources,
        },
        "assumptions": [
            f"{ctx.roles[0]} is the primary daily user and will pilot the product.",
            "The business can provide sandbox credentials for each external API.",
            "Historical exports are available in CSV or via an existing API.",
            "Single-tenant deployment is acceptable for the first release.",
        ],
        "open_questions": [
            "Which integration is the source of truth during the transition period?",
            "What is the SLA for the first response to a new record?",
            "Which fields are considered sensitive and need field-level redaction?",
        ],
        "evidence": evidence,
    }


def render_prd(prd: dict[str, Any]) -> str:
    lines = [f"# {prd['title']}", "", "## Executive summary", "", prd["summary"], ""]
    lines += ["## Problem statement", "", prd["problem"], ""]
    lines += ["## Goals", ""] + [f"- {item}" for item in prd["goals"]] + [""]
    lines += ["## Non-goals", ""] + [f"- {item}" for item in prd["non_goals"]] + [""]
    lines += ["## Personas", ""]
    for persona in prd["personas"]:
        lines.append(f"### {persona['role']}")
        lines += [f"- {need}" for need in persona["needs"]]
        lines.append("")
    lines += ["## User stories", ""]
    lines += [f"- **{story['id']}** ({story['role']}) {story['story']}" for story in prd["stories"]]
    lines += ["", "## Success metrics", ""]
    lines += [f"- {metric}" for metric in prd["success_metrics"]]
    lines += ["", "## Constraints", ""]
    constraints = prd["constraints"]
    lines += [
        f"- Technology: {_join(constraints['technology'])}",
        f"- Available tools: {_join(constraints['available_tools'])}",
        f"- Required APIs: {_join(constraints['required_apis'])}",
        f"- Data sources: {_join(constraints['data_sources'])}",
    ]
    lines += ["", "## Assumptions", ""] + [f"- {item}" for item in prd["assumptions"]]
    lines += ["", "## Open questions", ""] + [f"- {item}" for item in prd["open_questions"]]
    if prd["evidence"]:
        lines += ["", "## Evidence from provided sources", ""]
        for item in prd["evidence"]:
            lines.append(
                f"- **{item['source_label']}** (match {item['score']}): "
                f"{' '.join(item['text'].split())[:240]}…"
            )
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- proposals
ARCHETYPES = (
    {
        "key": "lean",
        "name": "Lean Launch",
        "tagline": "Smallest useful product, fastest path to real usage",
        "summary": (
            "A focused single-team build: one core workflow, two integrations, and a manual escape hatch "
            "for everything else. Designed to validate daily usage before investing in breadth."
        ),
        "scope_extra": [
            "CSV import/export as the universal integration fallback",
            "Single-tenant deployment with email notifications",
            "Inline audit trail on each record",
        ],
        "out_scope": [
            "Mobile offline mode",
            "SSO, SCIM provisioning and compliance exports",
            "Advanced forecasting and custom dashboards",
        ],
        "architecture": "Single FastAPI service + React SPA on one PostgreSQL schema",
        "data": "Nightly CSV sync; the new tool owns the working copy of each record",
        "rag": "Help center articles and SOP PDFs, small enough for a single collection",
        "architecture_bullets": [
            "FastAPI modular monolith, one background worker",
            "React SPA with a shared component library",
            "PostgreSQL with row-level timestamps for audit",
        ],
        "risks": [
            ("Manual steps remain a bottleneck", "Instrument where operators still leave the tool and automate the top two flows next."),
            ("Integration fragility", "Wrap each external API behind an adapter with retries and a dead-letter table."),
            ("Adoption stalls", "Pilot with one team and a weekly feedback loop."),
        ],
        "team": "3 people",
    },
    {
        "key": "balanced",
        "name": "Balanced Platform",
        "tagline": "The recommended product: complete core loop, room to grow",
        "summary": (
            "A production-ready workspace covering the full lifecycle from intake to closeout, "
            "with the integrations the business already depends on, role-aware views, and a "
            "grounded knowledge assistant. Built as a modular monolith so scope can grow without a rewrite."
        ),
        "scope_extra": [
            "Bidirectional sync with the primary systems of record",
            "Knowledge assistant with citations over the RAG source pack",
            "Role-based access, approval rules and audit log",
        ],
        "out_scope": [
            "Multi-region active/active deployment",
            "Custom ML forecasting models",
            "White-label mobile apps",
        ],
        "architecture": "Modular monolith with background workers and read models",
        "data": "The new tool is the system of record; integrations sync both directions with idempotent events",
        "rag": "SOPs, API references, historical records and resolved support tickets, tenant-filtered",
        "architecture_bullets": [
            "Domain modules (intake, workflow, integration, knowledge) behind explicit interfaces",
            "Queue-backed workers for sync, notifications and embedding refresh",
            "PostgreSQL + pgvector for retrieval; Redis for jobs and cache",
            "OpenAPI-first contract shared with the frontend",
        ],
        "risks": [
            ("Scope creep across integrations", "Freeze the integration list at kickoff; each addition goes through a change request."),
            ("Data quality in historical sources", "Profile and deduplicate before the retrieval index is built."),
            ("Permission gaps", "Enforce scopes server-side and test every role in the acceptance suite."),
        ],
        "team": "5 people",
    },
    {
        "key": "enterprise",
        "name": "Enterprise Suite",
        "tagline": "Multi-tenant, governed and integration-complete",
        "summary": (
            "A governed platform for multiple business units and tenants: full integration coverage, "
            "SSO/SCIM, audit and compliance exports, event-driven architecture, and per-tenant knowledge "
            "isolation. Highest cost and longest runway, justified only by organizational scale."
        ),
        "scope_extra": [
            "Multi-tenant isolation, SSO/SAML and SCIM provisioning",
            "Event bus with replay, warehouse replica and audit exports",
            "Configurable workflow rules and per-tenant RAG collections",
        ],
        "out_scope": [
            "Fully offline-first mobile client",
            "Custom data-center deployment in v1",
        ],
        "architecture": "Multi-tenant services with an event bus and audit pipeline",
        "data": "Event-sourced integration layer plus a warehouse replica for analytics",
        "rag": "Per-tenant knowledge collections with policy, compliance and warehouse documentation",
        "architecture_bullets": [
            "Tenant-aware services with strict data isolation",
            "Event bus (outbox pattern) for integration and audit events",
            "SSO/SAML, SCIM and fine-grained RBAC",
            "Observability, SLOs and disaster-recovery runbooks",
        ],
        "risks": [
            ("Delivery complexity", "Split into two release trains: core platform, then governance features."),
            ("Tenant data leakage", "Automated isolation tests plus deny-by-default query policies."),
            ("Integration surface explosion", "Certify adapters one at a time with contract tests."),
        ],
        "team": "8 people",
    },
)

BASE_SCORES = {
    "lean": {"business_fit": 0.72, "feasibility": 0.95, "time_to_value": 0.92, "scalability": 0.42, "risk": 0.82},
    "balanced": {"business_fit": 0.91, "feasibility": 0.84, "time_to_value": 0.76, "scalability": 0.78, "risk": 0.74},
    "enterprise": {"business_fit": 0.95, "feasibility": 0.58, "time_to_value": 0.45, "scalability": 0.95, "risk": 0.52},
}

WEIGHTS = {"business_fit": 0.30, "feasibility": 0.20, "time_to_value": 0.20, "scalability": 0.15, "risk": 0.15}


def _integration_slices(ctx: ProductContext) -> dict[str, list[str]]:
    candidates = ctx.integration_candidates
    count = len(candidates)
    if not candidates:
        return {
            "lean": ["CSV import/export"],
            "balanced": ["Email notifications", "CSV import/export"],
            "enterprise": ["Email notifications", "SSO / SAML"],
        }
    lean_count = min(count, max(1, min(2, count)))
    balanced_count = min(count, max(lean_count, math.ceil(count * 0.7)))
    return {
        "lean": candidates[:lean_count],
        "balanced": candidates[:balanced_count],
        "enterprise": candidates,
    }


def build_proposals(ctx: ProductContext) -> list[dict[str, Any]]:
    integrations = _integration_slices(ctx)
    proposals: list[dict[str, Any]] = []
    for archetype in ARCHETYPES:
        key = archetype["key"]
        scores = dict(BASE_SCORES[key])
        overall = round(sum(scores[field] * weight for field, weight in WEIGHTS.items()) * 100, 1)
        scope = [
            f"{ctx.primary} intake, assignment and status tracking",
            f"Role-aware workspace for {', '.join(ctx.roles)}",
            f"Operational dashboard covering {ctx.kpis[0].lower()} and {ctx.kpis[1].lower()}",
            *archetype["scope_extra"],
        ]
        if key != "lean":
            scope.append(f"Guided workflows for {', '.join(flow.lower() for flow in ctx.flows[:3])}")
        proposals.append(
            {
                "id": f"prop-{key}",
                "archetype": key,
                "name": archetype["name"],
                "tagline": archetype["tagline"],
                "summary": archetype["summary"],
                "scope": scope,
                "out_of_scope": list(archetype["out_scope"]),
                "integrations": integrations[key],
                "architecture": archetype["architecture"],
                "architecture_bullets": archetype["architecture_bullets"],
                "data_strategy": archetype["data"].format(
                    primary_table=ctx.primary_table, customer_table=ctx.customer_table
                ),
                "rag_source": archetype["rag"],
                "risks": [{"risk": risk, "mitigation": mitigation} for risk, mitigation in archetype["risks"]],
                "kpis": ctx.kpis[: 2 if key == "lean" else 4],
                "team": archetype["team"],
                "scores": scores,
                "overall": overall,
                "recommended": False,
            }
        )
    best = max(proposals, key=lambda proposal: proposal["overall"])
    best["recommended"] = True
    return proposals


def render_proposals(proposals: list[dict[str, Any]], ctx: ProductContext) -> str:
    lines = [
        f"# {ctx.project_name} · Business Design Proposals",
        "",
        "Three intentionally different investment levels. Scores are weighted: "
        "business fit 30%, feasibility 20%, time-to-value 20%, scalability 15%, risk 15%.",
        "",
        "## Comparison matrix",
        "",
        _md_table(
            ["Proposal", "Overall", "Fit", "Feasibility", "Time-to-value", "Scalability", "Risk"],
            [
                [
                    f"**{p['name']}**{' ✅' if p['recommended'] else ''}",
                    p["overall"],
                    p["scores"]["business_fit"],
                    p["scores"]["feasibility"],
                    p["scores"]["time_to_value"],
                    p["scores"]["scalability"],
                    p["scores"]["risk"],
                ]
                for p in proposals
            ],
        ),
        "",
    ]
    for number, proposal in enumerate(proposals, start=1):
        lines += [
            f"## {number}. {proposal['name']}{' · Recommended' if proposal['recommended'] else ''}",
            "",
            f"*{proposal['tagline']}*",
            "",
            proposal["summary"],
            "",
            f"**Indicative team:** {proposal['team']} · **Overall score:** {proposal['overall']}/100",
            "",
            "### Scope",
            "",
            *[f"- {item}" for item in proposal["scope"]],
            "",
            "### Explicitly out of scope",
            "",
            *[f"- {item}" for item in proposal["out_of_scope"]],
            "",
            "### Integrations reused",
            "",
            *[f"- {item}" for item in proposal["integrations"]],
            "",
            "### Architecture & data",
            "",
            f"- Architecture: {proposal['architecture']}",
            *[f"- {item}" for item in proposal["architecture_bullets"]],
            f"- Data strategy: {proposal['data_strategy']}",
            f"- RAG source: {proposal['rag_source']}",
            "",
            "### Risks",
            "",
            _md_table(
                ["Risk", "Mitigation"],
                [[item["risk"], item["mitigation"]] for item in proposal["risks"]],
            ),
            "",
        ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- estimates
RATES = {
    "Product Strategy": 2500,
    "UX Design": 2200,
    "Backend Engineering": 2600,
    "Frontend Engineering": 2400,
    "QA Engineering": 1800,
    "DevOps": 2800,
}

BASE_WEEKS = {
    "lean": {"Product Strategy": 1, "UX Design": 1.5, "Backend Engineering": 3, "Frontend Engineering": 3, "QA Engineering": 1, "DevOps": 0.5},
    "balanced": {"Product Strategy": 2, "UX Design": 3, "Backend Engineering": 6.5, "Frontend Engineering": 6, "QA Engineering": 3, "DevOps": 1.5},
    "enterprise": {"Product Strategy": 4, "UX Design": 6, "Backend Engineering": 14, "Frontend Engineering": 12, "QA Engineering": 7, "DevOps": 4},
}

TEAM_SIZE = {"lean": 3, "balanced": 5, "enterprise": 8}
TIMELINE_BUFFER = {"lean": 0, "balanced": 2, "enterprise": 6}


def _confidence(ctx: ProductContext, source_count: int) -> float:
    score = 0.62
    score += 0.03 * min(source_count, 4)
    score += 0.04 if len(ctx.requirements) > 500 else 0.02 if len(ctx.requirements) > 150 else 0.0
    score += 0.02 * min(len(ctx.apis), 3)
    score += 0.02 * min(len(ctx.data_sources), 2)
    if not ctx.tech:
        score -= 0.04
    return round(max(0.45, min(0.93, score)), 2)


def build_estimates(ctx: ProductContext, proposals: list[dict[str, Any]], source_count: int) -> list[dict[str, Any]]:
    confidence = _confidence(ctx, source_count)
    extra_backend = 0.4 * max(0, len(ctx.integration_candidates) - 2)
    extra_qa = 0.2 * max(0, len(ctx.integration_candidates) - 2)
    extra_data = 0.25 * len(ctx.data_sources)
    estimates: list[dict[str, Any]] = []
    for proposal in proposals:
        key = proposal["archetype"]
        weeks = dict(BASE_WEEKS[key])
        weeks["Backend Engineering"] += extra_backend + extra_data
        weeks["QA Engineering"] += extra_qa
        rows = []
        subtotal = 0.0
        effort = 0.0
        for role, role_weeks in weeks.items():
            role_weeks = round(role_weeks, 1)
            cost = round(role_weeks * RATES[role])
            subtotal += cost
            effort += role_weeks
            rows.append({"role": role, "weeks": role_weeks, "rate": RATES[role], "cost": cost})
        contingency = round(subtotal * 0.12)
        total = subtotal + contingency
        timeline = math.ceil(effort / TEAM_SIZE[key] * 1.2) + TIMELINE_BUFFER[key]
        estimates.append(
            {
                "proposal_id": proposal["id"],
                "proposal_name": proposal["name"],
                "archetype": key,
                "roles": rows,
                "effort_weeks": round(effort, 1),
                "team_size": TEAM_SIZE[key],
                "timeline_weeks": timeline,
                "subtotal": subtotal,
                "contingency": contingency,
                "total": total,
                "cost_low": round(total * 0.85),
                "cost_high": round(total * 1.25),
                "confidence": confidence,
                "assumptions": [
                    "USD, blended agency rates, 2026",
                    "12% contingency included; 15% risk band shown as a range",
                    "Client provides sandbox API credentials and a domain expert for 4 hours/week",
                    "Timeline assumes the team size shown and no procurement delays",
                ],
            }
        )
    return estimates


def _money(value: float) -> str:
    return f"${value:,.0f}"


def render_estimates(estimates: list[dict[str, Any]], ctx: ProductContext) -> str:
    lines = [
        f"# {ctx.project_name} · Rough Estimates",
        "",
        "> These are planning-grade estimates, not quotes. Rates are blended USD agency rates; "
        "every proposal includes a 12% contingency and a 15% risk band.",
        "",
        "## Summary",
        "",
        _md_table(
            ["Proposal", "Effort (person-weeks)", "Team", "Timeline", "Cost range", "Confidence"],
            [
                [
                    estimate["proposal_name"],
                    estimate["effort_weeks"],
                    estimate["team_size"],
                    f"{estimate['timeline_weeks']} weeks",
                    f"{_money(estimate['cost_low'])} – {_money(estimate['cost_high'])}",
                    f"{int(estimate['confidence'] * 100)}%",
                ]
                for estimate in estimates
            ],
        ),
        "",
    ]
    for estimate in estimates:
        lines += [
            f"## {estimate['proposal_name']}",
            "",
            _md_table(
                ["Role", "Weeks", "Rate / week", "Cost"],
                [
                    [row["role"], row["weeks"], _money(row["rate"]), _money(row["cost"])]
                    for row in estimate["roles"]
                ]
                + [
                    ["Subtotal", "", "", _money(estimate["subtotal"])],
                    ["Contingency (12%)", "", "", _money(estimate["contingency"])],
                    ["**Total**", estimate["effort_weeks"], "", f"**{_money(estimate['total'])}**"],
                ],
            ),
            "",
            f"- Range: {_money(estimate['cost_low'])} – {_money(estimate['cost_high'])}",
            f"- Timeline: ~{estimate['timeline_weeks']} weeks with {estimate['team_size']} people",
            f"- Confidence: {int(estimate['confidence'] * 100)}%",
            "",
            "Assumptions:",
            *[f"- {item}" for item in estimate["assumptions"]],
            "",
        ]
    return "\n".join(lines) + "\n"
