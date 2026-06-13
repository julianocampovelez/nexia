"""Base configuration model for agent nodes."""

from pydantic import BaseModel


class NodeConfig(BaseModel):
    """Per-node LLM configuration.

    Each node can have its own model, provider, and temperature
    to optimize for its specific task (extraction vs conversation).
    """

    model: str
    provider: str
    temperature: float
