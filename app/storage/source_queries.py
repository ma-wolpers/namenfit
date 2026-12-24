"""Questions about the chosen data sources (CSV files, photo folders).

The one place where Namenfit asks the file system whether a source still exists or
what a photo folder contains (Prinzip F, bw-gui plan 4.3, stage B). The core gets
:func:`is_source_file` and :func:`list_folder_names` through ``SessionPorts``; the
recent-sources store uses all three.

An empty path is never a file or folder here. ``os.path.isdir("")`` was ``False``,
whereas ``Path("")`` means the current folder; the explicit check keeps the old
meaning for values from settings or dialogs that may be empty.
"""

from __future__ import annotations

from pathlib import Path

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()

from bw_gui.files import list_entries, query  # noqa: E402


def is_source_file(path: str) -> bool:
    """Whether *path* names an existing file.

    Args:
        path: A CSV path from the start dialog or the recent-sources list.

    Returns:
        ``False`` for an empty path or anything that is not an existing file.
    """
    return bool(path) and query.is_file(Path(path))


def is_source_folder(path: str) -> bool:
    """Whether *path* names an existing folder.

    Args:
        path: A photo folder or a remembered dialog folder.

    Returns:
        ``False`` for an empty path or anything that is not an existing folder.
    """
    return bool(path) and query.is_dir(Path(path))


def list_folder_names(folder: str) -> list[str] | None:
    """The names of all entries in *folder* (files and sub-folders, hidden ones too).

    Like ``os.listdir`` before; the order is not part of the contract (callers that
    need a stable order sort themselves).

    Args:
        folder: The photo folder to list.

    Returns:
        The entry names, or ``None`` if *folder* is empty, missing or not a folder.
        The core turns ``None`` into "nicht gefunden" (and the source leaves the recent
        list).

    Raises:
        FileServiceError: *folder* exists but cannot be read. Deliberately not ``None``:
            a folder that is only unreachable for a moment must not be dropped.
    """
    if not is_source_folder(folder):
        return None
    return [entry.name for entry in list_entries(Path(folder))]
