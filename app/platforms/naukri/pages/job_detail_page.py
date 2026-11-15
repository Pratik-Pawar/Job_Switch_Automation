"""Page object for a single Naukri job detail page."""

from urllib.parse import urljoin, urlparse

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from app.platforms.naukri.pages.locator_spec import LocatorSpec


class JobDetailPage:
    """Read the displayed job description and structured detail sections."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.title = LocatorSpec(
            locator=page.locator("main header h1[title]"),
            name="job_detail_title",
            description="Job title heading on the detail page",
            element_type="heading",
            identity=(
                "The main job title is the first prominent heading in the job-header "
                "section near the top of the detail page. It appears above the "
                "company name and the compact experience/salary/location summary, "
                "and before the Job description section. It names the specific "
                "listing being viewed, unlike headings for recommended jobs or "
                "company information farther down the page."
            ),
        )
        self.company = LocatorSpec(
            locator=page.locator('main a[href*="jobs-careers"]'),
            name="job_detail_company",
            description="Company name and careers-page link",
            element_type="link",
            identity=(
                "The employer name is a careers link in the top job-header block, "
                "immediately below the job title and beside company rating/review "
                "information when present. The same employer may appear again in "
                "the lower About the company section; use the header occurrence "
                "associated with this job, not that later company-profile link."
            ),
        )
        self.experience = LocatorSpec(
            locator=page.locator('[class*="jhc__exp__"]'),
            name="job_detail_experience",
            description="Experience requirement in the job-detail header",
            element_type="text",
            identity=(
                "The experience range is shown in the compact job-header summary "
                "directly beneath the title and company block. It is the dedicated "
                "experience item beside the salary and location items, before the "
                "Job description section. Read this header value rather than dates "
                "or experience-like numbers in a walk-in event schedule."
            ),
        )
        self.description = LocatorSpec(
            locator=page.locator('[class*="dang-inner-html"]'),
            name="job_description",
            description="Full job description text",
            element_type="content container",
            identity=(
                "This is the long-form job-content body inside the main left-column "
                "section headed 'Job description'. It begins with description text "
                "such as a role summary and contains paragraphs/lists describing "
                "responsibilities and qualifications. It is distinct from the short "
                "snippet on a results card and from the separate structured detail, "
                "education, and key-skills sections in the same job-description area."
            ),
        )
        self.other_details = LocatorSpec(
            locator=page.locator('[class*="other-details"] [class*="details"]'),
            name="job_other_details",
            description="Role, industry, department, and employment details",
            element_type="repeated text containers",
            identity=(
                "These are the repeated label/value rows in the 'Other details' "
                "subsection of the main job-description area. Each row begins with a "
                "field label such as Role, Industry Type, Department, Employment "
                "Type, or Role Category, followed by its value. This subsection is "
                "separate from the narrative description and from the Education "
                "subsection; there can be several matching rows."
            ),
        )
        self.education = LocatorSpec(
            locator=page.locator('[class*="education"] [class*="details"]'),
            name="job_education",
            description="Education requirements for the job",
            element_type="repeated text containers",
            identity=(
                "These are repeated qualification rows in the subsection explicitly "
                "headed 'Education', within the main job-description area. Rows use "
                "labels such as UG and PG followed by a qualification value. This is "
                "not the nearby Other details subsection; typically there are "
                "separate undergraduate and postgraduate rows."
            ),
        )
        self.key_skills = LocatorSpec(
            locator=page.locator('[class*="key-skill"] a[class*="chip"] span'),
            name="job_key_skills",
            description="Individual key-skill chips",
            element_type="repeated text elements",
            identity=(
                "Each element is the visible text of one individual skill chip in "
                "the 'Key Skills' subsection of the job-description area. The chips "
                "appear together after the description/detail content; each chip "
                "contains one skill name (for example, Continuous Integration or "
                "Python). This is a repeated collection, not one combined skills "
                "paragraph and not the skill tags on a search-results card."
            ),
        )
        self.location = LocatorSpec(
            locator=page.locator('[class*="jhc__location"]'),
            name="job_detail_location",
            description="Job location in the detail-page header",
            element_type="text",
            identity=(
                "The job's location is one item in the compact summary row beneath "
                "the title/company block in the top job header. It appears alongside "
                "experience and salary information; the location text may itself be "
                "a link to jobs in that place. Do not confuse it with locations in "
                "recommended-job cards or the breadcrumb near the page bottom."
            ),
        )
        apply_actions = page.locator('main [class*="apply-button-container"]')
        self.apply_button = LocatorSpec(
            locator=apply_actions.get_by_role("button", name="Apply", exact=True),
            name="job_detail_apply_button",
            description="Apply to the job displayed on the detail page",
            element_type="button",
            identity=(
                "The Apply action in the current job's top-header apply-action "
                "container, beside Save. It is distinct from any Apply action in "
                "recommended-job cards or other page sections."
            ),
        )
        self.company_site_apply_button = LocatorSpec(
            locator=apply_actions.get_by_role(
                "button", name="Apply on company site", exact=True
            ),
            name="job_detail_company_site_apply",
            description="Indicates application continues on the employer's website",
            element_type="button",
            identity=(
                "The current job's top-header action beside Save, with visible text "
                "Apply on company site. Inspect it only; this workflow must not "
                "click it or submit the external application."
            ),
        )
        self.application_status = LocatorSpec(
            locator=apply_actions.locator('[class*="already-applied"]'),
            name="job_detail_application_status",
            description="Application status in the job-detail header",
            element_type="status text",
            identity=(
                "The already-applied status in the current job's top-header "
                "apply-action container, in the position occupied by Apply."
            ),
        )

    @staticmethod
    def _first_text(locator) -> str:
        return locator.first.inner_text().strip() if locator.count() else ""

    def get_job_details(self) -> dict[str, object]:
        """Return the primary job details currently visible on the page."""
        main_text = self.page.locator("main").inner_text()
        return {
            "title": self._first_text(self.title.locator),
            "company": self._first_text(self.company.locator),
            "company_url": self.company.locator.first.get_attribute("href")
            if self.company.locator.count()
            else "",
            "experience": self._first_text(self.experience.locator),
            "location": self._first_text(self.location.locator),
            "header_summary": main_text.split("Job description", 1)[0].strip(),
            "description": self._first_text(self.description.locator),
            "other_details": self.other_details.locator.all_inner_texts(),
            "education": self.education.locator.all_inner_texts(),
            "key_skills": self.key_skills.locator.all_inner_texts(),
        }

    def get_apply_action(self) -> str | None:
        """Wait for and identify the current job's header application action."""
        action_state = (
            self.apply_button.locator
            .or_(self.company_site_apply_button.locator)
            .or_(self.application_status.locator)
        )
        try:
            action_state.wait_for(state="visible", timeout=10_000)
        except PlaywrightTimeoutError:
            return None

        if (
            self.apply_button.locator.count()
            and self.apply_button.locator.first.is_visible()
        ):
            return "apply"
        if (
            self.company_site_apply_button.locator.count()
            and self.company_site_apply_button.locator.first.is_visible()
        ):
            return "company_site"
        if (
            self.application_status.locator.count()
            and self.application_status.locator.first.is_visible()
        ):
            return "already_applied"
        return None

    def get_company_site_url(self) -> str | None:
        """Read an exposed company-site destination without clicking the button.

        Naukri may not expose a destination on the button. In that case this
        method returns ``None`` rather than triggering navigation to discover it.
        """
        button = self.company_site_apply_button.locator
        if not button.count():
            return None

        action = button.first
        candidates = [
            action.get_attribute("href"),
            action.get_attribute("data-href"),
            action.get_attribute("data-url"),
        ]
        action_container = self.page.locator(
            'main [class*="apply-button-container"]'
        )
        for attribute in ("href", "data-href", "data-url"):
            candidates.append(action_container.get_attribute(attribute))
        for anchor in action.locator("a[href]").all():
            candidates.append(anchor.get_attribute("href"))
        for anchor in action_container.locator("a[href]").all():
            candidates.append(anchor.get_attribute("href"))

        for candidate in candidates:
            if candidate and candidate.strip():
                destination = urljoin(self.page.url, candidate.strip())
                parsed_destination = urlparse(destination)
                current_host = urlparse(self.page.url).hostname
                if (
                    parsed_destination.scheme in {"http", "https"}
                    and parsed_destination.hostname
                    and parsed_destination.hostname != current_host
                ):
                    return destination
        return None
