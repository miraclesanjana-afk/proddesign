"""RAG source-pack design for the accepted proposal."""

from __future__ import annotations

from typing import Any

from ..domain import ProductContext


def _infer_source_type(name: str) -> str:
    lowered = name.lower()
    if lowered.startswith(("http://", "https://")):
        return "Web / API reference"
    if lowered.endswith(".pdf"):
        return "PDF document"
    if lowered.endswith((".csv", ".xlsx", ".tsv")):
        return "Structured export"
    if lowered.endswith((".sql", ".db", ".sqlite")) or "postgres" in lowered or "database" in lowered:
        return "Database schema / export"
    if lowered.endswith((".md", ".txt", ".docx")):
        return "Document"
    if lowered.endswith((".json", ".yaml", ".yml")):
        return "API spec / structured config"
    return "Document"


def build_rag_pack(ctx: ProductContext, proposal: dict[str, Any]) -> dict[str, Any]:
    provided = [
        {
            "name": name,
            "type": _infer_source_type(name),
            "freshness": "Snapshot at ingestion; refresh on change",
            "sensitivity": "Inherit source policy; PII fields redacted",
            "ingestion": "Upload / connector → parse → redact → chunk → embed",
            "provided": True,
        }
        for name in ctx.data_sources
    ]
    standard = [
        {
            "name": "Product requirements and decision log",
            "type": "Internal document",
            "freshness": "Per release",
            "sensitivity": "Internal",
            "ingestion": "Git-backed markdown sync",
            "provided": False,
        },
        {
            "name": f"API references for {', '.join(ctx.apis) if ctx.apis else 'internal services'}",
            "type": "API specification",
            "freshness": "On contract change (CI)",
            "sensitivity": "Internal",
            "ingestion": "OpenAPI spec → section-aware chunks",
            "provided": False,
        },
        {
            "name": f"Historical {ctx.primary_plural.lower()} and resolution notes",
            "type": "Operational records",
            "freshness": "Nightly delta",
            "sensitivity": "Confidential – customer data",
            "ingestion": "Read replica → PII redaction → summarise long threads",
            "provided": False,
        },
        {
            "name": "Support tickets and resolutions",
            "type": "Unstructured text",
            "freshness": "Daily",
            "sensitivity": "Confidential",
            "ingestion": "Ticket API → thread reconstruction → chunk by message",
            "provided": False,
        },
        {
            "name": "Internal SOPs and policy documents",
            "type": "Policy documents",
            "freshness": "Quarterly review",
            "sensitivity": "Internal",
            "ingestion": "Folder sync → heading-aware chunking",
            "provided": False,
        },
    ]
    return {
        "title": f"{ctx.project_name} · RAG Source Pack",
        "proposal": proposal["name"],
        "objective": (
            f"Ground the in-product assistant and the engineering team in the same trusted knowledge: "
            f"{ctx.domain} procedures, {ctx.primary.lower()} history, integration contracts and policy."
        ),
        "sources": provided + standard,
        "chunking": {
            "strategy": "Heading-aware semantic chunks; threads chunked per message with parent context",
            "chunk_tokens": 600,
            "overlap_tokens": 80,
            "min_chunk_tokens": 80,
            "preserve": ["source", "section", "record_id", "updated_at", "tenant", "classification"],
        },
        "metadata_schema": [
            {"field": "source_id", "type": "string", "example": "src_8f2a", "why": "Citation and revocation"},
            {"field": "source_type", "type": "enum", "example": "policy", "why": "Routing and weighting"},
            {"field": "section", "type": "string", "example": "Dispatch > Escalation", "why": "Precise citations"},
            {"field": "tenant", "type": "string", "example": "northwind", "why": "Hard isolation filter"},
            {"field": "classification", "type": "enum", "example": "internal", "why": "Permission-aware retrieval"},
            {"field": "updated_at", "type": "datetime", "example": "2026-11-30T10:00:00Z", "why": "Freshness boost / expiry"},
            {"field": "record_id", "type": "string?", "example": "WO-1042", "why": "Link answer back to the record"},
        ],
        "retrieval": {
            "mode": "Hybrid: BM25 + dense embeddings, reciprocal rank fusion",
            "top_k": 8,
            "rerank_to": 4,
            "filters": [
                "tenant_id = current_tenant",
                "classification IN the requester's clearance set (role-scoped)",
                "updated_at within retention window",
            ],
            "citation_required": True,
            "answer_policy": "Answer only from retrieved context; otherwise say the source pack does not cover it.",
        },
        "guardrails": [
            "Redact PII and secrets before embedding; never index credentials.",
            "Permission-aware retrieval evaluated after ranking, before generation.",
            "Prompt-injection screening on every ingested document.",
            "Every answer carries source, section and timestamp citations.",
            "Refusal path tested: unsupported questions must not be answered.",
            "Per-tenant collections for the enterprise proposal.",
        ],
        "eval_queries": [
            f"How do we handle a {ctx.primary.lower()} that is blocked waiting on the customer?",
            f"What is the SLA for a high-priority {ctx.primary.lower()}?",
            f"Which {ctx.customer.lower()} records are missing a billing address?",
            f"What approval steps apply to a {ctx.primary.lower()} above $5,000?",
            "What changed in the integration contract last quarter?",
        ],
        "metrics": [
            "Groundedness (human-rated): target ≥ 95%",
            "Citation accuracy: target ≥ 98%",
            f"Retrieval recall@5 on the eval set: target ≥ 85%",
            "Correct refusal rate: target ≥ 90%",
            "p95 answer latency: target < 4s",
        ],
        "refresh": "Nightly delta for records; immediate re-index for policy and API documents on change.",
    }


