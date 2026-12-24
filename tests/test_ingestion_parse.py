import pytest

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.parse import parse_html
from university_intelligence.ingestion.registry import load_registry


def test_cleaned_content_keeps_table_headers_links_and_year() -> None:
    source = load_registry()["B01"]
    body = b"""
    <title>Example programme</title><h1>Example AI MSc</h1>
    <nav>Header menu</nav><div id="main">
      <h2>Fees for 2027/28</h2><script>someNoise()</script>
      <table><tr><th scope="col">Fee type</th><th>Value</th></tr>
      <tr><td>International</td><td>Example amount</td></tr></table>
      <p><a href="/evidence">More details</a></p>
    </div>"""
    first = parse_html(source, body)
    cosmetic = parse_html(source, body.replace(b"Header menu", b"New menu"))
    changed = parse_html(source, body.replace(b"2027/28", b"2028/29"))

    assert first.title == "Example AI MSc"
    assert "Fees for 2027/28" in first.text
    assert "someNoise" not in first.text
    assert first.blocks[1].rows[0].cells[0].header
    assert first.blocks[1].rows[1].cells[0].text == "International"
    assert first.links[0].url == "https://www.birmingham.ac.uk/evidence"
    assert first.raw_sha256 != cosmetic.raw_sha256
    assert first.content_sha256 == cosmetic.content_sha256
    assert first.content_sha256 != changed.content_sha256


@pytest.mark.parametrize(
    "body", [b"<title>Missing</title>", b"<title>Empty</title><main id='main'/>"]
)
def test_missing_or_empty_content_is_a_parse_failure(body: bytes) -> None:
    with pytest.raises(IngestionError):
        parse_html(load_registry()["Y01"], body)
