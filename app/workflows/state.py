"""Shared state schema for the LangGraph workflow."""

from typing import Any, TypedDict


class GraphState(TypedDict):
    """Minimal workflow state with one flexible information field."""

    info: Any
