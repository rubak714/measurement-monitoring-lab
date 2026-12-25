"""I set the idea and the direction. Claude, an AI assistant, wrote these tests."""

from pathlib import Path

from experiments import simple_checks


def test_the_page_about_simple_checks_matches_the_code():
    page = Path("docs/simple-checks.md").read_text(encoding="utf-8")
    assert page == simple_checks.results(), "run python experiments/simple_checks.py again"
