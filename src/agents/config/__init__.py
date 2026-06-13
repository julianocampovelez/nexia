"""Agent node configuration package.

Loads per-node LLM configuration from YAML files in config/nodes/.
"""

from src.agents.config.base import NodeConfig
from src.agents.config.loader import get_node_config

__all__ = ["NodeConfig", "get_node_config"]
