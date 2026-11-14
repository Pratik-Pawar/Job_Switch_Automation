"""LangGraph entry point for the user-directed workflow."""

import logging
from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.workflows.nodes.login_to_naukri import login_to_naukri
from app.workflows.nodes.user_action_choice import (
    USER_ACTIONS,
    user_action_choice,
)
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)

LOGIN_ACTION = USER_ACTIONS[0]
FINISH_ACTION = USER_ACTIONS[-1]


def route_after_user_action(
    state: GraphState,
) -> Literal["login", "finish", "menu"]:
    """Route the selected action to its node or return to the menu if pending."""
    action = state["info"]
    if action == LOGIN_ACTION:
        return "login"
    if action == FINISH_ACTION:
        return "finish"

    logger.warning(
        "Workflow action is not connected yet: %s. Choose another action.",
        action,
    )
    return "menu"


def build_workflow():
    """Create and compile the initial menu-and-login graph."""
    builder = StateGraph(GraphState)
    builder.add_node("user_action_choice", user_action_choice)
    builder.add_node("login_to_naukri", login_to_naukri)

    builder.add_edge(START, "user_action_choice")
    builder.add_conditional_edges(
        "user_action_choice",
        route_after_user_action,
        {
            "login": "login_to_naukri",
            "finish": END,
            "menu": "user_action_choice",
        },
    )
    builder.add_edge("login_to_naukri", "user_action_choice")
    return builder.compile()


workflow = build_workflow()
