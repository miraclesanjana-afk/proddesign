"""UX specification and ASCII wireframes for the accepted proposal."""

from __future__ import annotations

from typing import Any

from ..domain import ProductContext


def _fit(value: str, width: int) -> str:
    value = " ".join(str(value).split())
    if len(value) > width:
        value = value[: max(0, width - 1)] + "…"
    return value.ljust(width)


def _box(content: str, width: int = 74) -> str:
    return "│ " + _fit(content, width - 4) + " │"


def build_ux(ctx: ProductContext, proposal: dict[str, Any]) -> dict[str, Any]:
    screens = [
        {
            "name": "Dashboard",
            "purpose": "Daily operational picture: workload, SLA risk and KPI trend.",
            "components": ["KpiCard ×4", "WorkloadChart", "PriorityQueue", "ActivityFeed", "FilterBar"],
        },
        {
            "name": f"{ctx.primary_plural} list",
            "purpose": "Find, filter, bulk-assign and open records.",
            "components": ["DataTable", "FilterBar", "SavedViews", "BulkActions", "Pagination"],
        },
        {
            "name": f"{ctx.primary} detail",
            "purpose": "Work a record end to end with full context.",
            "components": ["RecordHeader", "StatusStepper", "Timeline", "DetailDrawer", "AssignmentPicker", "CommentComposer"],
        },
        {
            "name": f"New {ctx.primary.lower()}",
            "purpose": "Fast intake with progressive disclosure and duplicate detection.",
            "components": ["Stepper", "FormSection", "CustomerLookup", "AttachmentDropzone", "ReviewSummary"],
        },
        {
            "name": "Knowledge assistant",
            "purpose": "Cited answers grounded in the RAG source pack.",
            "components": ["SearchInput", "AnswerCard", "CitationList", "FeedbackButtons", "FollowUpChips"],
        },
        {
            "name": "Settings & admin",
            "purpose": "Roles, integrations, statuses and audit export.",
            "components": ["Tabs", "RoleMatrix", "IntegrationCard", "AuditTable", "DangerZone"],
        },
    ]
    library = {
        "atoms": ["Button", "IconButton", "Badge", "Input", "Select", "Checkbox", "Avatar", "Tooltip", "Progress", "Toast"],
        "molecules": ["KpiCard", "FilterBar", "RecordRow", "StatusStepper", "ActivityItem", "AssignmentPicker", "CitationChip", "EmptyState"],
        "organisms": ["AppShell", "RecordTable", "DetailDrawer", "IntakeWizard", "CommandPalette", "KnowledgeAnswer"],
    }
    flows = [
        {
            "name": f"Dispatch a {ctx.primary.lower()}",
            "steps": [
                "Dispatcher opens the priority queue",
                f"Selects a {ctx.primary.lower()} and reviews customer history",
                f"Assigns a {ctx.secondary.lower()} with skill and availability match",
                "Customer receives an automatic notification",
                "Record moves to Scheduled and appears in the technician's queue",
            ],
        },
        {
            "name": f"Execute a {ctx.primary.lower()}",
            "steps": [
                "Technician opens the record on mobile-sized viewport",
                "Checks checklist, logs notes and attachments",
                "Marks blocked → escalation path opens",
                "Completes work and captures resolution summary",
            ],
        },
        {
            "name": "Ask the knowledge assistant",
            "steps": [
                "User asks a natural-language question",
                "Answer streams with citations",
                "User opens a citation or leaves feedback",
            ],
        },
        {
            "name": "Manager review",
            "steps": [
                "Manager opens dashboard",
                "Filters blocked and overdue items",
                "Rebalances assignments",
                "Exports the weekly summary",
            ],
        },
    ]
    dashboard = "\n".join(
        [
            "┌──────────────────────────────────────────────────────────────────────────┐",
            _box(f"◈ {ctx.project_name}                    ⌘K search          {ctx.roles[0]} ▾", 74),
            "├──────────────┬───────────────────────────────────────────────────────────┤",
            _box("Overview     │ " + f"{ctx.primary_plural}                            [+ New]", 74),
            _box(f"{ctx.primary_plural:<13}│ ┌────────────┐ ┌────────────┐ ┌────────────┐", 74),
            _box(f"{ctx.secondary_plural:<13}│ │ {_fit(ctx.kpis[0], 10)} │ │ {_fit(ctx.kpis[1], 10)} │ │ Open items │", 74),
            _box("Knowledge    │ │   84%      │ │   2.1 hrs  │ │    42      │", 74),
            _box("Settings     │ └────────────┘ └────────────┘ └────────────┘", 74),
            _box("             │  [All] [Mine] [Blocked]            filter ▾  sort ▾", 74),
            _box("             │ ┌────────┬─────────────────┬──────────────┬──────────┐", 74),
            _box("             │ │ ID     │ " + _fit(ctx.primary, 15) + " │ " + _fit(ctx.customer, 12) + " │ Status   │", 74),
            _box("             │ ├────────┼─────────────────┼──────────────┼──────────┤", 74),
            _box(f"             │ │ {ctx.records[0]['id']:<6} │ {_fit(ctx.records[0]['title'], 15)} │ {_fit(ctx.records[0]['customer'], 12)} │ {_fit(ctx.records[0]['status'], 8)} │", 74),
            _box(f"             │ │ {ctx.records[1]['id']:<6} │ {_fit(ctx.records[1]['title'], 15)} │ {_fit(ctx.records[1]['customer'], 12)} │ {_fit(ctx.records[1]['status'], 8)} │", 74),
            _box(f"             │ │ {ctx.records[2]['id']:<6} │ {_fit(ctx.records[2]['title'], 15)} │ {_fit(ctx.records[2]['customer'], 12)} │ {_fit(ctx.records[2]['status'], 8)} │", 74),
            _box(f"             │ │ {ctx.records[3]['id']:<6} │ {_fit(ctx.records[3]['title'], 15)} │ {_fit(ctx.records[3]['customer'], 12)} │ {_fit(ctx.records[3]['status'], 8)} │", 74),
            _box("             │ └────────┴─────────────────┴──────────────┴──────────┘", 74),
            "└──────────────┴───────────────────────────────────────────────────────────┘",
        ]
    )
    detail = "\n".join(
        [
            "┌──────────────────────────────────────────────────────────────────────────┐",
            _box(f"‹ Back   {ctx.primary} {ctx.records[0]['id']}   {ctx.records[0]['title']}", 74),
            _box(f"{ctx.records[0]['customer']} · {ctx.records[0]['assignee']} · due {ctx.records[0]['due']}", 74),
            "├────────────────────────────────────────────────┬─────────────────────────┤",
            _box("Status   ●───●───○───○───○   " + "  ".join(s[:4] for s in ctx.statuses[:5]), 48) + "│ Details                 │",
            _box("", 48) + "│ Priority   High         │",
            _box("Timeline", 48) + "│ Source     Web intake   │",
            _box("10:02  Created via web form", 48) + "│ SLA        4h remaining │",
            _box("10:05  Triaged by dispatcher", 48) + "│ Value      $1,275       │",
            _box("10:12  Assigned to " + ctx.records[0]["assignee"], 48) + "│ Tags       2            │",
            _box("11:40  Status → Scheduled", 48) + "│                         │",
            _box("", 48) + "│ Linked                  │",
            _box("Notes", 48) + "│ • INV-2081              │",
            _box("Customer reported intermittent failure.", 48) + "│ • Quote Q-771           │",
            _box("Access code provided for unit 12.", 48) + "│                         │",
            "├────────────────────────────────────────────────┴─────────────────────────┤",
            _box("[ Update status ]  [ Add note ]  [ Notify customer ]        [ Escalate ]", 74),
            "└──────────────────────────────────────────────────────────────────────────┘",
        ]
    )
    notes = [
        "8-point spacing scale; 4px radius controls, 12px cards.",
        "Status is never color-only: dot + label, accessible contrast.",
        "Density toggle for power users; comfortable by default.",
        "Keyboard-first: ⌘K palette, J/K row navigation, Enter to open.",
        "Every screen defines loading, empty, error and permission-denied states.",
        f"Primary CTA per screen is singular: New {ctx.primary.lower()} on lists, Update status on detail.",
    ]
    accessibility = [
        "WCAG 2.2 AA contrast for all text and status badges.",
        "Visible focus rings; logical tab order; skip links.",
        "aria-live regions for status changes and assistant streaming.",
        "Respect prefers-reduced-motion for timeline and graph animations.",
        "Forms: label + description + error tied via aria-describedby.",
    ]
    return {
        "title": f"{ctx.project_name} · UX Specification",
        "proposal": proposal["name"],
        "principles": [
            "One queue of truth per role",
            "Context travels with the record",
            "Two clicks to any status change",
            "Explain before automating",
        ],
        "screens": screens,
        "component_library": library,
        "flows": flows,
        "wireframes": {"dashboard": dashboard, "detail": detail},
        "design_notes": notes,
        "accessibility": accessibility,
        "tokens": {
            "spacing": "4 / 8 / 12 / 16 / 24 / 32 / 48",
            "radius": "4 (controls), 8 (panels), 12 (cards), 999 (pills)",
            "type_scale": "12 caption, 14 body, 16 emphasis, 20 h3, 28 h2, 40 h1",
            "status_colors": {"neutral": "slate", "active": "blue", "success": "green", "warning": "amber", "danger": "red"},
        },
    }


