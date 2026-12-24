import pytest

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.parse import parse_html
from university_intelligence.ingestion.registry import load_registry
from university_intelligence.persistence.extract import extract
from university_intelligence.persistence.facts import (
    DeadlineValue,
    EnglishValue,
    Fact,
    MoneyValue,
)

LEEDS = """
<h1>Advanced Computer Science (Artificial Intelligence) MSc</h1>
<dl class="uol-key-facts__list">
<dt>Start date</dt><dd>September 2027</dd>
<dt>Delivery type</dt><dd>On campus</dd>
<dt>UK fees</dt><dd>£10,100 (Total)</dd>
<dt>International fees</dt><dd>£20,750 (Total)</dd>
<dt>English language requirements</dt>
<dd>IELTS 7.0 overall, with no less than 6.5 in any component</dd>
</dl>
<main id="main"><h3>How to apply</h3>
<p>30 July 2027 – International applicants</p><p>10 September 2027 – UK applicants</p>
</main>
"""
BIRMINGHAM = """
<h1>Artificial Intelligence (AI) and Machine Learning MSc</h1>
<section id="main">
<div class="course-tile__top"><div>Fees (international)</div>
<div>£30,200 (full-time)</div></div>
<ul><li>£30,200 (full-time)</li></ul>
<p>We charge an annual tuition fee. Fees for 2027 entry are above.</p>
<p>For this course we require IELTS 6.0 with no less than 5.5 in any band,
which is equivalent to:</p>
<p>Example tuition fee deposit £1,000.</p>
</section>
"""
YORK = """
<main id="main"><h1>International (including EU) tuition fee rates 2027/28 entry</h1>
<p>You'll need to pay an annual tuition fee for your postgraduate taught course.</p>
<p>Artificial Intelligence (MSc)</p><ul><li>Full-time (1 year): £25,100</li></ul>
<p>Artificial Intelligence with Large Language Models (MSc)</p>
<ul><li>Full-time (1 year): £24,400</li></ul>
</main>
"""


def run_extract(identifier: str, html: str) -> tuple[Fact, ...]:
    source = load_registry()[identifier]
    body = html.encode("utf-8")
    return extract(source, parse_html(source, body, encoding="utf-8"), body)


def test_leeds_distinguishes_total_fees_by_audience_and_keeps_deadlines() -> None:
    facts = run_extract("L01", LEEDS)
    assert len(facts) == 5
    fees = [fact for fact in facts if isinstance(fact.value, MoneyValue)]
    assert [
        (fact.audience, fact.value.model_dump()["amount_minor"]) for fact in fees
    ] == [
        ("home", 1_010_000),
        ("international", 2_075_000),
    ]
    assert all(fact.value.model_dump()["basis"] == "total" for fact in fees)
    assert all(fact.entry_year == 2027 and fact.evidence for fact in facts)
    deadlines = [
        fact.value.date.isoformat()
        for fact in facts
        if isinstance(fact.value, DeadlineValue)
    ]
    assert deadlines == ["2027-07-30", "2027-09-10"]


def test_birmingham_fee_scope_does_not_supply_an_ielts_year() -> None:
    fee, language = run_extract("B01", BIRMINGHAM)
    assert isinstance(fee.value, MoneyValue)
    assert (fee.audience, fee.entry_year, fee.value.basis) == (
        "international",
        2027,
        "annual",
    )
    assert fee.value.amount_minor == 3_020_000
    assert len(fee.evidence) == 3
    assert isinstance(language.value, EnglishValue)
    assert language.entry_year is None


def test_york_fee_schedule_keeps_course_rows_separate() -> None:
    first, second = run_extract("Y03", YORK)
    assert first.programme_key == "york-ai"
    assert second.programme_key == "york-ai-llm"
    assert first.audience == second.audience == "international_incl_eu"
    assert first.entry_year == second.entry_year == 2027
    assert isinstance(first.value, MoneyValue) and isinstance(second.value, MoneyValue)
    assert (first.value.amount_minor, second.value.amount_minor) == (
        2_510_000,
        2_440_000,
    )
    assert len(first.evidence) == 4


def test_york_deadlines_keep_exclusions_and_course_exceptions() -> None:
    facts = run_extract(
        "Y04",
        """
    <main id="main"><h1>Example application guide</h1>
    <p>Applications to study a postgraduate taught course at York in
    2027/28 close on:</p>
    <ul>
    <li>25 August 2027 for international applications (excluding online courses)</li>
    <li>3 September 2027 for home applications and all online courses.</li></ul>
    <p>However, some courses may have earlier closing dates.
    Check the course page.</p></main>
    """,
    )
    assert isinstance(facts[0].value, DeadlineValue)
    assert facts[0].value.excludes_online
    assert facts[0].value.earlier_course_deadlines_possible
    assert facts[1].audience == "home_or_online"


def test_birmingham_waiver_requires_explicit_policy() -> None:
    policy = (
        "<h1>Example policy page</h1><main id='main'><p>Example deposit guidance.</p>"
        "<p>No, there are no application fees for postgraduate taught courses at the "
        "University of Birmingham.</p></main>"
    )
    (fact,) = run_extract("B03", policy)
    assert isinstance(fact.value, MoneyValue)
    assert fact.value.kind == "application_fee" and fact.value.explicit_waiver
    assert fact.value.amount_minor == 0
    assert fact.entry_year is None and fact.programme_key is None
    with pytest.raises(IngestionError, match="explicit application fee waiver"):
        run_extract(
            "B03", policy.replace("there are no application fees", "apply here")
        )


@pytest.mark.parametrize(
    ("source", "html", "reason"),
    [
        ("L01", LEEDS.replace("September 2027", "September 2026"), "intake"),
        (
            "B01",
            BIRMINGHAM.replace("Fees (international)", "Fees (home)"),
            "international fee",
        ),
        ("Y03", YORK.replace("2027/28", "2027/29"), "endpoints"),
    ],
)
def test_changed_scope_does_not_produce_a_candidate(
    source: str, html: str, reason: str
) -> None:
    with pytest.raises(IngestionError, match=reason):
        run_extract(source, html)
