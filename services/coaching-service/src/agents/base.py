"""Base agent class for the Multi-Agent Coaching System."""

import abc
import logging
import time
from typing import Any

from src.models.agent_models import AgentContext, AgentResult

logger = logging.getLogger(__name__)


class BaseAgent(abc.ABC):
    """Abstract base class for all coaching agents.

    Every agent:
    - Receives a shared AgentContext (read/write)
    - Returns an AgentResult with typed output, timing, and status
    - Has a fallback path if it fails (graceful degradation)
    """

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Unique agent identifier used in pipeline tracking."""
        ...

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Human-readable description for audit trail."""
        ...

    async def execute(self, context: AgentContext) -> AgentResult:
        """Run the agent with error handling, timing, and fallback.

        Subclasses implement ``_run()`` instead of overriding this.
        """
        start_time = time.time()
        try:
            output = await self._run(context)
            duration_ms = (time.time() - start_time) * 1000
            return AgentResult(
                agent_name=self.name,
                success=True,
                output=output,
                duration_ms=duration_ms,
                fallback_used=False,
            )
        except Exception as e:
            logger.error("Agent '%s' failed: %s", self.name, e, exc_info=True)
            duration_ms = (time.time() - start_time) * 1000
            try:
                fallback_output = await self._fallback(context, e)
            except Exception as fb_err:
                logger.error(
                    "Agent '%s' fallback also failed: %s",
                    self.name,
                    fb_err,
                    exc_info=True,
                )
                fallback_output = None
            return AgentResult(
                agent_name=self.name,
                success=True,  # graceful degradation counts as success
                output=fallback_output,
                duration_ms=duration_ms,
                fallback_used=True,
                error_message=str(e),
            )

    @abc.abstractmethod
    async def _run(self, context: AgentContext) -> Any:
        """Core agent logic. Raise on failure; execute() handles fallback."""
        ...

    @abc.abstractmethod
    async def _fallback(self, context: AgentContext, error: Exception) -> Any:
        """Return a safe default output when ``_run()`` fails."""
        ...
