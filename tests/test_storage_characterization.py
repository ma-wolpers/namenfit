"""Characterization of Namenfit's two stores before the move to ``bw_gui.files`` (plan 4.2).

Only synthetic files in ``tmp_path``. Pinned down:

* Golden bytes: ``ProgressStore`` and ``AppStateStore`` write UTF-8 JSON with
  ``indent=2``, ``ensure_ascii=False`` and no final newline (LF only).
* The progress log next to the CSV is hidden after every save (Windows); a
  write-protected log is unprotected by Namenfit itself and saved (user decision
  2026-12-14: kept, as an explicit app decision).
* A broken progress log or app state falls back to the defaults.
"""

from __future__ import annotations

import ctypes
import json
import os
import stat
import sys

import pytest

from app.storage.app_state_store import AppStateStore
from app.core.session import log_path_for_csv
from app.storage.progress import ProgressStore

WINDOWS = sys.platform == "win32"
FILE_ATTRIBUTE_HIDDEN = 0x02


def _is_hidden(path) -> bool:
    return bool(ctypes.windll.kernel32.GetFileAttributesW(str(path)) & FILE_ATTRIBUTE_HIDDEN)


def _fail(error) -> None:
    raise AssertionError(f"unexpected save error: {error}")


def _golden(payload) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _csv(tmp_path, name="Klasse Zoë.csv"):
    path = tmp_path / name
    path.write_text("Tisch 1\nZoë\n", encoding="utf-8")
    return path


def test_progress_log_golden_bytes(tmp_path):
    log_path = log_path_for_csv(str(_csv(tmp_path)))

    store = ProgressStore(log_path, ["Klasse Zoë::Zoë"], on_save_error=_fail)

    data = open(log_path, "rb").read()
    assert data == _golden(store.data)
    assert "Zoë".encode("utf-8") in data
    assert b"\r\n" not in data


def test_progress_log_path_is_a_dot_file_next_to_the_csv(tmp_path):
    csv_path = _csv(tmp_path)

    assert log_path_for_csv(str(csv_path)) == str(tmp_path / ".Klasse Zoë.csv.trainerlog.json")


@pytest.mark.skipif(not WINDOWS, reason="Windows HIDDEN attribute")
def test_progress_log_is_hidden_after_every_save(tmp_path):
    log_path = log_path_for_csv(str(_csv(tmp_path)))
    store = ProgressStore(log_path, ["G::Anna"], on_save_error=_fail)
    assert _is_hidden(log_path)

    store.save()  # replacing makes the new file visible; save hides it again

    assert _is_hidden(log_path)


def test_write_protected_progress_log_is_unprotected_and_saved(tmp_path):
    log_path = log_path_for_csv(str(_csv(tmp_path)))
    store = ProgressStore(log_path, ["G::Anna"], on_save_error=_fail)
    os.chmod(log_path, stat.S_IREAD)
    store.data["prompt_counter"] = 7

    assert store.save() is True

    assert json.loads(open(log_path, encoding="utf-8").read())["prompt_counter"] == 7
    assert os.stat(log_path).st_mode & stat.S_IWRITE


def test_broken_progress_log_starts_empty(tmp_path):
    log_path = tmp_path / ".x.csv.trainerlog.json"
    log_path.write_text("{kaputt", encoding="utf-8")

    store = ProgressStore(str(log_path), ["G::Anna"], on_save_error=_fail)

    assert set(store.data["people"]) == {"G::Anna"}


def test_app_state_golden_bytes(tmp_path):
    csv_path = _csv(tmp_path)
    state_path = tmp_path / "state" / "app_state.json"
    store = AppStateStore(state_path, max_entries=5, on_save_error=_fail)

    store.register_many([str(csv_path)], [])

    data = state_path.read_bytes()
    assert data == _golden(json.loads(data.decode("utf-8")))
    assert "Zoë".encode("utf-8") in data
    assert json.loads(data.decode("utf-8"))["csv"] == [str(csv_path)]


def test_broken_app_state_falls_back_to_defaults(tmp_path):
    state_path = tmp_path / "app_state.json"
    state_path.write_text("[kaputt", encoding="utf-8")

    data = AppStateStore(state_path, on_save_error=_fail).load()

    assert data["csv"] == [] and data["last_level"] == 1


def _blocked_path(tmp_path):
    """A target whose parent is a file: no save can ever succeed (synthetic failure)."""
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    return blocker / ".x.csv.trainerlog.json"


def test_failed_progress_save_is_reported_and_kept_in_memory(tmp_path):
    from bw_gui.files import FileServiceError

    errors = []
    store = ProgressStore(str(_blocked_path(tmp_path)), ["G::Anna"], on_save_error=errors.append)
    store.data["prompt_counter"] = 3

    assert store.save() is False

    assert len(errors) == 2 and all(isinstance(error, FileServiceError) for error in errors)
    assert store.last_save_error == str(errors[-1])
    assert store.data["prompt_counter"] == 3


def test_failed_app_state_save_is_reported(tmp_path):
    errors = []
    store = AppStateStore(_blocked_path(tmp_path), on_save_error=errors.append)

    store.set_last_level(2)

    assert errors, "a failed save must reach on_save_error"


def test_progress_store_does_not_swallow_programming_errors(tmp_path, monkeypatch):
    import app.storage.progress as progress

    store = ProgressStore(log_path_for_csv(str(_csv(tmp_path))), ["G::Anna"], on_save_error=_fail)
    monkeypatch.setattr(progress, "atomic_write_text", lambda *_a, **_k: 1 / 0)

    with pytest.raises(ZeroDivisionError):
        store.save()
