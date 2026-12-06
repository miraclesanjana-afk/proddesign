"""Engineering artifacts: architecture, API contract, schema and workflow."""

from __future__ import annotations

import re
from typing import Any

from ..domain import ProductContext


def _pascal(value: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", value)
    return "".join(part[:1].upper() + part[1:] for part in parts) or "Record"


def _singular(plural: str) -> str:
    if plural.endswith("ies"):
        return plural[:-3] + "y"
    if plural.endswith("s"):
        return plural[:-1]
    return plural


def _md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def _has(ctx: ProductContext, needle: str) -> bool:
    return any(needle.lower() in item.lower() for item in ctx.tech)


def build_architecture(ctx: ProductContext, proposal: dict[str, Any]) -> dict[str, Any]:
    frontend = "React + TypeScript SPA" if _has(ctx, "react") else "Web SPA (React recommended)"
    backend = "FastAPI service" if _has(ctx, "fastapi") or _has(ctx, "python") else "Python API service"
    database = "PostgreSQL" if _has(ctx, "postgres") else "PostgreSQL (relational system of record)"
    vector = "pgvector" if _has(ctx, "postgres") else "Chroma (local) / pgvector (production)"
    identity = "SSO/SAML + SCIM" if proposal["archetype"] == "enterprise" else "Email magic link + role-based access"
    return {
        "title": f"{ctx.project_name} · Solution Architecture",
        "proposal": proposal["name"],
        "summary": (
            f"A {proposal['architecture'].lower()} for {ctx.domain}. The browser talks only to the API; "
            f"integration adapters isolate every external system; all writes are audited and idempotent."
        ),
        "declared_stack": ctx.tech,
        "components": [
            {"name": "Web client", "responsibility": f"Role-aware workspace for {', '.join(ctx.roles)}", "tech": frontend},
            {"name": "API service", "responsibility": "Auth, validation, domain rules, pagination, OpenAPI contract", "tech": backend},
            {"name": "Domain modules", "responsibility": f"Intake, {ctx.primary.lower()} lifecycle, assignment, approvals, notifications", "tech": "Python packages behind interfaces"},
            {"name": "Integration adapters", "responsibility": f"One adapter per external system: {', '.join(ctx.integration_candidates) or 'CSV / email'}", "tech": "httpx, retries, circuit breaker, dead-letter table"},
            {"name": "Background worker", "responsibility": "Sync jobs, notification fan-out, embedding refresh, scheduled SLA checks", "tech": "asyncio worker (queue-backed in production)"},
            {"name": "Primary database", "responsibility": f"System of record for {ctx.primary_plural.lower()}, users, audit", "tech": database},
            {"name": "Knowledge index", "responsibility": "Chunks + metadata for cited answers", "tech": vector},
            {"name": "Identity", "responsibility": f"Authentication and roles: {', '.join(ctx.roles)}", "tech": identity},
            {"name": "Object storage", "responsibility": "Attachments, generated exports, audit archives", "tech": "S3-compatible object storage"},
        ],
        "request_flow": [
            "Browser → HTTPS → API service (auth middleware resolves tenant, role and scopes)",
            "API validates the request with the shared schema and loads the aggregate",
            f"Domain rules run (status transition matrix for {ctx.primary.lower()})",
            "Write + outbox event in one transaction",
            "Worker consumes the outbox: external sync, notification, index refresh",
            "Response returns the updated aggregate with a version for optimistic concurrency",
        ],
        "data_model": [
            f"{ctx.customer_table} 1─* {ctx.primary_table}",
            f"{ctx.secondary_table} 1─* {ctx.primary_table} (assignee)",
            f"{ctx.primary_table} 1─* notes, attachments, status_history",
            "integration_events: idempotency key, payload, attempt, state",
            "audit_log: actor, action, object, before/after diff, request id",
        ],
        "security": [
            "Server-side authorization on every route; UI hiding is never the control.",
            "Secrets only in environment/secret manager, never in the database or artifacts.",
            "Field-level redaction for the customer table; audit log is append-only.",
            "Signed, short-lived URLs for attachments.",
            "Rate limiting per user and per integration; webhook signature verification.",
        ],
        "non_functional": [
            "p95 API latency < 300 ms for list/detail; < 2 s for dashboard aggregates.",
            "99.9% monthly availability target; graceful degradation when integrations are down.",
            "RPO 15 minutes / RTO 4 hours via managed Postgres backups.",
            "Structured logs with request id; OpenTelemetry traces; error budget dashboard.",
            "WCAG 2.2 AA frontend; documented browser support matrix.",
        ],
        "deployment": [
            "Containerized API and worker; static frontend on CDN.",
            "Managed Postgres + object storage; vector index in Postgres where possible.",
            "CI: lint, type-check, unit + contract tests, artifact validation, container scan.",
            "Environments: dev → staging with synthetic data → production.",
        ],
    }


def render_architecture(arch: dict[str, Any]) -> str:
    lines = [
        f"# {arch['title']}",
        "",
        f"**Selected proposal:** {arch['proposal']}",
        "",
        arch["summary"],
        "",
        f"**Declared technology:** {', '.join(arch['declared_stack']) or 'none'}",
        "",
        "## Components",
        "",
        _md_table(
            ["Component", "Responsibility", "Technology"],
            [[item["name"], item["responsibility"], item["tech"]] for item in arch["components"]],
        ),
        "",
        "## Request path",
        "",
        *[f"{index}. {step}" for index, step in enumerate(arch["request_flow"], start=1)],
        "",
        "## Data model",
        "",
        "```text",
        *arch["data_model"],
        "```",
        "",
        "## Security",
        "",
        *[f"- {item}" for item in arch["security"]],
        "",
        "## Non-functional requirements",
        "",
        *[f"- {item}" for item in arch["non_functional"]],
        "",
        "## Deployment & operations",
        "",
        *[f"- {item}" for item in arch["deployment"]],
        "",
    ]
    return "\n".join(lines)


def build_openapi(ctx: ProductContext) -> str:
    schema = _pascal(_singular(ctx.primary_table))
    secondary = _pascal(_singular(ctx.secondary_table))
    customer = _pascal(_singular(ctx.customer_table))
    status_enum = ", ".join(f'"{status}"' for status in ctx.statuses)
    table = ctx.primary_table
    lines = [
        "openapi: 3.0.3",
        "info:",
        f"  title: {ctx.project_name} API",
        "  version: 0.1.0",
        f"  description: Generated contract for {ctx.primary_plural.lower()} and supporting resources.",
        "servers:",
        "  - url: http://localhost:8000",
        "tags:",
        f"  - name: {ctx.primary_plural}",
        f"  - name: {ctx.secondary_plural}",
        "  - name: Knowledge",
        "  - name: Integrations",
        "paths:",
        f'  "/api/{table}":',
        "    get:",
        f"      tags: [{ctx.primary_plural}]",
        f"      summary: List {ctx.primary_plural.lower()}",
        "      operationId: listRecords",
        "      parameters:",
        "        - name: status",
        "          in: query",
        "          schema: {type: string}",
        "        - name: assignee_id",
        "          in: query",
        "          schema: {type: string}",
        "        - name: limit",
        "          in: query",
        "          schema: {type: integer, default: 50, maximum: 200}",
        "      responses:",
        '        "200":',
        "          description: A page of records",
        "          content:",
        "            application/json:",
        "              schema:",
        "                type: array",
        "                items:",
        f'                  $ref: "#/components/schemas/{schema}"',
        '        "401":',
        "          description: Unauthenticated",
        "    post:",
        f"      tags: [{ctx.primary_plural}]",
        f"      summary: Create a {ctx.primary.lower()}",
        "      operationId: createRecord",
        "      requestBody:",
        "        required: true",
        "        content:",
        "          application/json:",
        "            schema:",
        f'              $ref: "#/components/schemas/{schema}Create"',
        "      responses:",
        '        "201":',
        "          description: Created",
        "          content:",
        "            application/json:",
        "              schema:",
        f'                $ref: "#/components/schemas/{schema}"',
        '        "422":',
        "          description: Validation error",
        "          content:",
        "            application/json:",
        "              schema:",
        '                $ref: "#/components/schemas/Error"',
        f'  "/api/{table}/{{record_id}}":',
        "    get:",
        f"      tags: [{ctx.primary_plural}]",
        "      operationId: getRecord",
        "      parameters:",
        "        - name: record_id",
        "          in: path",
        "          required: true",
        "          schema: {type: string}",
        "      responses:",
        '        "200":',
        "          description: Record detail",
        "          content:",
        "            application/json:",
        "              schema:",
        f'                $ref: "#/components/schemas/{schema}"',
        '        "404":',
        "          description: Not found",
        "    patch:",
        f"      tags: [{ctx.primary_plural}]",
        "      operationId: updateRecord",
        "      parameters:",
        "        - name: record_id",
        "          in: path",
        "          required: true",
        "          schema: {type: string}",
        "      requestBody:",
        "        required: true",
        "        content:",
        "          application/json:",
        "            schema:",
        f'              $ref: "#/components/schemas/{schema}Create"',
        "      responses:",
        '        "200":',
        "          description: Updated",
        f'  "/api/{table}/{{record_id}}/status":',
        "    post:",
        f"      tags: [{ctx.primary_plural}]",
        "      operationId: updateStatus",
        "      parameters:",
        "        - name: record_id",
        "          in: path",
        "          required: true",
        "          schema: {type: string}",
        "      requestBody:",
        "        required: true",
        "        content:",
        "          application/json:",
        "            schema:",
        '              $ref: "#/components/schemas/StatusUpdate"',
        "      responses:",
        '        "200":',
        "          description: New status applied",
        '        "409":',
        "          description: Illegal transition",
        f'  "/api/{ctx.secondary_table}":',
        "    get:",
        f"      tags: [{ctx.secondary_plural}]",
        f"      summary: List {ctx.secondary_plural.lower()}",
        "      operationId: listAssignees",
        "      responses:",
        '        "200":',
        "          description: Assignees",
        "          content:",
        "            application/json:",
        "              schema:",
        "                type: array",
        "                items:",
        f'                  $ref: "#/components/schemas/{secondary}"',
        '  "/api/analytics/summary":',
        "    get:",
        "      tags: [Knowledge]",
        "      operationId: analyticsSummary",
        "      responses:",
        '        "200":',
        "          description: KPI summary",
        "  /api/knowledge/query:",
        "    post:",
        "      tags: [Knowledge]",
        "      operationId: queryKnowledge",
        "      requestBody:",
        "        required: true",
        "        content:",
        "          application/json:",
        "            schema:",
        '              $ref: "#/components/schemas/KnowledgeQuery"',
        "      responses:",
        '        "200":',
        "          description: Grounded answer with citations",
        '  "/api/integrations/{provider}/webhook":',
        "    post:",
        "      tags: [Integrations]",
        "      operationId: integrationWebhook",
        "      parameters:",
        "        - name: provider",
        "          in: path",
        "          required: true",
        "          schema: {type: string}",
        "      requestBody:",
        "        required: true",
        "        content:",
        "          application/json:",
        "            schema: {type: object, additionalProperties: true}",
        "      responses:",
        '        "202":',
        "          description: Accepted and queued",
        '        "401":',
        "          description: Invalid signature",
        "components:",
        "  schemas:",
        f"    {schema}:",
        "      type: object",
        "      required: [id, title, status, customer_id, created_at]",
        "      properties:",
        "        id: {type: string}",
        "        title: {type: string}",
        "        description: {type: string}",
        f"        status: {{type: string, enum: [{status_enum}]}}",
        "        priority: {type: string, enum: [Low, Medium, High, Urgent]}",
        "        customer_id: {type: string}",
        "        assignee_id: {type: string, nullable: true}",
        "        due_at: {type: string, format: date-time, nullable: true}",
        "        value_cents: {type: integer}",
        "        created_at: {type: string, format: date-time}",
        "        updated_at: {type: string, format: date-time}",
        f"    {schema}Create:",
        "      type: object",
        "      required: [title, customer_id]",
        "      properties:",
        "        title: {type: string, maxLength: 200}",
        "        description: {type: string}",
        "        customer_id: {type: string}",
        "        priority: {type: string, enum: [Low, Medium, High, Urgent]}",
        "        due_at: {type: string, format: date-time, nullable: true}",
        "    StatusUpdate:",
        "      type: object",
        "      required: [status]",
        "      properties:",
        f"        status: {{type: string, enum: [{status_enum}]}}",
        "        note: {type: string, maxLength: 2000}",
        f"    {secondary}:",
        "      type: object",
        "      properties:",
        "        id: {type: string}",
        "        full_name: {type: string}",
        "        email: {type: string, format: email}",
        "        skills: {type: array, items: {type: string}}",
        "    KnowledgeQuery:",
        "      type: object",
        "      required: [question]",
        "      properties:",
        "        question: {type: string, maxLength: 2000}",
        "        top_k: {type: integer, default: 5, maximum: 20}",
        "    Error:",
        "      type: object",
        "      properties:",
        "        code: {type: string}",
        "        message: {type: string}",
        "        request_id: {type: string}",
    ]
    return "\n".join(lines) + "\n"


def build_sql(ctx: ProductContext) -> str:
    note_table = _singular(ctx.primary_table) + "_notes"
    return f"""-- Generated schema · {ctx.project_name}
-- Engine: PostgreSQL (SQLite-compatible with minor type changes)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS {ctx.customer_table} (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    email           TEXT,
    phone           TEXT,
    external_ref    TEXT,
    tenant_id       TEXT NOT NULL DEFAULT 'default',
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS {ctx.secondary_table} (
    id              TEXT PRIMARY KEY,
    full_name       TEXT NOT NULL,
    email           TEXT,
    skills          TEXT,
    active          BOOLEAN NOT NULL DEFAULT TRUE,
    tenant_id       TEXT NOT NULL DEFAULT 'default',
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS {ctx.primary_table} (
    id              TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    description     TEXT,
    status          TEXT NOT NULL DEFAULT '{ctx.statuses[0]}',
    priority        TEXT NOT NULL DEFAULT 'Medium',
    customer_id     TEXT NOT NULL REFERENCES {ctx.customer_table}(id),
    assignee_id     TEXT REFERENCES {ctx.secondary_table}(id),
    due_at          TIMESTAMP,
    value_cents     INTEGER NOT NULL DEFAULT 0,
    source          TEXT NOT NULL DEFAULT 'web',
    tenant_id       TEXT NOT NULL DEFAULT 'default',
    version         INTEGER NOT NULL DEFAULT 1,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS {note_table} (
    id              TEXT PRIMARY KEY,
    record_id       TEXT NOT NULL REFERENCES {ctx.primary_table}(id) ON DELETE CASCADE,
    author_id       TEXT,
    body            TEXT NOT NULL,
    visibility      TEXT NOT NULL DEFAULT 'internal',
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS status_history (
    id              INTEGER PRIMARY KEY,
    record_id       TEXT NOT NULL REFERENCES {ctx.primary_table}(id) ON DELETE CASCADE,
    from_status     TEXT,
    to_status       TEXT NOT NULL,
    actor_id        TEXT,
    note            TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS integration_events (
    id              TEXT PRIMARY KEY,
    provider        TEXT NOT NULL,
    direction       TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    payload         TEXT NOT NULL,
    state           TEXT NOT NULL DEFAULT 'pending',
    attempts        INTEGER NOT NULL DEFAULT 0,
    last_error      TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at    TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_log (
    id              INTEGER PRIMARY KEY,
    actor_id        TEXT,
    action          TEXT NOT NULL,
    object_type     TEXT NOT NULL,
    object_id       TEXT,
    diff            TEXT,
    request_id      TEXT,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_{ctx.primary_table}_status ON {ctx.primary_table}(status, priority);
CREATE INDEX IF NOT EXISTS idx_{ctx.primary_table}_assignee ON {ctx.primary_table}(assignee_id);
CREATE INDEX IF NOT EXISTS idx_{ctx.primary_table}_tenant ON {ctx.primary_table}(tenant_id, created_at);
CREATE INDEX IF NOT EXISTS idx_integration_pending ON integration_events(state, created_at);
CREATE INDEX IF NOT EXISTS idx_audit_object ON audit_log(object_type, object_id);
"""


def build_workflow(ctx: ProductContext, proposal: dict[str, Any]) -> dict[str, Any]:
    api_primary = ctx.apis[0] if ctx.apis else (ctx.tools[0] if ctx.tools else "the primary system of record")
    steps = [
        {"n": 1, "name": "Intake", "actor": f"{ctx.roles[0]} / {ctx.customer}", "system": "Web form, email parser or API", "input": f"{ctx.primary} request or update", "output": "Validated draft record", "failure": "Reject with field errors; keep the raw payload for review"},
        {"n": 2, "name": "Dedupe & enrich", "actor": "System", "system": f"{ctx.customer_table} lookup + {api_primary}", "input": "Draft record", "output": "Linked customer, deduplicated record", "failure": "Queue for manual merge; never block intake"},
        {"n": 3, "name": "Triage", "actor": ctx.roles[0], "system": "Queue + rules engine", "input": "New record", "output": "Priority, category, SLA clock", "failure": "Default priority Medium; flag for review"},
        {"n": 4, "name": "Assignment", "actor": ctx.roles[0], "system": "Assignment board", "input": "Triaged record", "output": f"Assigned {ctx.secondary.lower()}", "failure": "Fallback to team queue if no match"},
        {"n": 5, "name": "Execution", "actor": ctx.roles[1] if len(ctx.roles) > 1 else ctx.roles[0], "system": "Record detail (mobile-ready)", "input": "Assigned record", "output": "Notes, checklist, status updates", "failure": "Blocked state with reason and escalation"},
        {"n": 6, "name": "Blocked follow-up", "actor": ctx.roles[1] if len(ctx.roles) > 1 else ctx.roles[0], "system": "Escalation path + notifications", "input": "Blocked record", "output": "External dependency resolved or escalated", "failure": "Auto-escalate after SLA breach"},
        {"n": 7, "name": "Review & approval", "actor": ctx.roles[-1], "system": "Approval queue", "input": "Completed work with value above threshold", "output": "Approved or returned", "failure": "Return with required changes; audit both decisions"},
        {"n": 8, "name": "Customer communication", "actor": "System", "system": f"{', '.join(ctx.tools[:2]) if ctx.tools else 'Email / SMS'} adapters", "input": "Approved outcome", "output": "Notification delivered", "failure": "Retry with backoff; surface in activity feed"},
        {"n": 9, "name": "Closeout", "actor": ctx.roles[1] if len(ctx.roles) > 1 else ctx.roles[0], "system": "Closeout form", "input": "Approved work", "output": "Final summary, resolution code, attachments", "failure": "Prevent close with required fields highlighted"},
        {"n": 10, "name": "Sync systems of record", "actor": "System", "system": "Outbox worker + adapters", "input": "Closed record", "output": "External systems updated idempotently", "failure": "Dead-letter + alert; manual replay tool"},
        {"n": 11, "name": "Audit & analytics", "actor": "System", "system": "Audit log + KPI pipeline", "input": "All events", "output": f"Updated {ctx.kpis[0].lower()} and dashboards", "failure": "Audit is transactional; analytics can rebuild from events"},
    ]
    mermaid = "\n".join(
        [
            "flowchart LR",
            "  A[Intake] --> B[Validate & dedupe]",
            "  B --> C{Triage}",
            "  C -->|standard| D[Assign]",
            "  C -->|urgent| E[Escalate]",
            "  D --> F[Execute]",
            "  E --> F",
            "  F --> G{Blocked?}",
            "  G -->|yes| H[Dependency follow-up]",
            "  H --> F",
            "  G -->|no| I[Review / approve]",
            "  I --> J[Closeout]",
            "  J --> K[Sync systems of record]",
            "  K --> L[(Audit + analytics)]",
            "  K -.->|failure| M[Dead-letter + alert]",
            "  M -.-> K",
        ]
    )
    epics = [
        {
            "name": "E1 · Foundation, access & audit",
            "stories": [
                {"id": "S1.1", "title": "Sign in with role-based access", "points": 5, "acceptance": ["Each role sees only permitted actions", "Denied API calls return 403 and are audited"]},
                {"id": "S1.2", "title": f"{ctx.customer_table} and {ctx.primary_table} schema + migrations", "points": 5, "acceptance": ["Migrations run forward/backward in CI", "Seed data loads locally"]},
                {"id": "S1.3", "title": "Append-only audit log", "points": 3, "acceptance": ["Every write records actor, before/after, request id", "No update/delete path exists"]},
            ],
        },
        {
            "name": f"E2 · {ctx.primary} lifecycle",
            "stories": [
                {"id": "S2.1", "title": f"Create / edit / detail {ctx.primary.lower()}", "points": 8, "acceptance": ["Validation errors are field-level", "Optimistic concurrency returns 409 on stale version"]},
                {"id": "S2.2", "title": "Status workflow with legal transitions", "points": 8, "acceptance": [f"Transitions: {' → '.join(ctx.statuses)}", "Illegal transition returns 409 and is audited"]},
                {"id": "S2.3", "title": "Assignment and queue views", "points": 5, "acceptance": ["Assign to active person", "Filters persist in the URL"]},
            ],
        },
        {
            "name": "E3 · Integrations & sync",
            "stories": [
                {"id": "S3.1", "title": f"{ctx.apis[0] if ctx.apis else 'Primary system'} adapter", "points": 8, "acceptance": ["Retries with backoff", "Idempotency key prevents duplicates", "Contract tests run against a sandbox"]},
                {"id": "S3.2", "title": "Outbox worker and dead-letter replay", "points": 8, "acceptance": ["At-least-once delivery", "Replay tool is audited"]},
                {"id": "S3.3", "title": "Webhook intake with signature verification", "points": 5, "acceptance": ["Invalid signatures are rejected", "Payloads are stored before processing"]},
            ],
        },
        {
            "name": "E4 · Knowledge assistant",
            "stories": [
                {"id": "S4.1", "title": "Ingestion pipeline + metadata", "points": 8, "acceptance": ["Redaction before embedding", "Re-index on document change"]},
                {"id": "S4.2", "title": "Cited answer endpoint", "points": 8, "acceptance": ["Every claim has a citation", "Refuses when context is insufficient"]},
                {"id": "S4.3", "title": "Eval harness", "points": 5, "acceptance": ["Recall@5 and groundedness reported per run", "Threshold blocks release"]},
            ],
        },
        {
            "name": "E5 · Reporting, admin & launch",
            "stories": [
                {"id": "S5.1", "title": "KPI dashboard", "points": 5, "acceptance": [f"Shows {ctx.kpis[0].lower()} and {ctx.kpis[1].lower()}", "Aggregates refresh at most 5 minutes stale"]},
                {"id": "S5.2", "title": "Admin settings & audit export", "points": 3, "acceptance": ["Roles editable by admin only", "Export is signed and time-limited"]},
                {"id": "S5.3", "title": "Pilot rollout + hypercare", "points": 5, "acceptance": ["Runbook and rollback tested", "Pilot feedback triaged weekly"]},
            ],
        },
    ]
    return {
        "title": f"{ctx.project_name} · End-to-End Workflow",
        "proposal": proposal["name"],
        "narrative": (
            f"A {ctx.primary.lower()} enters once, is enriched and triaged, executed by a "
            f"{ctx.secondary.lower()}, reviewed when value or risk requires it, and then synchronized "
            f"back to the systems the business already owns. Every transition is audited, and every "
            f"external call is retryable."
        ),
        "steps": steps,
        "mermaid": mermaid,
        "epics": epics,
        "nfr": [
            "p95 list/detail latency < 300 ms at 50 concurrent users.",
            "Integration outage must not block core record updates.",
            "Audit retention 24 months; exportable per tenant.",
            "WCAG 2.2 AA, keyboard-complete.",
            "Backups tested quarterly; restore drill recorded.",
        ],
        "rollout": [
            {"phase": "0 · Discovery & data profiling", "exit": "Source inventory signed off; sandbox credentials verified"},
            {"phase": "1 · Core loop + pilot", "exit": "One team using it daily for two weeks; no P1 bugs"},
            {"phase": "2 · Integrations hardening", "exit": "Replay tested; sync reconciliation report is clean"},
            {"phase": "3 · GA + hypercare", "exit": "SLO dashboard green for 30 days; training complete"},
        ],
    }


def render_workflow(workflow: dict[str, Any]) -> str:
    lines = [
        f"# {workflow['title']}",
        "",
        f"**Selected proposal:** {workflow['proposal']}",
        "",
        workflow["narrative"],
        "",
        "## Workflow diagram",
        "",
        "```mermaid",
        workflow["mermaid"],
        "```",
        "",
        "## Step table",
        "",
        _md_table(
            ["#", "Step", "Actor", "System", "Input", "Output", "Failure handling"],
            [
                [step["n"], step["name"], step["actor"], step["system"], step["input"], step["output"], step["failure"]]
                for step in workflow["steps"]
            ],
        ),
        "",
        "## Non-functional requirements",
        "",
        *[f"- {item}" for item in workflow["nfr"]],
        "",
        "## Delivery backlog",
        "",
    ]
    total_points = 0
    for epic in workflow["epics"]:
        lines += [f"### {epic['name']}", ""]
        for story in epic["stories"]:
            total_points += story["points"]
            lines += [
                f"- **{story['id']} · {story['title']}** ({story['points']} pts)",
                *[f"  - [ ] {item}" for item in story["acceptance"]],
            ]
        lines.append("")
    lines += [f"**Total backlog:** {total_points} story points", ""]
    lines += ["## Rollout", ""]
    for phase in workflow["rollout"]:
        lines.append(f"- **{phase['phase']}** → exit: {phase['exit']}")
    lines.append("")
    return "\n".join(lines)
