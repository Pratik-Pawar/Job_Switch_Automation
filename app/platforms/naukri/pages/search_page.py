"""Page object for Naukri's home-page job search form."""

from playwright.sync_api import Page

from app.browser.action_delay import wait_before_browser_action
from app.platforms.naukri.pages.locator_spec import LocatorSpec


class SearchPage:
    """Fill and submit the search form on Naukri's home page."""

    HOME_URL = "https://www.naukri.com/"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.keywords = LocatorSpec(
            locator=page.get_by_role(
                "textbox", name="Enter skills / designations / companies"
            ),
            name="search_keywords",
            description="Search field for skills, designations, or companies",
            element_type="textbox",
            identity=(
                "This is the leftmost text-entry control in the prominent job-search "
                "form directly below the 'Find your dream job now' heading. It is "
                "followed by the experience selector, then the location field, with "
                "the Search action at the far right. It accepts one or more job "
                "skills, designations, or company keywords and can show suggestions "
                "while the user types. Do not confuse it with the separate mobile "
                "number field much farther down the home page."
            ),
        )
        self.experience = LocatorSpec(
            locator=page.locator("#expereinceDD"),
            name="search_experience",
            description="Experience selector for the job search",
            element_type="dropdown",
            identity=(
                "This is the middle control in the home-page job-search form, between "
                "the keyword entry on its left and location entry on its right. It is "
                "a custom dropdown, not a free-text experience field: activating it "
                "opens a vertical list of choices such as Fresher, 1 year, 2 years, "
                "and so on. Choosing an option closes the list and displays the "
                "chosen experience (for example, '4 years') in the control."
            ),
        )
        self.location = LocatorSpec(
            locator=page.get_by_role("textbox", name="Enter location"),
            name="search_location",
            description="Location field for the job search",
            element_type="textbox",
            identity=(
                "This is the rightmost text-entry control in the home-page job-search "
                "form, immediately after the experience selector and immediately "
                "before the Search action. It accepts a city or other job location; "
                "typing may display location suggestions. It is distinct from the "
                "keyword field on the left and from the unrelated mobile-number "
                "field near the bottom of the page."
            ),
        )
        self.search_button = LocatorSpec(
            locator=page.locator(".qsbSubmit"),
            name="search_submit",
            description="Submits the job search form",
            element_type="clickable text",
            identity=(
                "This is the primary action at the far right of the same prominent "
                "search form beneath the home-page headline. It sits after the "
                "keyword, experience, and location controls and submits those search "
                "criteria to open the job-results page. Other page text may contain "
                "the word 'search'; this action is visually part of the search form, "
                "not a navigation link or a lower-page promotional control."
            ),
        )

    def fill_keywords(self, keywords: str) -> None:
        """Fill the keyword, designation, or company search field."""
        wait_before_browser_action()
        self.keywords.locator.fill(keywords)

    def select_experience(self, years: int) -> None:
        """Select experience from the custom dropdown (0 selects Fresher)."""
        wait_before_browser_action()
        self.experience.locator.click()
        option = (
            "Fresher"
            if years == 0
            else f"{years} year{'s' if years != 1 else ''}"
        )
        option_locator = self.page.locator("#sa-dd-scrollexpereinceDD").get_by_text(
            option, exact=True
        )
        wait_before_browser_action()
        option_locator.click()

    def fill_location(self, location: str) -> None:
        """Fill the location field."""
        wait_before_browser_action()
        self.location.locator.fill(location)

    def fill_search_form(self, keywords: str, years: int, location: str) -> None:
        """Fill all search fields; this does not submit the form."""
        self.fill_keywords(keywords)
        self.select_experience(years)
        self.fill_location(location)

    def submit_search(self) -> None:
        """Submit the currently filled search form."""
        wait_before_browser_action()
        self.search_button.locator.click()
