"""LLM configuration module.

Centralizes language model settings in a provider-agnostic way,
allowing switching between LLM providers via environment variables
without modifying node or service code.
"""

from src.agents.llm.config import get_llm

__all__ = ["get_llm"]
