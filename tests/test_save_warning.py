"""``SaveFailureWarning``: one dialog per distinct problem, never per click."""

from __future__ import annotations

from app.ui.save_warning import PROGRESS_NOT_SAVED_CONSEQUENCE, PROGRESS_NOT_SAVED_TITLE, SaveFailureWarning


def test_warns_once_per_distinct_problem():
    shown = []
    warn = SaveFailureWarning(PROGRESS_NOT_SAVED_TITLE, PROGRESS_NOT_SAVED_CONSEQUENCE, lambda *a: shown.append(a))

    warn(OSError("„a.json“ ist gesperrt."))
    warn(OSError("„a.json“ ist gesperrt."))
    warn(OSError("„b.json“ ist schreibgeschützt."))

    assert [title for title, _text in shown] == [PROGRESS_NOT_SAVED_TITLE] * 2
    assert shown[0][1] == f"„a.json“ ist gesperrt.\n\n{PROGRESS_NOT_SAVED_CONSEQUENCE}"