def render_rag_pack(pack: dict[str, Any], ctx: ProductContext) -> str:
    lines = [
        f"# {pack['title']}",
        "",
        f"**Selected proposal:** {pack['proposal']}",
        "",
        pack["objective"],
        "",
        "## Source inventory",
        "",
        "| Source | Type | Freshness | Sensitivity | Ingestion |",
        "|---|---|---|---|---|",
    ]
    for source in pack["sources"]:
        marker = " (provided)" if source["provided"] else ""
        lines.append(
            f"| {source['name']}{marker} | {source['type']} | {source['freshness']} | "
            f"{source['sensitivity']} | {source['ingestion']} |"
        )
    chunking = pack["chunking"]
    lines += [
        "",
        "## Chunking",
        "",
        f"- Strategy: {chunking['strategy']}",
        f"- Chunk size: {chunking['chunk_tokens']} tokens, overlap {chunking['overlap_tokens']}",
        f"- Minimum chunk: {chunking['min_chunk_tokens']} tokens",
        f"- Preserved metadata: {', '.join(chunking['preserve'])}",
        "",
        "## Metadata schema",
        "",
        "| Field | Type | Example | Why |",
        "|---|---|---|---|",
    ]
    for field in pack["metadata_schema"]:
        lines.append(f"| {field['field']} | {field['type']} | {field['example']} | {field['why']} |")
    retrieval = pack["retrieval"]
    lines += [
        "",
        "## Retrieval configuration",
        "",
        f"- Mode: {retrieval['mode']}",
        f"- Retrieve {retrieval['top_k']} → rerank to {retrieval['rerank_to']}",
        f"- Citation required: {retrieval['citation_required']}",
        f"- Answer policy: {retrieval['answer_policy']}",
        "- Filters:",
        *[f"  - {item}" for item in retrieval["filters"]],
        "",
        "## Guardrails",
        "",
        *[f"- {item}" for item in pack["guardrails"]],
        "",
        "## Evaluation set (starter)",
        "",
        *[f"- {item}" for item in pack["eval_queries"]],
        "",
        "## Quality metrics",
        "",
        *[f"- {item}" for item in pack["metrics"]],
        "",
        "## Refresh policy",
        "",
        pack["refresh"],
        "",
    ]
    return "\n".join(lines)
