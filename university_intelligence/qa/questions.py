"""Conservative single-fact natural-language scope resolution."""

import re
from typing import Literal

from university_intelligence.ingestion.registry import University
from university_intelligence.persistence.facts import Audience
from university_intelligence.qa.grounded import AnswerRequest, FactKind, FactSlot
from university_intelligence.retrieval.corpus import TITLES, Model

MAX_QUESTION_LENGTH = 500

UNIVERSITY_ALIASES: dict[str, University] = {
    "leeds": "leeds",
    "university of leeds": "leeds",
    "birmingham": "birmingham",
    "university of birmingham": "birmingham",
    "york": "york",
    "university of york": "york",
}
FACT_ALIASES: dict[str, FactKind] = {
    "tuition": "tuition_fee",
    "tuition fee": "tuition_fee",
    "tuition fees": "tuition_fee",
    "application fee": "application_fee",
    "application fees": "application_fee",
    "ielts requirement": "english_requirement",
    "ielts requirements": "english_requirement",
    "english language requirement": "english_requirement",
    "english language requirements": "english_requirement",
    "application deadline": "application_deadline",
    "closing date": "application_deadline",
}
PROGRAMME_ALIASES: dict[str, tuple[str, ...]] = {
    "leeds-advanced-computer-science-ai": (
        "advanced computer science artificial intelligence",
        "advanced computer science ai",
    ),
    "leeds-computer-science-with-ai": (
        "computer science with artificial intelligence",
        "computer science with ai",
    ),
    "birmingham-ai-machine-learning": (
        "artificial intelligence ai and machine learning",
        "ai and machine learning",
        "artificial intelligence and machine learning",
        "ai and ml",
    ),
    "birmingham-ai": ("artificial intelligence ai", "artificial intelligence", "ai"),
    "york-ai": ("artificial intelligence", "ai"),
    "york-ai-llm": (
        "artificial intelligence with large language models",
        "ai with llm",
        "ai with large language models",
        "ai with llms",
    ),
}
AUDIENCE_ALIASES: dict[str, Audience | None] = {
    "international": "international",
    "international including eu": "international_incl_eu",
    "home": "home",
    "uk home": "home",
    "home or online": "home_or_online",
    "unspecified": None,
    "unspecified applicant group": None,
}
AUDIENCE_CHOICES = tuple(AUDIENCE_ALIASES)


def _alts(values: dict[str, object]) -> str:
    return "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True))


# Parse the entire request. Unrecognized trailing constraints never get ignored.
QUESTION = re.compile(
    r"(?:(?:what (?:is|are)|how much (?:is|are)|when is|show me|tell me) )?"
    r"(?:the )?"
    r"(?P<fact>" + _alts(dict(FACT_ALIASES)) + r")"
    r"(?: for (?P<programme>.+?))? at "
    r"(?P<university>" + _alts(dict(UNIVERSITY_ALIASES)) + r")"
    r"(?P<tail>(?: .*)?)"
)
YEAR = re.compile(
    r" (?:entering(?: in)?|in|for|entry year) "
    r"(?P<year>20[0-9]{2}|2100|undated|an undated policy)$"
)
MONTH = re.compile(
    r"\b(?:january|february|march|april|may|june|july|august|september|"
    r"october|november|december) (?:20[0-9]{2}|2100)\b"
)


class Clarification(Model):
    field: Literal["question", "programme", "entry_year", "audience"]
    message: str
    options: tuple[str, ...] = ()


class Resolution(Model):
    status: Literal["resolved", "clarification", "unsupported"]
    request: AnswerRequest | None = None
    issues: tuple[Clarification, ...] = ()


def _normalise_programme(value: str) -> str:
    value = re.sub(r"[()]", " ", value)
    value = re.sub(r"\bmsc\b", " ", value)
    return " ".join(value.split())


def _unsupported(message: str) -> Resolution:
    return Resolution(
        status="unsupported", issues=(Clarification(field="question", message=message),)
    )


def resolve(question: str) -> Resolution:
    """Resolve only recognized, fully scoped questions; never infer from evidence."""
    if not 1 <= len(question) <= MAX_QUESTION_LENGTH:
        return _unsupported("Question must contain 1-500 characters.")
    if any(ord(c) < 32 for c in question):
        return _unsupported("Use a single-line question.")
    normalized = " ".join(question.casefold().strip().removesuffix("?").split())
    match = QUESTION.fullmatch(normalized)
    if match is None:
        return _unsupported(
            "Use one supported fact, programme and university per question."
        )
    university = UNIVERSITY_ALIASES[match["university"]]
    kind = FACT_ALIASES[match["fact"]]
    choices = tuple(
        key for key in PROGRAMME_ALIASES if key.startswith(university + "-")
    )
    programme = None
    issues: list[Clarification] = []
    if match["programme"] is None:
        if kind in ("application_fee", "application_deadline"):
            programme = "policy"
    else:
        phrase = _normalise_programme(match["programme"])
        matches = [
            key
            for key in choices
            if phrase in PROGRAMME_ALIASES[key]
            or phrase == _normalise_programme(TITLES[key].casefold())
        ]
        if len(matches) == 1:
            programme = matches[0]
    if programme is None:
        issues.append(
            Clarification(
                field="programme",
                message="Specify the exact programme.",
                options=tuple(TITLES[key] for key in choices),
            )
        )

    tail = match["tail"]
    entry_year: int | None = None
    year_match = YEAR.search(tail)
    if MONTH.search(tail):
        return Resolution(
            status="clarification",
            issues=(
                Clarification(
                    field="entry_year",
                    message="Only entry year is verified, not a specific intake month.",
                    options=("Specify a year without a month.",),
                ),
            ),
        )
    if year_match is None:
        issues.append(
            Clarification(
                field="entry_year",
                message="Specify the entry year, or request undated evidence.",
            )
        )
    else:
        year = year_match["year"]
        entry_year = int(year) if year.isdecimal() else None
        tail = tail[: year_match.start()]
    audience: Audience | None = None
    if tail.startswith(" for "):
        phrase = tail[5:]
        phrase = re.sub(r"^(?:a|an) ", "", phrase)
        phrase = re.sub(r" (?:students?|applicants?)$", "", phrase)
        if phrase in AUDIENCE_ALIASES:
            audience = AUDIENCE_ALIASES[phrase]
        else:
            issues.append(
                Clarification(
                    field="audience",
                    message="Specify the applicant category explicitly; "
                    "nationality alone does not establish fee status.",
                    options=AUDIENCE_CHOICES,
                )
            )
    elif not tail:
        issues.append(
            Clarification(
                field="audience",
                message="Specify the applicant category or unspecified.",
                options=AUDIENCE_CHOICES,
            )
        )
    else:
        return _unsupported("Unrecognized scope or additional constraints.")
    if issues:
        return Resolution(status="clarification", issues=tuple(issues))
    assert programme is not None
    return Resolution(
        status="resolved",
        request=AnswerRequest(
            slots=(
                FactSlot(
                    university=university,
                    programme=programme,
                    entry_year=entry_year,
                    audience=audience,
                    kind=kind,
                ),
            )
        ),
    )
