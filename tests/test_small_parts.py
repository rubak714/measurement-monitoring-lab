"""I set the idea and the direction. Claude, an AI assistant, wrote these tests."""

import os
import re
import time
from pathlib import Path

import pytest

from measurelab.config import load_register, read_faults, write_faults
from measurelab.health import alive, is_healthy
from measurelab.uncertainty import uncertainty_budget
from scripts.drill import summary_table


def test_uncertainty_by_hand():
    """Values 9, 10, 11: standard deviation 1, so type A is 1 / sqrt(3). Limit 1 gives the
    same number for type B. Combined sqrt(2/3) = 0.8165, expanded 1.633."""
    budget = uncertainty_budget([9, 10, 11], accuracy_limit=1)
    assert budget["mean"] == 10
    assert budget["type_a"] == pytest.approx(0.57735, abs=1e-5)
    assert budget["type_b"] == pytest.approx(0.57735, abs=1e-5)
    assert budget["expanded"] == pytest.approx(1.63299, abs=1e-5)


def test_uncertainty_needs_two_readings():
    with pytest.raises(ValueError):
        uncertainty_budget([1], 1)


def test_faults_survive_a_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("STATE_DIR", str(tmp_path))
    assert read_faults() == {}
    write_faults({"TEMP-01": "stale"})
    assert read_faults() == {"TEMP-01": "stale"}


@pytest.mark.parametrize("old, new, message", [
    ("id: TEMP-02", "id: TEMP-01", "same id"),
    ("compare_with: TEMP-02", "compare_with: TEMP-99", "unknown instrument"),
    ("min: 300", "min: 3000", "min must be below max"),
])
def test_register_mistakes_are_refused(tmp_path, old, new, message):
    text = Path("config/equipment.yaml").read_text(encoding="utf-8")
    broken = tmp_path / "register.yaml"
    broken.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_register(broken)


def test_service_is_healthy_only_while_it_works(tmp_path):
    sign = tmp_path / "alive"
    assert not is_healthy(sign)
    alive(sign)
    assert is_healthy(sign)
    long_ago = time.time() - 60
    os.utime(sign, (long_ago, long_ago))
    assert not is_healthy(sign)


def test_links_in_the_documents_work():
    for page in [Path("README.md"), *Path("docs").rglob("*.md")]:
        for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).exists(), f"{page}: {link}"


def test_jump_links_in_the_readme_work():
    """GitHub builds the link from the title: small letters, no signs, spaces become dashes."""
    text = Path("README.md").read_text(encoding="utf-8")
    titles = {re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")
              for title in re.findall(r"^#+ (.+)$", text, flags=re.M)}
    for link in re.findall(r"\]\(#([^)]+)\)", text):
        assert link in titles, link


def test_readme_shows_the_measured_results():
    """The numbers in the README must be the numbers from the last drill."""
    readme = Path("README.md").read_text(encoding="utf-8")
    assert summary_table(Path("docs/results.md").read_text(encoding="utf-8")) in readme
