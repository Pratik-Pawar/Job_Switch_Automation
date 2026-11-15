"""Entry point for the job-search automation application."""

import logging

from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

def main() -> None:
    logger.info("Application started")
    from app.database.session import initialize_database

    initialize_database()
    logger.info("Database initialized")

    from app.workflows.graph import workflow

    workflow.invoke({"info": None})
    logger.info("Application finished")
    
if __name__ == "__main__":
    main()
