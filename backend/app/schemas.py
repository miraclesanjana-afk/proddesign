"""Pydantic request/response contracts for the HTTP API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

AgentId = Literal["orchestrator", "strategy", "research", "ux", "engineering", "demo"]


def _clean_list(values: list[str] | None) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for value in values or []:
        item = " ".join(str(value).split()).strip()
        if item and item.casefold() not in seen:
            seen.add(item.casefold())
            cleaned.append(item)
    return cleaned


class BriefIn(BaseModel):
    business_requirements: str = Field(min_length=10, max_length=30_000)
    tools_inventory: list[str] = Field(default_factory=list)
    target_technology: list[str] = Field(default_factory=list)
    required_apis: list[str] = Field(default_factory=list)
    data_sources: list[str] = Field(default_factory=list)

    @field_validator("tools_inventory", "target_technology", "required_apis", "data_sources")
    @classmethod
    def clean_lists(cls, value: list[str]) -> list[str]:
        return _clean_list(value)


class ProjectIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    brief: BriefIn


class SourceIn(BaseModel):
    kind: Literal["text", "url", "note"] = "text"
    label: str = Field(default="", max_length=160)
    content: str = Field(min_length=1, max_length=200_000)


class DecisionIn(BaseModel):
    gate: str = Field(min_length=1, max_length=80)
    action: Literal["accept", "revise", "reject"]
    proposal_id: str | None = None
    note: str = Field(default="", max_length=4000)


class CommandIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
