"""Page object for verifying a completed Naukri job application."""

import re

from playwright.sync_api import Page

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

    def get_applied_job_title(self) -> str | None:
        """Return the title from the panel's Applied to message, if present."""
        if not self.panel.locator.count():
            return None
        text = self.panel.locator.inner_text().strip()
        match = re.search(r'Applied to\s+["“](.+?)["”](?:\s|$)', text)
        return match.group(1).strip() if match else None

    def is_successful(self, expected_job_title: str | None = None) -> bool:
        """Require panel, success icon, and Applied to title to confirm success."""
        applied_title = self.get_applied_job_title()
        if not applied_title or not self.success_icon.locator.count():
            return False
        if not self.success_icon.locator.is_visible():
            return False
        return (
            expected_job_title is None
            or applied_title.casefold() == expected_job_title.strip().casefold()
        )
