"""Graph nodes package for the Nexia agent orchestrator.

This package contains the specialized node functions that compose the
LangGraph state graph:

- orchestrator: Entry-point node that routes conversations based on user
  identification state and increments the turn counter.
- user_resolver: Resolves user identity via cédula lookup or progressive
  registration against the mock database.
- conversator: Generates contextual LLM-powered responses using conversation
  history and user context.
"""
