"""Research & RAG agent: source grounding and the RAG source pack."""

from __future__ import annotations

from ..content.rag_content import build_rag_pack, render_rag_pack
from ..rag import build_index
from .base import BaseAgent


class ResearchAgent(BaseAgent):
    id = "research"
    name = "Research & RAG"

    async def research(self) -> None:
        ctx = self.ctx
        product = ctx.product
        sources = ctx.sources
        evidence: list[dict] = []
        chunk_count = 0
        if sources:
            chunks, index = build_index(sources)
            chunk_count = len(chunks)
            queries = [
                f"{product.domain} business rules and constraints",
                f"{product.primary} lifecycle statuses escalation",
                f"integration {', '.join(product.apis) or 'systems of record'} data ownership",
                "security privacy customer data retention",
            ]
            seen: set[str] = set()
            for query in queries:
                for hit in index.search(query, limit=4):
                    if hit["id"] in seen:
                        continue
                    seen.add(hit["id"])
                    evidence.append({**hit, "query": query})
            evidence = evidence[:12]
            lines = [
                "# Source research",
                "",
                f"{len(sources)} sources → {chunk_count} chunks indexed with BM25 lexical retrieval.",
                "",
            ]
            for item in evidence:
                lines += [
                    f"## {item['source_label']} · chunk {item['position']}",
                    "",
                    f"- Query: *{item['query']}*",
                    f"- Relevance: {item['score']}",
                    "",
                    "> " + " ".join(item["text"].split())[:600],
                    "",
                ]
            report = "\n".join(lines)
        else:
            report = (
                "# Source research\n\nNo sources were provided. The agents will proceed from the business "
                "brief only and will mark low-confidence claims as assumptions.\n"
            )
        ctx.save_artifact("research/evidence.md", report, "markdown", agent=self.id)
        ctx.state["evidence"] = evidence
        ctx.state["chunk_count"] = chunk_count
        confidence = min(0.9, 0.56 + 0.06 * len(sources)) if sources else 0.55
        ctx.set_stage(
            "research",
            f"{len(sources)} sources · {chunk_count} chunks · {len(evidence)} evidence snippets",
            confidence=confidence,
        )
        ctx.handoff(
            self.id,
            "strategy",
            f"{len(evidence)} grounded snippets are ready for PRD synthesis and proposal scoring.",
        )

    async def rag_plan(self) -> None:
        ctx = self.ctx
        product = ctx.product
        proposal = _accepted(ctx.state)
        pack = build_rag_pack(product, proposal)
        ctx.save_artifact("rag/rag-source-pack.md", render_rag_pack(pack, product), "markdown", agent=self.id)
        ctx.save_artifact("rag/rag-source-pack.json", pack, "json", agent=self.id)
        ctx.state["rag_pack"] = {
            "title": pack["title"],
            "sources": len(pack["sources"]),
            "eval_queries": len(pack["eval_queries"]),
        }
        ctx.set_stage(
            "rag_plan",
            f"RAG pack · {len(pack['sources'])} sources · {len(pack['eval_queries'])} eval queries",
            confidence=0.84,
        )
        ctx.handoff(
            self.id,
            "ux",
            "The knowledge pack is defined. Design the assistant entry points and citation UI around it.",
        )


def _accepted(state: dict) -> dict:
    proposal_id = state.get("accepted_proposal_id")
    for proposal in state.get("proposals", []):
        if proposal["id"] == proposal_id:
            return proposal
    proposals = state.get("proposals", [])
    return proposals[0] if proposals else {"id": "prop-lean", "name": "Lean Launch", "archetype": "lean"}
