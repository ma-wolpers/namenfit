"""Prinzip F, stages A and B: app code reaches the file system only through ``bw_gui.files``.

Stage A bound since the bw-gui plan step 4.2 (Namenfit block), stage B (``query``:
``isfile``, ``listdir`` ...) since 4.3. ``app/core`` never imports
``bw_gui`` (``core_import``); it reaches files through ``core/ports.py``. The one
opt-out is ``config.py`` (program folder as start of the portable search). Source
questions live in ``storage/source_queries.py`` and reach the core as ports.
"""

from __future__ import annotations

from pathlib import Path

from bw_gui.testing.filesystem_guard import BINDING, RULE, find_offenders, opt_outs

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_app_has_no_raw_file_access():
    assert find_offenders(REPO_ROOT / "app", BINDING, core_dirs=("core",)) == {}, RULE


def test_opt_outs_stay_the_documented_one():
    assert {Path(key).name: len(lines) for key, lines in opt_outs(REPO_ROOT / "app").items()} == {"config.py": 1}


def test_window_icon_is_found_through_asset_root():
    from app.ui.window_identity import _ASSETS

    assert _ASSETS.path_for_library("app.ico") == REPO_ROOT / "assets" / "app.ico"
