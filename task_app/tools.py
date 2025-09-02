"""
This module provides tools for the agents to use during execution.
"""
from toolbox_core import ToolboxSyncClient
from functools import lru_cache
from .config import get_settings
from .qdrant_module import qdrant_retrieve

@lru_cache(maxsize=1)
def get_toolbox() -> ToolboxSyncClient:
    """
    Creates and returns a ToolboxSyncClient using configuration settings.
    
    Returns:
        ToolboxSyncClient: A configured toolbox client.
    """
    settings = get_settings()
    return ToolboxSyncClient(settings.TOOLBOX_URL)

@lru_cache(maxsize=1)
def get_toolset():
    """
    Loads and returns a toolset from the toolbox using configuration settings.
    
    Returns:
        The loaded toolset from the toolbox.
    """
    settings = get_settings()
    return get_toolbox().load_toolset(settings.TOOLBOX_TOOLSET)

__all__ = ["get_toolbox", "get_toolset", "qdrant_retrieve"]
