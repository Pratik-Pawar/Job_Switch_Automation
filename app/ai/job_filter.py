"""LLM-backed job filtering with validated structured-output recovery."""

import re
from typing import Any

from langchain.chat_models import init_chat_model

from app.ai.prompts.job_filter_prompt import job_filter_system_prompt

from langchain_core.prompts import ChatPromptTemplate
from app.config.settings import settings
from app.schemas.job_filter_output import JobFilterOutput

prompt = ChatPromptTemplate.from_messages([
    ('system',job_filter_system_prompt),
    ('human','{human_prompt}')
])

llm_init_kwargs = {"temperature": 0, **settings.llm_model_kwargs}
llm_init_kwargs["api_key"] = settings.llm_api_key.get_secret_value()
llm_model = init_chat_model(
    settings.llm_model, **llm_init_kwargs
).with_structured_output(JobFilterOutput, strict=True, include_raw=True)

_JSON_CODE_FENCE = re.compile(
    r"\A\s*```(?:json)?\s*(.*?)\s*```\s*\Z",
    re.I | re.S,
)


def _response_text(raw_response: Any) -> str | None:
    """Extract text content from a LangChain raw message when available."""
    content = getattr(raw_response, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = [
            block["text"]
            for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        ]
        if text_parts:
            return "\n".join(text_parts)
    return None


def _validate_response(response: dict[str, Any]) -> JobFilterOutput:
    """Use structured output when valid, otherwise validate raw JSON text."""
    parsed = response.get("parsed")
    if isinstance(parsed, JobFilterOutput):
        return parsed
    if isinstance(parsed, dict):
        return JobFilterOutput.model_validate(parsed)

    raw_response = response.get("raw")
    print("LLM give raw output : ",raw_response)
    for tool_call in getattr(raw_response, "tool_calls", []):
        arguments = tool_call.get("args")
        if isinstance(arguments, dict):
            return JobFilterOutput.model_validate(arguments)
        if isinstance(arguments, str):
            return JobFilterOutput.model_validate_json(arguments)

    text = _response_text(raw_response)
    if text is not None:
        fenced_match = _JSON_CODE_FENCE.fullmatch(text)
        json_text = fenced_match.group(1) if fenced_match else text.strip()
        return JobFilterOutput.model_validate_json(json_text)

    parsing_error = response.get("parsing_error")
    if parsing_error is not None:
        raise ValueError(
            "The LLM response could not be parsed as JobFilterOutput, and no "
            "recoverable raw JSON content was available."
        ) from parsing_error
    raise ValueError("The LLM returned no parsed or recoverable job-filter output.")


def filter_job(job_details: str) -> JobFilterOutput:
    with open(settings.job_filter_criteria_path, 'r', encoding='utf-8') as file:
        filtering_criteria = file.read().strip()

    human_prompt = (
        "# User job-filtering criteria\n\n"
        f"{filtering_criteria}\n\n"
        "# Job details (JSON data)\n\n"
        "```json\n"
        f"{job_details}\n"
        "```"
    )
    response = llm_model.invoke(
        prompt.invoke({"human_prompt": human_prompt})
    )
    return _validate_response(response)
