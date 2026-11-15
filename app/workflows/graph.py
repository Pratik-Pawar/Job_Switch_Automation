"""LangGraph entry point for the user-directed workflow."""

import logging
from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.workflows.nodes.login_to_naukri import login_to_naukri
from app.workflows.nodes.apply_jobs import apply_jobs_node
from app.workflows.nodes.search_and_fetch_jobs import search_and_fetch_jobs_node
from app.workflows.nodes.filter_and_assess_jobs import (
    filter_and_assess_jobs_node,
)
from app.workflows.nodes.user_action_choice import (
    USER_ACTIONS,
    user_action_choice,
)
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)

LOGIN_ACTION = USER_ACTIONS[0]
SEARCH_ACTION = USER_ACTIONS[1]
FILTER_ACTION = USER_ACTIONS[2]
APPLY_ACTION = USER_ACTIONS[3]
FINISH_ACTION = USER_ACTIONS[-1]


def route_after_user_action(
    state: GraphState,
) -> Literal[
    "login_to_naukri",
    "search_and_fetch_jobs",
    "filter_and_assess_jobs",
    "apply_jobs",
    "user_action_choice",
    "__end__",
]:
    """Return the destination node name for the selected action."""
    action = state["info"]
    if action == LOGIN_ACTION:
        return "login_to_naukri"
    if action == SEARCH_ACTION:
        return "search_and_fetch_jobs"
    if action == FILTER_ACTION:
        return "filter_and_assess_jobs"
    if action == APPLY_ACTION:
        return "apply_jobs"
    if action == FINISH_ACTION:
        return END

    logger.warning(
        "Workflow action is not connected yet: %s. Choose another action.",
        action,
    )
    return "user_action_choice"


def build_workflow():
    """Create and compile the initial menu-and-login graph."""
    builder = StateGraph(GraphState)
    builder.add_node("user_action_choice", user_action_choice)
    builder.add_node("login_to_naukri", login_to_naukri)
    builder.add_node("search_and_fetch_jobs", search_and_fetch_jobs_node)
    builder.add_node("filter_and_assess_jobs", filter_and_assess_jobs_node)
    builder.add_node("apply_jobs", apply_jobs_node)

    builder.add_edge(START, "user_action_choice")
    builder.add_conditional_edges(
        "user_action_choice",
        route_after_user_action,
    )
    builder.add_edge("login_to_naukri", "user_action_choice")
    builder.add_edge("search_and_fetch_jobs", "user_action_choice")
    builder.add_edge("filter_and_assess_jobs", "user_action_choice")
    builder.add_edge("apply_jobs", "user_action_choice")
    return builder.compile()


workflow = build_workflow()
