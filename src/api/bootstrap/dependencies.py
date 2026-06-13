"""FastAPI dependencies — provides shared resources to route handlers."""

from fastapi import Request

from src.agents.runtime import AgentRuntime


def get_orchestrator_runtime(request: Request) -> AgentRuntime:
    """Dependency that retrieves the orchestrator runtime from app state.

    The runtime is initialized during lifespan startup and stored in
    app.state.orchestrator_runtime.

    Usage in router:
        @router.post("/")
        async def handler(runtime: AgentRuntime = Depends(get_orchestrator_runtime)):
            ...
    """
    return request.app.state.orchestrator_runtime
