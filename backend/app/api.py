"""HTTP API: projects, sources, runs, SSE events, HITL decisions, commands, artifacts."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, StreamingResponse

from .orchestrator import STAGES
from .runtime import AGENT_META
from .mailer import build_proposal_message, send_message
from .schemas import CommandIn, DecisionIn, EmailProposalIn, ProjectIn, SourceIn

router = APIRouter(prefix="/api")

MEDIA_BY_KIND = {
    "markdown": "text/markdown",
    "json": "application/json",
    "yaml": "application/yaml",
    "sql": "application/sql",
    "python": "text/x-python",
    "jsx": "text/plain",
    "mermaid": "text/plain",
    "html": "text/html",
    "text": "text/plain",
}


def _services(request: Request) -> Any:
    return request.app.state.services


@router.get("/health")
def health(request: Request) -> dict[str, Any]:
    services = _services(request)
    return {
        "ok": True,
        "llm_mode": services.llm.mode,
        "projects": services.db.count_projects(),
        "version": "0.1.0",
    }


@router.get("/meta")
def meta(request: Request) -> dict[str, Any]:
    services = _services(request)
    return {
        "agents": AGENT_META,
        "stages": [{"id": stage["id"], "title": stage["title"], "agent": stage["agent"]} for stage in STAGES],
        "llm_mode": services.llm.mode,
        "model": services.settings.openai_model if services.llm.live else "mock",
    }


# ------------------------------------------------------------------- projects
@router.post("/projects", status_code=201)
def create_project(payload: ProjectIn, request: Request) -> dict[str, Any]:
    services = _services(request)
    return services.db.create_project(payload.name.strip(), payload.brief.model_dump())


@router.get("/projects")
def list_projects(request: Request) -> list[dict[str, Any]]:
    services = _services(request)
    items = []
    for project in services.db.list_projects():
        latest = services.db.latest_run(project["id"])
        items.append(
            {
                **project,
                "source_count": len(services.db.list_sources(project["id"])),
                "latest_run": (
                    {
                        "id": latest["id"],
                        "status": latest["status"],
                        "stage": latest["stage"],
                        "progress": latest["progress"],
                        "updated_at": latest["updated_at"],
                    }
                    if latest
                    else None
                ),
            }
        )
    return items


@router.get("/projects/{project_id}")
def get_project(project_id: str, request: Request) -> dict[str, Any]:
    services = _services(request)
    project = services.db.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    sources = [
        {
            "id": source["id"],
            "kind": source["kind"],
            "label": source["label"],
            "preview": " ".join(source["content"].split())[:220],
            "characters": len(source["content"]),
            "created_at": source["created_at"],
        }
        for source in services.db.list_sources(project_id)
    ]
    runs = [
        {
            "id": run["id"],
            "status": run["status"],
            "stage": run["stage"],
            "progress": run["progress"],
            "created_at": run["created_at"],
            "updated_at": run["updated_at"],
        }
        for run in services.db.list_runs(project_id)
    ]
    return {**project, "sources": sources, "runs": runs}


@router.post("/projects/{project_id}/sources", status_code=201)
async def add_source(project_id: str, payload: SourceIn, request: Request) -> dict[str, Any]:
    services = _services(request)
    if not services.db.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    existing = services.db.list_sources(project_id)
    if len(existing) >= 30:
        raise HTTPException(status_code=400, detail="A project can hold at most 30 sources")

    content = payload.content.strip()
    label = payload.label.strip()
    kind = payload.kind
    if kind == "url":
        url = content
        if not re.match(r"^https?://", url, re.IGNORECASE):
            raise HTTPException(status_code=400, detail="URL sources must start with http:// or https://")
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
                response = await client.get(url, headers={"User-Agent": "AgentForge/0.1"})
                response.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=f"Could not fetch URL: {exc}") from exc
        if len(response.content) > 2_000_000:
            raise HTTPException(status_code=400, detail="URL content is larger than 2 MB")
        text = response.text
        text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
        text = re.sub(r"(?s)<[^>]+>", " ", text)
        content = re.sub(r"\s+", " ", text).strip()[:200_000]
        label = label or url[:160]
        if not content:
            raise HTTPException(status_code=400, detail="The URL returned no readable text")
    else:
        label = label or f"Note {len(existing) + 1}"
    source = services.db.add_source(project_id, kind, label, content)
    return {
        "id": source["id"],
        "kind": source["kind"],
        "label": source["label"],
        "characters": len(source["content"]),
        "created_at": source["created_at"],
    }


# ------------------------------------------------------------------------ runs
@router.post("/projects/{project_id}/runs", status_code=201)
async def start_run(project_id: str, request: Request) -> dict[str, Any]:
    services = _services(request)
    try:
        return await services.orchestrator.start_run(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request) -> dict[str, Any]:
    services = _services(request)
    detail = services.orchestrator.get_run_detail(run_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Run not found")
    return detail


@router.get("/runs/{run_id}/events")
async def stream_events(run_id: str, request: Request, after: int = 0) -> StreamingResponse:
    services = _services(request)
    if not services.db.get_run(run_id):
        raise HTTPException(status_code=404, detail="Run not found")

    async def generator():
        async with services.bus.subscribe(run_id) as queue:
            last = after
            for event in services.db.list_events(run_id, after=after):
                last = event["seq"]
                yield f"id: {event['seq']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if event["seq"] <= last:
                    continue
                last = event["seq"]
                yield f"id: {event['seq']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/runs/{run_id}/decision")
async def decide(run_id: str, payload: DecisionIn, request: Request) -> dict[str, Any]:
    services = _services(request)
    try:
        return await services.orchestrator.decide(
            run_id, payload.gate, payload.action, payload.proposal_id, payload.note
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/runs/{run_id}/commands")
async def command(run_id: str, payload: CommandIn, request: Request) -> dict[str, Any]:
    services = _services(request)
    try:
        return await services.orchestrator.command(run_id, payload.text)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Run not found") from exc


@router.post("/runs/{run_id}/email-proposal")
def email_proposal(run_id: str, payload: EmailProposalIn, request: Request) -> dict[str, Any]:
    """Email a run's proposal (accepted/recommended/requested) to a recipient."""
    services = _services(request)
    run = services.db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    state = run["state"]
    proposals = state.get("proposals") or []
    if not proposals:
        raise HTTPException(status_code=409, detail="No proposals have been generated for this run yet")

    def _choose() -> dict[str, Any]:
        if payload.proposal_id:
            match = next((p for p in proposals if p.get("id") == payload.proposal_id), None)
            if match:
                return match
        accepted = next(
            (p for p in proposals if p.get("id") == state.get("accepted_proposal_id")), None
        )
        if accepted:
            return accepted
        recommended = next((p for p in proposals if p.get("recommended")), None)
        return recommended or proposals[0]

    proposal = _choose()
    estimate = next(
        (e for e in state.get("estimates", []) if e.get("proposal_id") == proposal.get("id")), None
    )

    # Attach the summary bundle when the run has produced those artifacts.
    artifact_names = {item["name"] for item in services.db.list_artifacts(run_id)}
    attachments: list[tuple[str, bytes]] = []
    for name in ("summary.md", "strategy/proposals.md", "strategy/recommendation.md"):
        if name in artifact_names:
            try:
                path, _kind = _artifact_path(request, run_id, name)
                attachments.append((name, path.read_bytes()))
            except HTTPException:
                continue

    settings = services.settings
    recipient = payload.to or settings.mail_to
    message = build_proposal_message(
        settings,
        recipient=recipient,
        project_name=state.get("project_name") or "AgentForge project",
        run_id=run_id,
        proposal=proposal,
        estimate=estimate,
        recommendation_note=state.get("recommendation_note") or "",
        attachments=attachments,
    )
    result = send_message(settings, message, run_id)
    event_type = {"sent": "mail.sent", "saved": "mail.saved", "failed": "mail.failed"}[result["status"]]
    services.orchestrator._emit_raw(  # noqa: SLF001 - same-package internal helper
        run_id,
        event_type,
        {
            "to": recipient,
            "status": result["status"],
            "detail": result["detail"],
            "proposal_id": proposal.get("id"),
            "proposal_name": proposal.get("name"),
        },
    )
    return {
        "status": result["status"],
        "detail": result["detail"],
        "to": recipient,
        "proposal_id": proposal.get("id"),
        "proposal_name": proposal.get("name"),
        "attachments": [Path(name).name for name, _content in attachments],
        "outbox_path": result.get("outbox_path"),
    }


