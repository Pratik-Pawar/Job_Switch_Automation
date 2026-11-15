"""Page object for verifying a completed Naukri job application."""

import re

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from app.platforms.naukri.pages.locator_spec import LocatorSpec


class JobApplicationConfirmationPage:
    """Read the success cues on Naukri's application confirmation page."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.panel = LocatorSpec(
            locator=page.locator("main .acp-header-container"),
            name="job_application_confirmation_panel",
            description="Main panel shown after a successful application",
            element_type="confirmation container",
            identity=(
                "The primary confirmation panel near the top of the main content. "
                "It contains the success icon and the Applied to message with the "
                "job title."
            ),
        )
        self.success_icon = LocatorSpec(
            locator=self.panel.locator.locator("img[alt='success-icon']"),
            name="job_application_success_icon",
            description="Success indicator within the confirmation panel",
            element_type="image",
            identity=(
                "The success-icon image inside the main application confirmation "
                "panel, alongside the Applied to job-title message."
            ),
        )
        self.applied_message = LocatorSpec(
            locator=self.panel.locator.get_by_text(
                re.compile(r'Applied to\s+["“].+?["”]')
            ),
            name="job_application_applied_message",
            description="Message identifying the job confirmed as applied",
            element_type="confirmation text",
            identity=(
                "The non-empty Applied to message inside the main application "
                "confirmation panel, including the title of the applied job."
            ),
        )

    def get_applied_job_title(self) -> str | None:
        """Wait for and return the title from the Applied to message."""
        try:
            self.panel.locator.wait_for(state="visible", timeout=10_000)
            self.applied_message.locator.first.wait_for(
                state="visible",
                timeout=10_000,
            )
        except PlaywrightTimeoutError:
            return None
        text = self.panel.locator.inner_text().strip()
        match = re.search(r'Applied to\s+["“](.+?)["”](?:\s|$)', text)
        return match.group(1).strip() if match else None

    def is_successful(
        self,
        expected_job_title: str | None = None,
        timeout_ms: int = 10_000,
    ) -> bool:
        """Wait for and validate the panel, success icon, and Applied to title."""
        try:
            self.panel.locator.wait_for(state="visible", timeout=timeout_ms)
            self.success_icon.locator.wait_for(state="visible", timeout=timeout_ms)
            self.applied_message.locator.first.wait_for(
                state="visible",
                timeout=timeout_ms,
            )
        except PlaywrightTimeoutError:
            return False

        applied_title = self.get_applied_job_title()
        if not applied_title:
            return False
        return (
            expected_job_title is None
            or applied_title.casefold() == expected_job_title.strip().casefold()
        )
