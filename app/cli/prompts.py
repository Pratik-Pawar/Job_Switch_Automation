"""Reusable, validated terminal prompts."""

from collections.abc import Sequence


def prompt_for_option(description: str, options: Sequence[str]) -> str:
    """Display numbered options and return the selected option.

    The user must enter a displayed option number. Invalid input is explained
    and retried; an empty or malformed option list is rejected immediately.
    """
    if isinstance(options, str):
        raise TypeError("options must be a sequence of strings, not one string")

    choices = [option.strip() for option in options if isinstance(option, str)]
    if len(choices) != len(options):
        raise TypeError("every option must be a string")
    if not choices or any(not option for option in choices):
        raise ValueError("provide at least one non-empty option")

    question = description.strip()
    if not question:
        raise ValueError("description must not be empty")

    print(f"\n{question}")
    for index, option in enumerate(choices, start=1):
        print(f"  {index}. {option}")

    while True:
        answer = input(f"Enter a number (1-{len(choices)}): ").strip()
        try:
            selected_index = int(answer)
        except ValueError:
            print("Please enter the number of one of the listed options.")
            continue

        if 1 <= selected_index <= len(choices):
            return choices[selected_index - 1]

        print(f"Please enter a number from 1 to {len(choices)}.")


def prompt_for_text(description: str) -> str:
    """Display a question and return a non-empty, whitespace-trimmed answer."""
    question = description.strip()
    if not question:
        raise ValueError("description must not be empty")

    print(f"\n{question}")
    while True:
        answer = input("> ").strip()
        if answer:
            return answer
        print("Your answer cannot be empty. Please enter a response.")


def prompt_for_int(
    description: str,
    min_value: int | None = None,
    max_value: int | None = None,
) -> int:
    """Display a question and return an integer within optional inclusive bounds."""
    question = description.strip()
    if not question:
        raise ValueError("description must not be empty")
    if min_value is not None and type(min_value) is not int:
        raise TypeError("min_value must be an integer or None")
    if max_value is not None and type(max_value) is not int:
        raise TypeError("max_value must be an integer or None")
    if min_value is not None and max_value is not None and min_value > max_value:
        raise ValueError("min_value cannot be greater than max_value")

    if min_value is not None and max_value is not None:
        constraint = f"{min_value} to {max_value}"
    elif min_value is not None:
        constraint = f"at least {min_value}"
    elif max_value is not None:
        constraint = f"at most {max_value}"
    else:
        constraint = "any whole number"

    print(f"\n{question}")
    while True:
        answer = input(f"Enter a whole number ({constraint}): ").strip()
        try:
            value = int(answer)
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if min_value is not None and value < min_value:
            print(f"The number must be at least {min_value}.")
            continue
        if max_value is not None and value > max_value:
            print(f"The number must be at most {max_value}.")
            continue
        return value
