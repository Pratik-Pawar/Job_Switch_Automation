"""Page object for Naukri's application follow-up questions."""

import re

from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
)

from app.platforms.naukri.pages.locator_spec import LocatorSpec


class JobApplicationQnaPage:
    """Read and interact with the question controls in the application drawer."""

    DRAWER_SELECTOR = "._chatBotContainer .chatbot_Drawer.chatbot_right"
    FINAL_ACKNOWLEDGEMENT_MARKERS = (
        "thank you for your responses",
        "thank you for your response",
    )
    QUESTION_SELECTOR = (
        "._chatBotContainer .chatbot_Drawer .chatbot_MessageContainer "
        ".botItem.chatbot_ListItem"
    )

    def __init__(self, page: Page) -> None:
        self.page = page
        drawer = page.locator(self.DRAWER_SELECTOR)
        self.drawer = LocatorSpec(
            locator=drawer,
            name="job_application_qna_drawer",
            description="Open application follow-up Q&A drawer",
            element_type="chatbot drawer",
            identity=(
                "The open right-side application drawer containing bot messages, "
                "response controls, and a scoped Save control."
            ),
        )
        self.current_question = LocatorSpec(
            locator=page.locator(self.QUESTION_SELECTOR).last,
            name="job_application_current_question",
            description="Latest question asked by the application chatbot",
            element_type="bot message text",
            identity=(
                "The last bot message in the application Q&A drawer. Question "
                "wording is dynamic, so read the latest message rather than "
                "matching fixed text."
            ),
        )
        self.answer_input = LocatorSpec(
            locator=drawer.locator(
                ".textArea[contenteditable='true']"
                "[data-placeholder='Type message here...']"
            ),
            name="job_application_answer_input",
            description="Text response area for the current application question",
            element_type="contenteditable textbox",
            identity=(
                "The contenteditable answer area inside the open Q&A drawer. It may "
                "be hidden for questions that use date, radio, or checkbox controls; "
                "use the visible control type for the current question."
            ),
        )
        self.date_day = self._date_locator("DD", "day")
        self.date_month = self._date_locator("MM", "month")
        self.date_year = self._date_locator("YYYY", "year")
        self.radio_choices = LocatorSpec(
            locator=drawer.locator("input[type='radio'][name='radio-button']"),
            name="job_application_radio_choices",
            description="Radio choices for the current application question",
            element_type="repeated radio inputs",
            identity=(
                "Radio input options grouped under the current question in the "
                "application drawer. Inspect their values and verify selection "
                "before saving."
            ),
        )
        self.checkbox_choices = LocatorSpec(
            locator=drawer.locator("input.mcc__checkbox"),
            name="job_application_checkbox_choices",
            description="Checkbox choices for the current application question",
            element_type="repeated checkbox inputs",
            identity=(
                "Checkbox options inside the Q&A drawer. Inputs can be visually "
                "hidden; use their associated visible labels and inspect each "
                "question's available options before selecting."
            ),
        )
        self.choice_labels = LocatorSpec(
            locator=drawer.locator("label.mcc__label"),
            name="job_application_choice_labels",
            description="Visible labels associated with checkbox choices",
            element_type="repeated labels",
            identity=(
                "Visible labels for checkbox choices inside the Q&A drawer. Match "
                "the label's for attribute to the intended checkbox input."
            ),
        )
        self.save_button = LocatorSpec(
            locator=drawer.locator(".sendMsgbtn_container .sendMsg"),
            name="job_application_answer_save",
            description="Save the response to the current application question",
            element_type="keyboard-focusable submit control",
            identity=(
                "The Save control scoped to the open application Q&A drawer, not "
                "the separate Save job button in the job header."
            ),
        )

    def _date_locator(self, placeholder: str, part: str) -> LocatorSpec:
        return LocatorSpec(
            locator=self.page.locator(
                f"{self.DRAWER_SELECTOR} input.dob__input[placeholder='{placeholder}']"
            ),
            name=f"job_application_dob_{part}",
            description=f"{part.title()} portion of date of birth",
            element_type="numeric textbox",
            identity=(
                f"The visible {part} input inside the open Q&A drawer, identified "
                f"by the {placeholder} placeholder."
            ),
        )

    def wait_until_open(self, timeout: int = 10_000) -> bool:
        """Wait for the Q&A drawer to become visible, if this flow uses it."""
        try:
            self.drawer.locator.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError:
            return False
        return True

    def is_open(self) -> bool:
        """Return whether the drawer is visible after its state has been awaited."""
        return self.drawer.locator.is_visible()

    def get_current_question(self) -> str:
        """Wait for the latest bot message to become visible and contain text."""
        question = self.current_question.locator
        try:
            question.wait_for(state="visible", timeout=10_000)
            expect(question).to_have_text(re.compile(r"\S"), timeout=30_000)
        except (PlaywrightTimeoutError, AssertionError):
            return ""
        return question.inner_text().strip()

    def is_final_acknowledgement(self, message: str) -> bool:
        """Identify Naukri's terminal response message, not an answerable question."""
        normalized_message = " ".join(message.casefold().split())
        return any(
            marker in normalized_message
            for marker in self.FINAL_ACKNOWLEDGEMENT_MARKERS
        )

    def get_visible_input_type(self) -> str | None:
        """Wait for a response control, then identify its visible type."""
        if not self.is_open():
            return None

        date_day = self.date_day.locator
        radio = self.radio_choices.locator.first
        checkbox_label = self.choice_labels.locator.first
        text_input = self.answer_input.locator
        response_control = (
            date_day.or_(radio).or_(checkbox_label).or_(text_input)
        )
        try:
            # Naukri can leave its generic editor visible alongside choice
            # labels. Wait on one matching control instead of requiring the
            # union locator to resolve to exactly one element.
            response_control.first.wait_for(state="visible", timeout=10_000)
        except PlaywrightTimeoutError:
            return None

        if date_day.is_visible():
            for field in (self.date_month, self.date_year):
                try:
                    field.locator.wait_for(state="visible", timeout=3_000)
                except PlaywrightTimeoutError:
                    return None
            return "date"
        if radio.is_visible():
            return "radio"
        if checkbox_label.is_visible():
            return "checkbox"
        if text_input.is_visible():
            return "text"
        return None
