"""Ports of the Namenfit core: what ``core`` needs from the outside world.

The core never imports ``bw_gui`` or ``storage`` (Prinzip F, bw-gui plan 4.2). The
composition root (``bootstrap/wiring.py``) fills :class:`SessionPorts` with
``bw_gui.files.read_bytes``, the folder questions of ``storage/source_queries.py``,
a ``ProgressStore`` factory and the data folder. Since stage B (plan 4.3) the core
asks no file-system question of its own either.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ReadBytes = Callable[[str], bytes]
"""Return the whole content of a file; raises the file layer's error if it cannot."""

OpenProgressStore = Callable[[str, Iterable[str]], Any]
"""Open (or start) the progress log at a path for the given person keys."""

IsFile = Callable[[str], bool]
"""Whether a path is an existing file; an empty path is no file."""

ListFolder = Callable[[str], list[str] | None]
"""The entry names of a folder (order is not part of the contract), ``None`` if there is none.

``None`` means missing, empty path or not a folder; the core turns it into its own
message ("Foto-Ordner nicht gefunden"), and the start loop then drops the source from
the recent list. A folder that exists but cannot be read raises the file layer's error
(like :data:`ReadBytes`), so a temporarily unreadable folder is reported, never dropped.
"""


@dataclass(frozen=True)
class SessionPorts:
    """Everything :func:`app.core.session.build_runtime_session` reaches outside the core.

    Attributes:
        read_bytes: Reads a seating-plan CSV.
        is_file: Checks that a chosen CSV still exists.
        list_folder: Lists a photo folder.
        open_progress_store: Creates the progress store of the session.
        data_dir: Namenfit's data folder (exists); photo sessions keep their log there.
    """

    read_bytes: ReadBytes
    is_file: IsFile
    list_folder: ListFolder
    open_progress_store: OpenProgressStore
    data_dir: Path
