"""Entry point for the job-search automation application."""

from app.database.session import initialize_database
from app.ai.resume_parser import parse_resume_and_save
from app.browser.manager import open_browser_page
from app.workflows.nodes.filter_and_assess_jobs import filter_and_assess_jobs

def main() -> None:
    filter_and_assess_jobs()
    
if __name__ == "__main__":
    main()
