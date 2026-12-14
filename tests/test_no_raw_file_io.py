"""Prinzip F, stage A: app code reaches the file system only through ``bw_gui.files``.

Bound since the bw-gui plan step 4.2 (Namenfit block). ``app/core`` never imports
``bw_gui`` (``core_import``); it reaches files through ``core/ports.py``. The one
opt-out is ``config.py`` (program folder as start of the portable search).
Queries (``isfile``, ``listdir`` ...) follow in stage B (4.3).
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.testing.filesystem_guard import RULE, STAGE_A, find_offenders, opt_outs

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_app_has_no_raw_file_access_stage_a():
    assert find_offenders(REPO_ROOT / "app", STAGE_A, core_dirs=("core",)) == {}, RULE


def test_opt_outs_stay_the_documented_one():
    assert {Path(key).name: len(lines) for key, lines in opt_outs(REPO_ROOT / "app").items()} == {"config.py": 1}


def test_window_icon_is_found_through_asset_root():
    from app.ui.window_identity import _ASSETS

    assert _ASSETS.path_for_library("app.ico") == REPO_ROOT / "assets" / "app.ico"
