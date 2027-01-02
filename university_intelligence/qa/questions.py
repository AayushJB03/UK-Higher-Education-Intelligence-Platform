"""Conservative natural-language resolution to explicitly scoped fact requests."""

import re
from typing import Literal

from university_intelligence.ingestion.registry import University
from university_intelligence.persistence.facts import Audience
from university_intelligence.qa.grounded import AnswerRequest, FactKind, FactSlot
from university_intelligence.retrieval.corpus import TITLES, Corpus, Model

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


UNIVERSITY = _alts(dict(UNIVERSITY_ALIASES))
ENTRY_YEAR = r"20[0-9]{2}|2100"

# Parse the entire request. Unrecognized trailing constraints never get ignored.
QUESTION = re.compile(
    r"(?:(?:what (?:is|are)|how much (?:is|are)|when is|show me|tell me) )?"
    r"(?:the )?"
    r"(?P<fact>" + _alts(dict(FACT_ALIASES)) + r")"
    r"(?: for (?P<programme>.+?))? at "
    rf"(?P<university>{UNIVERSITY})"
    r"(?P<tail>(?: .*)?)"
)
YEAR = re.compile(
    r" (?:entering(?: in)?|in|for|entry year) "
    rf"(?P<year>{ENTRY_YEAR}|undated|an undated policy)$"
)
MONTH = re.compile(
    r"\b(?:january|february|march|april|may|june|july|august|september|"
    r"october|november|december) (?:20[0-9]{2}|2100)\b"
)
YEAR_GROUP = rf"(?P<year>{ENTRY_YEAR})"
UNIVERSITY_GROUP = rf"(?P<university>{UNIVERSITY})"
APPLICANT = r"(?P<audience>international including eu|international|uk home|home)"
TARGET = re.compile(rf"{UNIVERSITY_GROUP}(?:['’]s)? (?P<programme>.+)")
TUITION_BEFORE_TARGET = re.compile(
    rf"(?:how much is|what is) (?:the )?{YEAR_GROUP} {APPLICANT} "
    r"(?:total )?tuition(?: fee)? for (?P<target>.+)"
)
TUITION_RATE = re.compile(
    rf"what is the {UNIVERSITY_GROUP} {YEAR_GROUP} (?P<programme>.+?) "
    rf"(?:tuition )?fee at the {APPLICANT} rate"
)
TUITION_BILLING = re.compile(
    rf"is the published {YEAR_GROUP} {APPLICANT} tuition figure for "
    r"(?P<target>.+?) billed annually"
)
DEADLINE_BEFORE_TARGET = re.compile(
    rf"when is the {APPLICANT} application deadline for (?P<target>.+?) in {YEAR_GROUP}"
)
DEADLINE_AFTER_TARGET = re.compile(
    rf"(?:give|show me) the {YEAR_GROUP} (?P<target>.+?) application deadline "
    rf"for {APPLICANT} applicants"
)
TAUGHT_POLICY_FEE = re.compile(
    rf"(?:(?:how much is|what is) the {UNIVERSITY_GROUP} "
    r"postgraduate taught application fee"
    rf"|does (?:the )?(?P<institution>{UNIVERSITY}) take a payment just to submit a "
    r"taught master['’]s application)"
)
TAUGHT_POLICY_DEADLINE = re.compile(
    rf"what general {UNIVERSITY_GROUP} closing date covers home applicants "
    rf"and online postgraduate taught courses in {YEAR_GROUP}"
)
TUITION_COMPARISON = re.compile(
    rf"compare (?:the stated )?{YEAR_GROUP} {APPLICANT} tuition"
    r"(?: and billing basis)? for (?P<targets>.+)"
)
TUITION_RATE_COMPARISON = re.compile(
    rf"for (?P<target>.+?), compare {YEAR_GROUP} "
    r"(?P<rates>(?:uk home|home) and international|international and (?:uk home|home))"
    r" (?:total )?tuition(?: fees?)?"
)
TARGET_SEPARATOR = re.compile(rf"(?:, and |, | and )(?=(?:{UNIVERSITY})(?:['’]s)? )")
IELTS_FOR_PROGRAMME = re.compile(
    r"what (?:(?:are the )?(?:published )?ielts (?:scores|requirements)"
    r"|ielts (?:scores|requirements) are published) "
    r"for (?P<target>.+)"
)
IELTS_LISTED = re.compile(
    r"what (?:overall ielts (?:score|result)|ielts (?:scores|requirements)) "
    rf"does {UNIVERSITY_GROUP} (?:list for|ask for(?: on)?) (?:its )?(?P<programme>.+)"
)
IELTS_BAND = re.compile(
    r"(?:what is the (?:lowest acceptable individual ielts band|minimum ielts band) "
    r"for (?:the )?(?P<target>.+)|for (?:the )?(?P<front_target>.+?), "
    r"what is the (?:floor|minimum) in each ielts (?:skill|band|component))"
)
IELTS_WITH_WAIVER = re.compile(
    r"(?:on|for) (?:the )?(?P<target>.+?), what are the ielts (?:scores|requirements) "
    r"and can a degree taught in english waive them"
)
IELTS_COMPARISON = re.compile(
    r"compare ielts (?:overall and component requirements|scores|requirements) "
    r"for (?P<targets>.+)"
)


