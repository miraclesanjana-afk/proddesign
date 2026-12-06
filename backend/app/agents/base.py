"""Base class shared by all agents."""

from __future__ import annotations

from ..runtime import RunContext


class BaseAgent:
    id: str = "orchestrator"
    name: str = "Agent"

    def __init__(self, ctx: RunContext) -> None:
        self.ctx = ctx

    async def narrate(self, instruction: str, context: str, fallback: str) -> str:
        return await self.ctx.narrate(self.id, instruction, context, fallback)
