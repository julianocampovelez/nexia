"""YAML-based node configuration loader with caching."""

from functools import lru_cache
from pathlib import Path

import yaml

from src.agents.config.base import NodeConfig

# Directory containing per-node YAML config files
_NODES_DIR = Path(__file__).parent / "nodes"


@lru_cache(maxsize=16)
def get_node_config(node_name: str) -> NodeConfig:
    """Loads and caches a node configuration from its YAML file.

    Args:
        node_name: Name of the node (matches the YAML filename without extension).
            Example: "customer_assistant" loads nodes/customer_assistant.yaml

    Returns:
        NodeConfig with model, provider, and temperature.

    Raises:
        FileNotFoundError: If the YAML file for the node does not exist.
        ValueError: If the YAML content is invalid.
    """
    config_path = _NODES_DIR / f"{node_name}.yaml"

    if not config_path.exists():
        raise FileNotFoundError(
            f"Node config not found: {config_path}. "
            f"Create a YAML file at src/agents/config/nodes/{node_name}.yaml"
        )

    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError(f"Invalid config format in {config_path}: expected a YAML mapping")

    return NodeConfig(**data)
