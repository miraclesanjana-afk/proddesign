"""Service container shared by the API and the orchestrator."""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings
from .database import Database
from .events import EventBus
from .llm import LLMClient
from .orchestrator import Orchestrator


@dataclass
class Services:
    settings: Settings
    db: Database
    bus: EventBus
    llm: LLMClient
    orchestrator: Orchestrator
