import pytest

from university_intelligence.ingestion.registry import load_registry, official_host


def test_registry_covers_all_three_universities() -> None:
    registry = load_registry()

    assert len(registry) == 25
    assert {source.university for source in registry.values()} == {
        "leeds",
        "birmingham",
        "york",
    }
    assert registry["B01"].fetch_url.endswith("?location=India")
    assert registry["B01"].citation_url == registry["B08"].fetch_url
    assert registry["L08"].fetch_url != registry["L10"].fetch_url


@pytest.mark.parametrize(
    "url",
    [
        "http://www.york.ac.uk/study/",
        "https://www.york.ac.uk.evil.example/study/",
        "https://example@www.york.ac.uk/study/",
        "https://www.york.ac.uk:443/study/",
        "https://www.york.ac.uk/study/#fragment",
    ],
)
def test_reject_url_outside_the_fetch_contract(url: str) -> None:
    with pytest.raises(ValueError):
        official_host(url)
