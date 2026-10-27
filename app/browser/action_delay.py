"""Randomized pauses before browser actions."""

import random
import time

from app.config.settings import settings


def wait_before_browser_action() -> None:
    """Pause for a random configured number of milliseconds before an action."""
    delay_ms = random.randint(
        settings.browser_action_delay_min_ms,
        settings.browser_action_delay_max_ms,
    )
    time.sleep(delay_ms / 1_000)
