"""Apply to previously approved Naukri jobs using terminal-provided answers."""

import logging
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, expect
from sqlalchemy import select

from app.browser.manager import open_browser_page
from app.cli.inputs import get_non_empty_text, get_option
from app.database.models import Job, JobAssessment
from app.database.session import SessionLocal
from app.platforms.naukri.pages.job_application_confirmation_page import (
    JobApplicationConfirmationPage,
)
from app.platforms.naukri.pages.job_application_qna_page import JobApplicationQnaPage
from app.platforms.naukri.pages.job_detail_page import JobDetailPage
from app.workflows.nodes.search_and_fetch_jobs import (
    UnexpectedBehaviourOccurred,
    _notify_user_if_blocker_comes,
)
from app.workflows.state import GraphState

logger = logging.getLogger(__name__)


def _approved_jobs() -> list[dict[str, Any]]:
    """Read jobs whose latest assessment explicitly says apply."""
    statement = (
        select(Job.id, Job.job_url, Job.title, Job.company_name)
        .join(JobAssessment, JobAssessment.job_id == Job.id)
        .where(JobAssessment.decision == "apply")
        .order_by(Job.id)
    )
    with SessionLocal() as session:
        return [dict(row) for row in session.execute(statement).mappings().all()]


def _answer_current_question(
    qna: JobApplicationQnaPage,
    question: str | None = None,
) -> bool:
    """Collect and submit one answer; return false when its control is unclear."""
    question = question if question is not None else qna.get_current_question()
    if not question:
        print("No readable application question; stopping this listing.")
        return False

    print(f"\nApplication question: {question}")
    control_type = qna.get_visible_input_type()
    if control_type == "text":
        answer = get_non_empty_text("Enter your answer (no answer will be inferred):")
        qna.answer_input.locator.fill(answer)
        if qna.answer_input.locator.inner_text().strip() != answer:
            print("Could not verify the entered answer; not saving it.")
            return False
    elif control_type == "date":
        values = [
            get_non_empty_text("Enter date of birth day (DD):"),
            get_non_empty_text("Enter date of birth month (MM):"),
            get_non_empty_text("Enter date of birth year (YYYY):"),
        ]
        fields = [
            qna.date_day.locator,
            qna.date_month.locator,
            qna.date_year.locator,
        ]
        for field, value in zip(fields, values):
            field.fill(value)
        if any(
            field.input_value().strip() != value
            for field, value in zip(fields, values)
        ):
            print("Could not verify all date fields; not saving the response.")
            return False
    elif control_type == "radio":
        qna.radio_choices.locator.last.wait_for(
            state="visible",
            timeout=5_000,
        )
        options = []
        for choice in qna.radio_choices.locator.all():
            value = (choice.get_attribute("value") or "").strip()
            if value:
                options.append(value)
        if not options:
            print("No readable radio options; stopping this listing.")
            return False
        answer = get_option("Choose the answer you want to submit:", options)
        # Match the user's exact selection to an actual radio input value.
        choice = qna.radio_choices.locator.locator(
            f"[value={_css_string(answer)}]"
        )
        choice.first.wait_for(state="attached", timeout=5_000)
        if choice.count() != 1:
            print("Could not uniquely identify the selected radio option.")
            return False
        choice.check()
        try:
            expect(choice).to_be_checked(timeout=5_000)
        except AssertionError:
            print("Could not verify the radio selection.")
            return False
    elif control_type == "checkbox":
        qna.choice_labels.locator.last.wait_for(
            state="visible",
            timeout=5_000,
        )
        labels = qna.choice_labels.locator.all()
        options = [
            label.inner_text().strip()
            for label in labels
            if label.inner_text().strip()
        ]
        if not options:
            print("No readable checkbox labels; stopping this listing.")
            return False
        print("Available choices: " + ", ".join(options))
        selected = get_non_empty_text(
            "Enter the exact checkbox label(s) you want to submit, separated by commas:"
        )
        answers = [part.strip() for part in selected.split(",") if part.strip()]
        if not answers or any(answer not in options for answer in answers):
            print("Every answer must exactly match one of the displayed choices.")
            return False
        for answer in answers:
            matching_labels = [
                label
                for label in labels
                if label.inner_text().strip() == answer
            ]
            if len(matching_labels) != 1:
                print(f"Could not uniquely identify checkbox option: {answer}")
                return False
            label = matching_labels[0]
            input_id = label.get_attribute("for")
            choices = qna.checkbox_choices.locator
            choice = (
                choices.locator(f"#{_css_escape(input_id)}")
                if input_id
                else choices
            )
            choice.first.wait_for(state="attached", timeout=5_000)
            if choice.count() != 1:
                print(f"Could not uniquely identify checkbox option: {answer}")
                return False
            label.click()
            try:
                expect(choice).to_be_checked(timeout=5_000)
            except AssertionError:
                print(f"Could not verify checkbox selection: {answer}")
                return False
    else:
        print("Unsupported or unclear application control; stopping this listing.")
        return False

    save = qna.save_button.locator
    try:
        save.wait_for(state="visible", timeout=10_000)
        expect(save).to_be_enabled(timeout=10_000)
    except (PlaywrightTimeoutError, AssertionError):
        print("The Q&A save control is unavailable; stopping this listing.")
        return False
    save.click()
    return True


