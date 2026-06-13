"""Agent runtime — shared wrapper for compiled LangGraph instances.

Encapsulates the compiled graph and exposes a minimal interface to invoke
it with a configurable thread_id and close shared resources via an async
callback.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class AgentRuntime:
    """Wrapper compartido del runtime para instancias compiladas de LangGraph.

    Attributes:
        graph: Compiled LangGraph instance.
        close_callback: Optional async function to release shared resources.
    """

    graph: Any
    close_callback: Callable[[], Awaitable[None]] | None = None

    async def ainvoke(self, state: dict[str, Any], thread_id: str) -> dict[str, Any]:
        """Invoca el grafo de forma asíncrona usando un thread_id dado.

        Args:
            state: Input state dict (e.g. {"messages": [...]}).
            thread_id: Conversation identifier for checkpoint retrieval.

        Returns:
            Result state dict from the graph execution.
        """
        return await self.graph.ainvoke(
            state,
            config={"configurable": {"thread_id": thread_id}},
        )

    async def close(self) -> None:
        """Cierra los recursos compartidos del runtime si existe un callback."""
        if self.close_callback is None:
            return

        await self.close_callback()
