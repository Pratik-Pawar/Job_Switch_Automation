"""Node for manual Naukri login and Playwright state persistence."""

import logging
import os
from typing import Any

from app.browser.manager import PLAYWRIGHT_STATE_PATH, open_browser_page
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)

NAUKRI_HOME_URL = "https://www.naukri.com/"


def login_to_naukri(_state: GraphState) -> dict[str, Any]:
    """Open Naukri for manual sign-in and save browser state after confirmation."""
    PLAYWRIGHT_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    logger.info("Starting manual Naukri login")

    try:
        with open_browser_page(
            load_auth_state=False,
            headless=False,
            tracing=False,
        ) as page:
            page.goto(NAUKRI_HOME_URL)

            logger.info("Naukri opened; waiting for user to complete sign-in")
            input("Press Enter after login is successful.")

            page.context.storage_state(path=str(PLAYWRIGHT_STATE_PATH))
            logger.info("Saved Naukri Playwright state to %s", PLAYWRIGHT_STATE_PATH)
    except Exception:
        logger.exception("Naukri login or browser-state save failed")
        raise

    return {
        "info": {
            "login_state_saved": True,
            "login_state_path": str(PLAYWRIGHT_STATE_PATH),
        }
    }