# ------------------------------------------------------------------- artifacts
@router.get("/runs/{run_id}/artifacts")
def list_artifacts(run_id: str, request: Request) -> list[dict[str, Any]]:
    services = _services(request)
    if not services.db.get_run(run_id):
        raise HTTPException(status_code=404, detail="Run not found")
    return [
        {"name": item["name"], "kind": item["kind"], "meta": item["meta"]}
        for item in services.db.list_artifacts(run_id)
    ]


def _artifact_path(request: Request, run_id: str, name: str) -> tuple[Path, str]:
    services = _services(request)
    if not services.db.get_run(run_id):
        raise HTTPException(status_code=404, detail="Run not found")
    artifacts = {item["name"]: item for item in services.db.list_artifacts(run_id)}
    artifact = artifacts.get(name)
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    path = Path(artifact["path"]).resolve()
    base = (services.settings.artifacts_dir / run_id).resolve()
    if base != path and base not in path.parents:
        raise HTTPException(status_code=403, detail="Invalid artifact path")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Artifact file missing")
    return path, artifact["kind"]


@router.get("/runs/{run_id}/artifacts/{name:path}")
def get_artifact(run_id: str, name: str, request: Request, download: bool = False) -> Any:
    path, kind = _artifact_path(request, run_id, name)
    media_type = MEDIA_BY_KIND.get(kind, "text/plain")
    if kind in {"markdown", "json", "yaml", "sql", "python", "jsx", "mermaid", "text"}:
        return PlainTextResponse(path.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")
    return FileResponse(
        path,
        media_type=media_type,
        filename=Path(name).name if download else None,
    )


@router.get("/runs/{run_id}/preview", response_class=HTMLResponse)
def preview(run_id: str, request: Request) -> HTMLResponse:
    services = _services(request)
    run = services.db.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    demo = run["state"].get("demo") or {}
    name = demo.get("preview")
    if not name:
        raise HTTPException(status_code=404, detail="Demo is not ready for this run")
    path, _ = _artifact_path(request, run_id, name)
    return HTMLResponse(path.read_text(encoding="utf-8"))
