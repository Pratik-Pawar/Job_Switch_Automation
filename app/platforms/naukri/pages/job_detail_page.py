"""Page object for a single Naukri job detail page."""

from playwright.sync_api import Page

from app.platforms.naukri.pages.locator_spec import LocatorSpec


class JobDetailPage:
    """Read the displayed job description and structured detail sections."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.title = LocatorSpec(
            locator=page.locator("h1"),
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