class Clarification(Model):
    field: Literal["question", "programme", "entry_year", "audience"]
    message: str
    options: tuple[str, ...] = ()


class Resolution(Model):
    status: Literal["resolved", "partial", "clarification", "unsupported"]
    request: AnswerRequest | None = None
    issues: tuple[Clarification, ...] = ()


def _normalise_programme(value: str) -> str:
    value = re.sub(r" master['’]s$", "", value)
    value = re.sub(r"[()]", " ", value)
    value = re.sub(r"\bmsc\b", " ", value)
    return " ".join(value.split())


def _programme_choices(university: University) -> tuple[str, ...]:
    return tuple(key for key in PROGRAMME_ALIASES if key.startswith(university + "-"))


def _programme(university: University, value: str) -> str | None:
    phrase = _normalise_programme(value)
    matches = [
        key
        for key in _programme_choices(university)
        if phrase in PROGRAMME_ALIASES[key]
        or phrase == _normalise_programme(TITLES[key].casefold())
    ]
    return matches[0] if len(matches) == 1 else None


def _target(value: str) -> tuple[University, str] | None:
    match = TARGET.fullmatch(value)
    if match is None:
        return None
    university = UNIVERSITY_ALIASES[match["university"]]
    programme = _programme(university, match["programme"])
    return (university, programme) if programme is not None else None


def _unsupported(message: str) -> Resolution:
    return Resolution(
        status="unsupported", issues=(Clarification(field="question", message=message),)
    )


def _resolved(slots: tuple[FactSlot, ...]) -> Resolution:
    return Resolution(status="resolved", request=AnswerRequest(slots=slots))


def _programme_slot(
    target: tuple[University, str],
    year: int | None,
    audience: Audience | None,
    kind: FactKind,
) -> FactSlot:
    university, programme = target
    return FactSlot(
        university=university,
        programme=programme,
        entry_year=year,
        audience=audience,
        kind=kind,
    )


def _resolve_alternate(question: str) -> Resolution | None:
    single: tuple[tuple[re.Pattern[str], FactKind], ...] = (
        (TUITION_BEFORE_TARGET, "tuition_fee"),
        (TUITION_RATE, "tuition_fee"),
        (TUITION_BILLING, "tuition_fee"),
        (DEADLINE_BEFORE_TARGET, "application_deadline"),
        (DEADLINE_AFTER_TARGET, "application_deadline"),
    )
    for pattern, kind in single:
        match = pattern.fullmatch(question)
        if match is None:
            continue
        groups = match.groupdict()
        target_text = (
            groups.get("target") or f"{groups['university']} {groups['programme']}"
        )
        target = _target(target_text)
        if target is None:
            return None
        audience = AUDIENCE_ALIASES[match["audience"]]
        return _resolved((_programme_slot(target, int(match["year"]), audience, kind),))

    if match := TAUGHT_POLICY_FEE.fullmatch(question):
        return _resolved(
            (
                FactSlot(
                    university=UNIVERSITY_ALIASES[
                        match["university"] or match["institution"]
                    ],
                    programme="policy",
                    entry_year=None,
                    audience=None,
                    kind="application_fee",
                ),
            )
        )
    if match := TAUGHT_POLICY_DEADLINE.fullmatch(question):
        return _resolved(
            (
                _programme_slot(
                    (UNIVERSITY_ALIASES[match["university"]], "policy"),
                    int(match["year"]),
                    "home_or_online",
                    "application_deadline",
                ),
            )
        )
    if match := TUITION_RATE_COMPARISON.fullmatch(question):
        if (target := _target(match["target"])) is not None:
            return _resolved(
                tuple(
                    _programme_slot(
                        target,
                        int(match["year"]),
                        AUDIENCE_ALIASES[rate],
                        "tuition_fee",
                    )
                    for rate in match["rates"].split(" and ")
                )
            )
    if match := TUITION_COMPARISON.fullmatch(question):
        targets = TARGET_SEPARATOR.split(match["targets"])
        if not 2 <= len(targets) <= 10:
            return None
        slots = []
        for phrase in targets:
            if (target := _target(phrase)) is None:
                return None
            slots.append(
                _programme_slot(
                    target,
                    int(match["year"]),
                    AUDIENCE_ALIASES[match["audience"]],
                    "tuition_fee",
                )
            )
        if len(set(slots)) == len(slots):
            return _resolved(tuple(slots))
    return None