def _css_string(value: str) -> str:
    """Quote a string as a CSS attribute value."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _css_escape(value: str) -> str:
    """Escape an element id for use in a CSS selector."""
    return "".join(
        f"\\{ord(char):x} " if not char.isalnum() and char not in "_-" else char
        for char in value
    )


def _process_job(page, job: dict[str, Any]) -> dict[str, Any]:
    """Process one approved listing and return its truthful outcome category."""
    try:
        page.goto(job["job_url"])
        _notify_user_if_blocker_comes(page)
        detail = JobDetailPage(page)
        try:
            detail.title.locator.wait_for(state="visible", timeout=10_000)
            observed_title = detail.title.locator.first.inner_text().strip()
        except PlaywrightTimeoutError:
            observed_title = ""

        action = detail.get_apply_action()
        if action == "already_applied":
            return {"outcome": "already_applied", "observed_title": observed_title}
        if action == "company_site":
            external_url = detail.get_company_site_url()
            logger.info(
                "Skipped company-site application for job_id=%s; exposed_url=%s",
                job["id"],
                external_url or "unavailable",
            )
            return {
                "outcome": "external_company_url_only",
                "observed_title": observed_title,
                "external_url": external_url,
            }
        if action != "apply":
            return {"outcome": "not_submitted_needs_user_input"}

        detail.apply_button.locator.click()
        _notify_user_if_blocker_comes(page)
        qna = JobApplicationQnaPage(page)
        qna.wait_until_open(timeout=10_000)
        final_acknowledgement_received = False
        while qna.is_open():
            previous_question = qna.get_current_question()
            if qna.is_final_acknowledgement(previous_question):
                final_acknowledgement_received = True
                break
            try:
                answer_submitted = _answer_current_question(qna, previous_question)
            except PlaywrightTimeoutError:
                answer_submitted = False
            if not answer_submitted:
                return {
                    "outcome": "not_submitted_needs_user_input",
                    "observed_title": observed_title,
                    "question": qna.get_current_question(),
                }
            try:
                page.wait_for_function(
                    """({drawerSelector, questionSelector, previousQuestion}) => {
                        const drawer = document.querySelector(drawerSelector);
                        if (!drawer || getComputedStyle(drawer).display === "none") {
                            return true;
                        }
                        const questions = document.querySelectorAll(questionSelector);
                        const latest = questions[questions.length - 1];
                        return latest && latest.innerText.trim() !== previousQuestion;
                    }""",
                    arg={
                        "drawerSelector": qna.DRAWER_SELECTOR,
                        "questionSelector": qna.QUESTION_SELECTOR,
                        "previousQuestion": previous_question,
                    },
                    timeout=10_000,
                )
            except Exception:
                return {
                    "outcome": "not_submitted_needs_user_input",
                    "observed_title": observed_title,
                    "question": previous_question,
                }
            _notify_user_if_blocker_comes(page)

        confirmation = JobApplicationConfirmationPage(page)
        return {
            "outcome": (
                "applied_and_confirmed"
                if confirmation.is_successful(
                    expected_job_title=observed_title,
                    timeout_ms=45_000 if final_acknowledgement_received else 10_000,
                )
                else "completion_not_verified"
            ),
            "observed_title": observed_title,
        }
    except UnexpectedBehaviourOccurred:
        logger.error("Stopping the apply batch because Naukri presented a blocker")
        return {"outcome": "blocked_stopped"}
    except Exception:
        logger.exception("Application workflow failed for job_id=%s", job["id"])
        return {"outcome": "completion_not_verified"}


def apply_jobs_node(_state: GraphState) -> dict[str, Any]:
    """Apply sequentially to approved jobs and return a per-job outcome summary."""
    jobs = _approved_jobs()
    if not jobs:
        print("No jobs are currently marked apply.")
        summary: dict[str, Any] = {"found": 0, "outcomes": []}
        return {"info": {"action": "apply", **summary}}

    outcomes: list[dict[str, Any]] = []
    with open_browser_page(load_auth_state=True, tracing=True) as page:
        for job in jobs:
            company = job.get("company_name") or "Unknown company"
            print(f"\nProcessing: {job['title']} — {company}")
            result = _process_job(page, job)
            outcomes.append(
                {"job_id": job["id"], "title": job["title"], **result}
            )
            print(f"Outcome: {result['outcome'].replace('_', ' ')}")
            if result["outcome"] == "blocked_stopped":
                break

    summary = {"found": len(jobs), "outcomes": outcomes}
    return {"info": {"action": "apply", **summary}}
