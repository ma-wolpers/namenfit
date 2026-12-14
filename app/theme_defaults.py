"""Namenfit's theme default and key check -- without any UI import.

The stores (``storage/progress.py``, ``storage/app_state_store.py``) persist a theme
key and must not import the UI layer for it (bw-gui plan 4.2: the old import of
``ui.ui_theme`` from ``storage`` inverted the layers). ``ui.ui_theme`` re-exports
both names, so UI code keeps its imports.
"""

from __future__ import annotations

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()

from bw_gui.theming import normalize_theme_key as _normalize  # noqa: E402

DEFAULT_THEME = "sand_terracotta"


def normalize_theme_key(theme_key=None) -> str:
    """Return *theme_key* if bw_gui knows it, otherwise bw_gui's fallback theme.

    Delegates to ``bw_gui.theming.normalize_theme_key``, so the full theme registry
    is used for validation.
    """
    return _normalize(theme_key)
