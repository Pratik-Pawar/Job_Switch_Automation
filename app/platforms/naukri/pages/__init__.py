"""Naukri page objects, locators, and page-level actions."""

from app.platforms.naukri.pages.job_application_confirmation_page import (
    JobApplicationConfirmationPage,
)
from app.platforms.naukri.pages.job_application_qna_page import JobApplicationQnaPage
from app.platforms.naukri.pages.job_detail_page import JobDetailPage
from app.platforms.naukri.pages.job_listing_page import JobListingPage
from app.platforms.naukri.pages.search_page import SearchPage

__all__ = [
    "JobApplicationConfirmationPage",
    "JobApplicationQnaPage",
    "JobDetailPage",
    "JobListingPage",
    "SearchPage",
]
