"""Entry point for the job-search automation application."""

from app.database.session import initialize_database
from app.ai.resume_parser import parse_resume_and_save

def main() -> None:
    parse_resume_and_save()
if __name__ == "__main__":
    main()
