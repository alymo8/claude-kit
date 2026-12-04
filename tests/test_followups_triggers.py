"""Trigger grammar: a qualifier may follow only `after <N> /ship runs`."""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugin" / "scripts"))
import followups  # noqa: E402


def test_on_trigger_takes_no_qualifier():
    assert followups.parse_trigger("on 2026-12-05") == ("on", date(2026, 12, 5))
    assert followups.parse_trigger("on 2026-12-05 if X") is None


def test_after_trigger_keeps_its_qualifier():
    text = "after 3 /ship runs of specs with a before merge eval row"
    assert followups.parse_trigger(text) == ("after", 3)
