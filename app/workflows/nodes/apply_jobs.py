"""Apply to previously approved Naukri jobs using terminal-provided answers."""

import logging
from typing import Any

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, expect

from app.browser.manager import open_browser_page
from app.cli.inputs import get_non_empty_text, get_option
from app.database.repositories import ApplicationRepository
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
    with SessionLocal() as session:
        return ApplicationRepository(session).get_approved_jobs()


def _record_application(
    job_id: int,
    status: str,
    responses: list[dict[str, Any]] | None = None,
) -> bool:
    """Persist an application and its responses in one repository transaction."""
    try:
        with SessionLocal.begin() as session:
            ApplicationRepository(session).record_application(
                job_id=job_id,
                status=status,
                responses=responses,
            )
    except Exception:
        logger.exception("Could not persist application outcome for job_id=%s", job_id)
        return False
    return True


def _answer_current_question(
    qna: JobApplicationQnaPage,
    question: str | None = None,
) -> dict[str, Any] | None:
    """Collect and submit one answer; return None when its control is unclear."""
    question = question if question is not None else qna.get_current_question()
    if not question:
        print("No readable application question; stopping this listing.")
        return None

    print(f"\nApplication question: {question}")
    control_type = qna.get_visible_input_type()
    answer: str | None = None
    if control_type == "text":
        answer = get_non_empty_text("Enter your answer (no answer will be inferred):")
        qna.answer_input.locator.fill(answer)
        if qna.answer_input.locator.inner_text().strip() != answer:
            print("Could not verify the entered answer; not saving it.")
            return None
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
            return None
        answer = "/".join(values)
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
            return None
        answer = get_option("Choose the answer you want to submit:", options)
        # Find the selected radio directly under the drawer; searching below
        # the radio-input locator would look for a child of an input element.
        choice = qna.drawer.locator.locator(
            "input[type='radio'][name='radio-button']"
            f"[value={_css_string(answer)}]"
        )
        choice.wait_for(state="attached", timeout=5_000)
        if choice.count() != 1:
            print("Could not uniquely identify the selected radio option.")
            return None
        input_id = choice.get_attribute("id")
        radio_label = (
            qna.drawer.locator.locator(
                f"label[for={_css_string(input_id)}]"
            )
            if input_id
            else choice.locator("xpath=ancestor::label[1]")
        )
        if radio_label.count() == 1 and radio_label.is_visible():
            radio_label.click()
        else:
            choice.check()
        try:
            expect(choice).to_be_checked(timeout=5_000)
        except AssertionError:
            print("Could not verify the radio selection.")
            return None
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
            return None
        print("Available choices: " + ", ".join(options))
        selected = get_non_empty_text(
            "Enter the exact checkbox label(s) you want to submit, separated by commas:"
        )
        answers = [part.strip() for part in selected.split(",") if part.strip()]
        if not answers or any(answer not in options for answer in answers):
            print("Every answer must exactly match one of the displayed choices.")
            return None
        for answer in answers:
            matching_labels = [
                label
                for label in labels
                if label.inner_text().strip() == answer
            ]
            if len(matching_labels) != 1:
                print(f"Could not uniquely identify checkbox option: {answer}")
                return None
            label = matching_labels[0]
            input_id = label.get_attribute("for")
            if not input_id:
                print(f"Could not find the checkbox associated with: {answer}")
                return None
            choice = qna.drawer.locator.locator(
                f"input.mcc__checkbox[id={_css_string(input_id)}]"
            )
            choice.wait_for(state="attached", timeout=5_000)
            if choice.count() != 1:
                print(f"Could not uniquely identify checkbox option: {answer}")
                return None
            label.click()
            try:
                expect(choice).to_be_checked(timeout=5_000)
            except AssertionError:
                print(f"Could not verify checkbox selection: {answer}")
                return None
        answer = ", ".join(answers)
    else:
        print("Unsupported or unclear application control; stopping this listing.")
        return None

    save = qna.save_button.locator
    try:
        save.wait_for(state="visible", timeout=10_000)
        expect(save).to_be_enabled(timeout=10_000)
    except (PlaywrightTimeoutError, AssertionError):
        print("The Q&A save control is unavailable; stopping this listing.")
        return None
    save.click()
    if answer is None:
        return None
    return {
        "question": question,
        "answer": answer,
        "answer_source": "human",
        "ai_reason": None,
    }


def _css_string(value: str) -> str:
    """Quote a string as a CSS attribute value."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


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
            recorded = _record_application(job["id"], "already_applied")
            return {
                "outcome": "already_applied",
                "observed_title": observed_title,
                "recorded_in_database": recorded,
            }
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
        responses: list[dict[str, Any]] = []
        while qna.is_open():
            previous_question = qna.get_current_question()
            if qna.is_final_acknowledgement(previous_question):
                final_acknowledgement_received = True
                break
            try:
                response = _answer_current_question(qna, previous_question)
            except PlaywrightTimeoutError:
                response = None
            if response is None:
                return {
                    "outcome": "not_submitted_needs_user_input",
                    "observed_title": observed_title,
                    "question": qna.get_current_question(),
                }
            responses.append(response)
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
        is_confirmed = confirmation.is_successful(
            expected_job_title=observed_title,
            timeout_ms=45_000 if final_acknowledgement_received else 10_000,
        )
        if not is_confirmed:
            return {
                "outcome": "completion_not_verified",
                "observed_title": observed_title,
            }

        recorded = _record_application(
            job_id=job["id"],
            status="applied_by_app",
            responses=responses,
        )
        return {
            "outcome": "applied_and_confirmed",
            "observed_title": observed_title,
            "recorded_in_database": recorded,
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
            if result.get("recorded_in_database") is False:
                print(
                    "Warning: the application outcome could not be saved "
                    "to the database."
                )
            if result["outcome"] == "blocked_stopped":
                break

    summary = {"found": len(jobs), "outcomes": outcomes}
    return {"info": {"action": "apply", **summary}}