def render_ux(ux: dict[str, Any], ctx: ProductContext) -> str:
    lines = [
        f"# {ux['title']}",
        "",
        f"**Selected proposal:** {ux['proposal']}",
        "",
        "## Principles",
        "",
        *[f"- {item}" for item in ux["principles"]],
        "",
        "## Screen inventory",
        "",
        "| Screen | Purpose | Key components |",
        "|---|---|---|",
        *[
            f"| {screen['name']} | {screen['purpose']} | {', '.join(screen['components'])} |"
            for screen in ux["screens"]
        ],
        "",
        "## Component library",
        "",
    ]
    for layer, items in ux["component_library"].items():
        lines += [f"**{layer.title()}**", "", *[f"- {item}" for item in items], ""]
    lines += ["## Key user flows", ""]
    for flow in ux["flows"]:
        lines.append(f"### {flow['name']}")
        lines += [f"{index}. {step}" for index, step in enumerate(flow["steps"], start=1)]
        lines.append("")
    lines += [
        "## Wireframes",
        "",
        "### Dashboard",
        "",
        "```text",
        ux["wireframes"]["dashboard"],
        "```",
        "",
        f"### {ctx.primary} detail",
        "",
        "```text",
        ux["wireframes"]["detail"],
        "```",
        "",
        "## Design notes",
        "",
        *[f"- {item}" for item in ux["design_notes"]],
        "",
        "## Accessibility",
        "",
        *[f"- {item}" for item in ux["accessibility"]],
        "",
        "## Design tokens",
        "",
    ]
    tokens = ux["tokens"]
    lines += [
        f"- Spacing: {tokens['spacing']}",
        f"- Radius: {tokens['radius']}",
        f"- Type scale: {tokens['type_scale']}",
        f"- Status colors: {tokens['status_colors']}",
        "",
    ]
    return "\n".join(lines)
