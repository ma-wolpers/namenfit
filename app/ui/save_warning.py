"""Visible warnings when Namenfit cannot save (rule 45; user decision 2026-12-14).

The stores never swallow a failed save any more: they hand the ``FileServiceError``
to a callback. :class:`SaveFailureWarning` is that callback in the GUI. It shows a
warning dialog once per distinct problem (progress is saved after every answer, so
the same error would otherwise come back with each click), and practising goes on.
"""

from __future__ import annotations

from collections.abc import Callable

PROGRESS_NOT_SAVED_TITLE = "Lernstand nicht gespeichert"
PROGRESS_NOT_SAVED_CONSEQUENCE = (
    "Weiterüben ist möglich: Der Lernstand bleibt erhalten und wird beim nächsten "
    "erfolgreichen Speichern mitgeschrieben, solange Namenfit geöffnet ist."
)
APP_STATE_NOT_SAVED_TITLE = "Einstellungen nicht gespeichert"
APP_STATE_NOT_SAVED_CONSEQUENCE = (
    "Zuletzt verwendete Quellen und Voreinstellungen wurden nicht übernommen; "
    "Namenfit läuft normal weiter."
)


class SaveFailureWarning:
    """Callback for a store's ``on_save_error``: warn once per distinct problem.

    Args:
        title: Dialog title, e.g. :data:`PROGRESS_NOT_SAVED_TITLE`.
        consequence: Second paragraph saying what happens to the data.
        show_warning: ``(title, text)`` -> shows the dialog (``messagebox.showwarning``).
    """

    def __init__(self, title: str, consequence: str, show_warning: Callable[[str, str], object]) -> None:
        self._title = title
        self._consequence = consequence
        self._show_warning = show_warning
        self._shown: set[str] = set()

    def __call__(self, error: Exception) -> None:
        """Show *error* (its German message names the file) unless it was shown already."""
        message = str(error)
        if message in self._shown:
            return
        self._shown.add(message)
        self._show_warning(self._title, f"{message}\n\n{self._consequence}")
