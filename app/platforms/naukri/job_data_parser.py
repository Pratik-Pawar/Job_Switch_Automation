"""Parse normalized job fields from Naukri's displayed text values."""

import re
from datetime import datetime, timedelta, timezone


_NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"


def parse_experience_range(text: str | None) -> tuple[float | None, float | None]:
    """Return minimum and maximum experience years when the text is parseable."""
    if not text:
        return None, None

    value = text.strip().casefold()
    if "fresher" in value:
        return 0.0, 0.0

    range_match = re.search(
        rf"({_NUMBER})\s*(?:-|–|—|to)\s*({_NUMBER})", value
    )
    if range_match:
        return tuple(float(part.replace(",", "")) for part in range_match.groups())

    minimum_match = re.search(rf"({_NUMBER})\s*\+", value)
    if minimum_match:
        return float(minimum_match.group(1).replace(",", "")), None

    single_match = re.search(_NUMBER, value)
    if single_match:
        years = float(single_match.group().replace(",", ""))
        return years, years

    return None, None


def parse_salary(text: str | None) -> dict[str, float | str | None]:
    """Normalize salary amounts to currency base units and preserve period.

    Lakh/lac and crore amounts are treated as INR. Explicit ``PA``/annual text
    maps to ``year`` and ``PM``/monthly text maps to ``month``. Unrecognized or
    undisclosed salary text leaves normalized fields unset.
    """
    result: dict[str, float | str | None] = {
        "salary_min_amount": None,
        "salary_max_amount": None,
        "salary_currency": None,
        "salary_period": None,
    }
    if not text:
        return result

    value = text.strip().casefold()
    amounts = re.findall(_NUMBER, value)
    if not amounts:
        return result

    numbers = [float(amount.replace(",", "")) for amount in amounts[:2]]
    is_range = bool(
        re.search(rf"{_NUMBER}\s*(?:-|–|—|to)\s*{_NUMBER}", value)
    )
    unit_multiplier = 1.0
    if re.search(r"\b(?:crore|crores|cr)\b", value):
        unit_multiplier = 10_000_000.0
    elif re.search(r"\b(?:lakh|lakhs|lac|lacs|lpa)\b", value):
        unit_multiplier = 100_000.0
    elif re.search(r"\b(?:thousand|thousands|k)\b", value):
        unit_multiplier = 1_000.0

    if "₹" in value or re.search(r"\b(?:inr|rs\.?)\b", value) or unit_multiplier > 1:
        currency = "INR"
    elif "$" in value or re.search(r"\busd\b", value):
        currency = "USD"
    elif "€" in value or re.search(r"\beur\b", value):
        currency = "EUR"
    elif "£" in value or re.search(r"\bgbp\b", value):
        currency = "GBP"
    else:
        currency = None

    if re.search(r"\bpm\b|p\.m\.(?=\W|$)|\bper month\b|\bmonthly\b|/month\b", value):
        period = "month"
    elif re.search(
        r"\bpa\b|p\.a\.(?=\W|$)|\bper annum\b|\bannual(?:ly)?\b|"
        r"\byearly\b|\bper year\b|/year\b",
        value,
    ) or unit_multiplier == 100_000.0 or unit_multiplier == 10_000_000.0:
        period = "year"
    elif re.search(r"\b(?:per hour|hourly|/hour)\b", value):
        period = "hour"
    else:
        period = None

    scaled = [amount * unit_multiplier for amount in numbers]
    if is_range and len(scaled) > 1:
        minimum, maximum = scaled
    elif re.search(r"\b(?:up to|upto|maximum|max)\b", value):
        minimum, maximum = None, scaled[0]
    elif re.search(r"\b(?:onwards|above|minimum|min)\b", value) or re.search(
        rf"{_NUMBER}\s*\+", value
    ):
        minimum, maximum = scaled[0], None
    else:
        minimum = maximum = scaled[0]

    result.update(
        salary_min_amount=minimum,
        salary_max_amount=maximum,
        salary_currency=currency,
        salary_period=period,
    )
    return result


def parse_posted_at(
    text: str | None, *, now: datetime | None = None
) -> datetime | None:
    """Approximate a timestamp from relative posting text such as ``2 days ago``."""
    if not text:
        return None

    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    value = text.strip().casefold()

    if value in {"today", "just now", "just posted", "moments ago"}:
        return reference
    if value == "yesterday":
        return reference - timedelta(days=1)
    if "few hours" in value:
        return reference - timedelta(hours=3)

    match = re.search(r"(\d+)\+?\s*(minutes?|hours?|days?|weeks?|months?|years?)", value)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2).rstrip("s")
    days_per_unit = {"day": 1, "week": 7, "month": 30, "year": 365}
    if unit == "minute":
        return reference - timedelta(minutes=amount)
    if unit == "hour":
        return reference - timedelta(hours=amount)
    return reference - timedelta(days=amount * days_per_unit[unit])


def parse_work_mode(*text_values: str | None) -> str | None:
    """Infer work mode only from explicit wording in structured header text."""
    value = " ".join(text for text in text_values if text).casefold()
    if re.search(r"\bhybrid\b", value):
        return "hybrid"
    if re.search(r"\bremote\b|\bwork from home\b|\bwfh\b", value):
        return "remote"
    if re.search(r"\bwork from office\b|\bon[ -]?site\b|\boffice based\b", value):
        return "office"
    return None


def is_walk_in_drive(*text_values: str | None) -> bool:
    """Identify listings explicitly marked as a walk-in or interview drive."""
    value = " ".join(text for text in text_values if text).casefold()
    return bool(
        re.search(r"\bwalk[ -]?in\b", value)
        or re.search(r"\btime\s+(?:and|&)\s+venue\b", value)
    )
