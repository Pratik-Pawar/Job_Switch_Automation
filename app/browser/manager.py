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
logger = logging.getLogger(__name__)


@contextmanager
def open_browser_page() -> Generator[Page, None, None]:
    """Yield a page configured from application settings and close it on exit."""
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S_%f")
    trace_path = TRACE_DIR / f"playwright_trace_{timestamp}.zip"

    with sync_playwright() as playwright:
        logger.info("Launching configured %s browser", settings.browser_type)
        if settings.browser_type == "firefox":
            browser = playwright.firefox.launch(
                headless=settings.headless, args=settings.browser_launch_args
            )
        else:
            # Playwright's bundled Chromium is the Chrome-compatible default.
            browser = playwright.chromium.launch(
                headless=settings.headless, args=settings.browser_launch_args
            )

        context = None
        tracing_started = False
        try:
            context = browser.new_context(user_agent=settings.browser_user_agent)
            context.tracing.start(screenshots=True, snapshots=True, sources=True)
            tracing_started = True
            page = context.new_page()
            page.set_default_timeout(settings.default_timeout_ms)
            page.set_default_navigation_timeout(settings.navigation_timeout_ms)
            yield page
        finally:
            try:
                if context is not None and tracing_started:
                    context.tracing.stop(path=str(trace_path))
                    print(f"Playwright trace saved to: {trace_path}")
                    logger.info("Playwright trace saved to %s", trace_path)
            finally:
                try:
                    if context is not None:
                        context.close()
                finally:
                    browser.close()
