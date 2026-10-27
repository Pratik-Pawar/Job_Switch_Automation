"""Page object for Naukri search results and pagination."""

import re
from urllib.parse import urljoin

from playwright.sync_api import Locator, Page

from app.browser.action_delay import wait_before_browser_action
from app.platforms.naukri.pages.locator_spec import LocatorSpec


class JobListingPage:
    """Read job cards and navigate result pages."""

    CARD_SELECTOR = ".srp-jobtuple-wrapper"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.job_cards = LocatorSpec(
            locator=page.locator(self.CARD_SELECTOR),
            name="job_result_cards",
            description="Job listing cards on the search-results page",
            element_type="repeated container",
            identity=(
                "Each item is one complete job result in the central results column, "
                "below the result-count/title row and alongside the filters sidebar. "
                "A card groups one job title, company and optional rating/reviews, "
                "experience/location/optional salary, a short description, skill "
                "tags, and posting age. The card has a job-specific data-job-id; use "
                "it as a clue that the container represents one listing. Scope every "
                "child-field lookup to an individual card so values from adjacent "
                "jobs are never mixed."
            ),
        )
        self.next_page = LocatorSpec(
            locator=page.locator("#lastCompMark").get_by_role("link", name="Next"),
            name="pagination_next",
            description="Link to the next page of job results",
            element_type="link",
            identity=(
                "This navigation link is in the dedicated pagination strip at the "
                "bottom of the central job-results column, after the last card. It "
                "follows the numbered page links and advances to the next results "
                "page; its destination is another Naukri search-results URL. Do not "
                "confuse it with 'Next slide' controls in homepage-style carousels."
            ),
        )
        self.previous_page = LocatorSpec(
            locator=page.locator("#lastCompMark").get_by_role(
                "link", name="Previous"
            ),
            name="pagination_previous",
            description="Link to the previous page of job results",
            element_type="link",
            identity=(
                "This navigation link is at the left end of the dedicated pagination "
                "strip at the bottom of the central results column, before the page "
                "numbers. It returns to the prior results page. On the first results "
                "page it is disabled and has no destination, so absence of an href "
                "there is expected rather than evidence of a broken locator."
            ),
        )
        self.page_numbers = LocatorSpec(
            locator=page.locator("#lastCompMark").get_by_role(
                "link", name=re.compile(r"^\d+$")
            ),
            name="pagination_page_numbers",
            description="Numbered links for result pages",
            element_type="link collection",
            identity=(
                "These are the consecutive numeric navigation links grouped in the "
                "dedicated pagination strip at the bottom of the central results "
                "column, between Previous and Next. The current page is visually "
                "marked as selected; other numbers navigate to their corresponding "
                "result pages. Do not match numbers in job titles, descriptions, "
                "ratings, or filters elsewhere on the page."
            ),
        )

    @staticmethod
    def _text_or_empty(scope: Locator, selector: str) -> str:
        locator = scope.locator(selector).first
        return locator.inner_text().strip() if locator.count() else ""

    @staticmethod
    def _absolute_url(href: str | None, base_url: str) -> str:
        return urljoin(base_url, href) if href else ""

    def get_job_links(self) -> list[str]:
        """Return absolute job-detail URLs from the currently loaded cards."""
        links: list[str] = []
        cards = self.job_cards.locator
        for index in range(cards.count()):
            href = cards.nth(index).locator("a.title").first.get_attribute("href")
            absolute = self._absolute_url(href, self.page.url)
            if absolute:
                links.append(absolute)
        return links

    def get_jobs(self) -> list[dict[str, object]]:
        """Return visible listing fields for each result card."""
        results: list[dict[str, object]] = []
        cards = self.job_cards.locator
        for index in range(cards.count()):
            card = cards.nth(index)
            title_link = card.locator("a.title").first
            href = title_link.get_attribute("href")
            if not href:
                continue
            results.append(
                {
                    "title": self._text_or_empty(card, "a.title"),
                    "job_url": self._absolute_url(href, self.page.url),
                    "company": self._text_or_empty(card, "a.comp-name"),
                    "company_url": self._absolute_url(
                        card.locator("a.comp-name").first.get_attribute("href"),
                        self.page.url,
                    ),
                    "rating": self._text_or_empty(card, "a.rating"),
                    "reviews": self._text_or_empty(card, "a.review"),
                    "experience": self._text_or_empty(card, ".exp-wrap"),
                    "location": self._text_or_empty(card, ".loc-wrap"),
                    "salary": self._text_or_empty(card, ".sal-wrap"),
                    "description_snippet": self._text_or_empty(card, ".job-desc"),
                    "skills": [
                        text.strip()
                        for text in card.locator("li.tag-li").all_inner_texts()
                        if text.strip()
                    ],
                    "posted": self._text_or_empty(card, ".job-post-day"),
                }
            )
        return results

    def go_to_next_page(self) -> None:
        """Navigate to the next results page."""
        wait_before_browser_action()
        self.next_page.locator.click()

    def go_to_previous_page(self) -> None:
        """Navigate back if a previous-page href exists."""
        if not self.previous_page.locator.get_attribute("href"):
            raise ValueError("There is no previous results page.")
        wait_before_browser_action()
        self.previous_page.locator.click()

    def go_to_page(self, page_number: int) -> None:
        """Navigate to a numbered results page currently shown in pagination."""
        if page_number < 1:
            raise ValueError("Page numbers start at 1.")
        wait_before_browser_action()
        self.page.locator("#lastCompMark").get_by_role(
            "link", name=str(page_number), exact=True
        ).click()
