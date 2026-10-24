"""Entry point for the job-search automation application."""

from app.database.session import initialize_database


def main() -> None:
    initialize_database()

    from app.workflows.nodes import search_and_fetch_jobs

    search_and_fetch_jobs.search_and_fetch_jobs()


if __name__ == "__main__":
    main()
