"""Create and manage a configured Playwright browser page."""

from contextlib import contextmanager
from datetime import datetime
import logging
from pathlib import Path
from typing import Generator

from playwright.sync_api import Page, sync_playwright

from app.config.settings import settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACE_DIR = PROJECT_ROOT / "logs" / "trace"
PLAYWRIGHT_STATE_PATH = PROJECT_ROOT.parent / "naukri_playwright_state.json"
logger = logging.getLogger(__name__)


@contextmanager
def open_browser_page(
    load_auth_state: bool = False,
    *,
    headless: bool | None = None,
    tracing: bool = True,
) -> Generator[Page, None, None]:
    """Yield a configured page, optionally loading saved authentication state."""
    if load_auth_state and not PLAYWRIGHT_STATE_PATH.is_file():
        raise FileNotFoundError(
            f"Saved Playwright state not found: {PLAYWRIGHT_STATE_PATH}"
        )

    trace_path = None
    if tracing:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S_%f")
        trace_path = TRACE_DIR / f"playwright_trace_{timestamp}.zip"

    with sync_playwright() as playwright:
        logger.info("Launching configured %s browser", settings.browser_type)
        launch_headless = settings.headless if headless is None else headless
        if settings.browser_type == "firefox":
            browser = playwright.firefox.launch(
                headless=launch_headless, args=settings.browser_launch_args
            )
        else:
            # Playwright's bundled Chromium is the Chrome-compatible default.
            browser = playwright.chromium.launch(
                headless=launch_headless, args=settings.browser_launch_args
            )

        context = None
        tracing_started = False
        try:
            context_options = {"user_agent": settings.browser_user_agent}
            if load_auth_state:
                context_options["storage_state"] = str(PLAYWRIGHT_STATE_PATH)
                logger.info("Loading saved Playwright authentication state")
            context = browser.new_context(**context_options)
            if tracing:
                context.tracing.start(screenshots=True, snapshots=True, sources=True)
                tracing_started = True
            page = context.new_page()
            page.set_default_timeout(settings.default_timeout_ms)
            page.set_default_navigation_timeout(settings.navigation_timeout_ms)
            yield page
        finally:
            try:
                if context is not None and tracing_started and trace_path is not None:
                    context.tracing.stop(path=str(trace_path))
                    print(f"Playwright trace saved to: {trace_path}")
                    logger.info("Playwright trace saved to %s", trace_path)
            finally:
                try:
                    if context is not None:
                        context.close()
                finally:
                    browser.close()