def _resolve_ielts(question: str, corpus: Corpus | None) -> Resolution | None:
    year_match = YEAR.search(question)
    year: int | None = None
    phrasing = question
    if year_match is not None:
        value = year_match["year"]
        year = int(value) if value.isdecimal() else None
        phrasing = question[: year_match.start()]

    waiver = IELTS_WITH_WAIVER.fullmatch(phrasing)
    if comparison := IELTS_COMPARISON.fullmatch(phrasing):
        phrases = TARGET_SEPARATOR.split(comparison["targets"])
        if not 2 <= len(phrases) <= 10:
            return None
    elif listed := IELTS_LISTED.fullmatch(phrasing):
        phrases = [f"{listed['university']} {listed['programme']}"]
    elif single := waiver or IELTS_FOR_PROGRAMME.fullmatch(phrasing):
        phrases = [single["target"]]
    elif band := IELTS_BAND.fullmatch(phrasing):
        phrases = [band["target"] or band["front_target"]]
    else:
        return None

    slots: list[FactSlot] = []
    for phrase in phrases:
        if (target := _target(phrase)) is None:
            return None
        if year_match is None:
            years = _published_ielts_years(corpus, target)
            if len(years) != 1:
                return Resolution(
                    status="clarification",
                    issues=(
                        Clarification(
                            field="entry_year",
                            message=f"Specify the entry year for {TITLES[target[1]]} "
                            "or request undated evidence.",
                            options=tuple(
                                sorted(
                                    str(y) if y is not None else "undated"
                                    for y in years
                                )
                            ),
                        ),
                    ),
                )
            year = years.pop()
        slots.append(_programme_slot(target, year, None, "english_requirement"))

    if len(set(slots)) != len(slots):
        return None
    if waiver is not None:
        return Resolution(
            status="partial",
            request=AnswerRequest(slots=tuple(slots)),
            issues=(
                Clarification(
                    field="question",
                    message="The IELTS scores do not establish a waiver "
                    "for a degree taught in English.",
                ),
            ),
        )
    return _resolved(tuple(slots))


def _published_ielts_years(
    corpus: Corpus | None, target: tuple[University, str]
) -> set[int | None]:
    if corpus is None:
        return set()
    university, programme = target
    slots = (
        FactSlot.from_passage(p) for p in corpus.passages if p.university == university
    )
    return {
        slot.entry_year
        for slot in slots
        if slot.programme == programme
        and slot.kind == "english_requirement"
        and slot.audience is None
    }


def resolve(question: str, *, corpus: Corpus | None = None) -> Resolution:
    """Resolve facts using a unique published scope for yearless IELTS questions."""
    if not 1 <= len(question) <= MAX_QUESTION_LENGTH:
        return _unsupported("Question must contain 1-500 characters.")
    if any(ord(c) < 32 for c in question):
        return _unsupported("Use a single-line question.")
    normalized = " ".join(re.sub(r"[?.]$", "", question.casefold().strip()).split())
    ielts = _resolve_ielts(normalized, corpus)
    if ielts is not None:
        return ielts
    alternate = _resolve_alternate(normalized)
    if alternate is not None:
        return alternate
    match = QUESTION.fullmatch(normalized)
    if match is None:
        return _unsupported(
            "Use a supported fact, tuition comparison or IELTS comparison."
        )
    university = UNIVERSITY_ALIASES[match["university"]]
    kind = FACT_ALIASES[match["fact"]]
    programme = None
    issues: list[Clarification] = []
    if match["programme"] is None:
        if kind in ("application_fee", "application_deadline"):
            programme = "policy"
    else:
        programme = _programme(university, match["programme"])
    if programme is None:
        issues.append(
            Clarification(
                field="programme",
                message="Specify the exact programme.",
                options=tuple(TITLES[key] for key in _programme_choices(university)),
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
