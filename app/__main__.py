"""Entry point for the job-search automation application."""

import logging

from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

def main() -> None:
    logger.info("Application started")
    from app.workflows.nodes.filter_and_assess_jobs import filter_and_assess_jobs

    filter_and_assess_jobs()
    logger.info("Application finished")
    
if __name__ == "__main__":
    main()
