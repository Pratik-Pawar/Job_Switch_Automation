"""Entry point for the job-search automation application."""

from app.database.session import initialize_database
from app.ai.resume_parser import parse_resume_and_save
from app.browser.manager import open_browser_page

def main() -> None:
    with open_browser_page() as page:
        input("Press Enter to exit") 
if __name__ == "__main__":
    main()
