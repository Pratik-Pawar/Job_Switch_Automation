"""Node that asks the user which workflow action to run."""

import logging
from typing import Any

from app.cli.inputs import get_option
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)

USER_ACTIONS = (
    "Log into Naukri.com",
    "Search and gather jobs from Naukri.com",
    "Filter jobs",
    "Apply to jobs on Naukri.com",
    "Finish",
)


def user_action_choice(_state: GraphState) -> dict[str, Any]:
    """Prompt for a workflow action and return it through the ``info`` field."""
    action = get_option("What would you like to do?", USER_ACTIONS)
    logger.info("User selected workflow action: %s", action)
    return {"info": action}
