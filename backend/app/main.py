"""FastAPI application entrypoint.

Run from the repository root:
    .venv\\Scripts\\python -m uvicorn app.main:app --reload --app-dir backend
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import router
from .config import get_settings
from .database import Database
from .events import EventBus
from .llm import LLMClient
from .orchestrator import Orchestrator
from .services import Services

SAMPLE_BRIEF = {
    "business_requirements": (
        "Aurora HVAC runs 20 technicians across three counties. Dispatchers coordinate jobs in "
        "spreadsheets and a shared inbox, while technicians call in status updates. They need one "
        "workspace to intake service requests, schedule and dispatch technicians, capture on-site "
        "notes, and close out jobs with an invoicing handoff. Customers should receive automatic "
        "updates. Management needs first-time fix rate, average response time, technician "
        "utilization and revenue per completed job."
    ),
    "tools_inventory": ["Salesforce", "QuickBooks", "Twilio", "Slack", "Google Workspace"],
    "target_technology": ["Python", "FastAPI", "React", "PostgreSQL"],
    "required_apis": ["Salesforce REST API", "QuickBooks Online API", "Twilio SMS"],
    "data_sources": ["Dispatch SOPs (PDF)", "Historical work orders (CSV)", "Salesforce account export"],
}

SAMPLE_SOURCES = [
    (
        "text",
        "Discovery notes",
        "Dispatchers lose 45 minutes a day reconciling the shared inbox with the spreadsheet. "
        "Technicians want mobile-friendly updates and fewer phone calls. Customers complain about "
        "missed arrival windows. Finance needs job completion data in QuickBooks within 24 hours. "
        "Management reviews first-time fix rate weekly and cannot trust the current spreadsheet.",
    ),
    (
        "note",
        "Integration constraints",
        "Salesforce is the account system of record and must remain so. QuickBooks owns invoicing; "
        "the new tool pushes completed jobs with line items. Twilio handles customer SMS and requires "
        "a verified sender. API rate limits are modest: Salesforce 100k calls/day, QuickBooks 500 "
        "requests/minute. No production credentials during development; sandboxes only.",
    ),
    (
        "text",
        "Dispatch SOP excerpt",
        "Priority rules: no heat in winter or no cooling in a heat advisory is urgent. Safety hazards "
        "are always urgent. A blocked job must be escalated after two unsuccessful vendor contacts or "
        "when 75% of the SLA window has elapsed. All status changes require a note. Invoices over "
        "$5,000 need manager approval before closeout.",
    ),
]


def seed_sample(db: Database) -> None:
    if db.count_projects() > 0:
        return
    project = db.create_project("Aurora HVAC Field Ops", SAMPLE_BRIEF)
    for kind, label, content in SAMPLE_SOURCES:
        db.add_source(project["id"], kind, label, content)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    db = Database(settings.db_path)
    bus = EventBus()
    llm = LLMClient(settings)
    orchestrator = Orchestrator(db, bus, llm, settings)
    app.state.services = Services(
        settings=settings,
        db=db,
        bus=bus,
        llm=llm,
        orchestrator=orchestrator,
    )
    if settings.auto_seed:
        seed_sample(db)
    await orchestrator.recover()
    yield
    for task in list(orchestrator.tasks.values()):
        task.cancel()


settings = get_settings()
app = FastAPI(title="AgentForge API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

_dist = Path(settings.root) / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="ui")
