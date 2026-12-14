"""Ports of the Namenfit core: what ``core`` needs from the outside world.

The core never imports ``bw_gui`` or ``storage`` (Prinzip F, bw-gui plan 4.2). The
composition root (``bootstrap/wiring.py``) fills :class:`SessionPorts` with
``bw_gui.files.read_bytes``, a ``ProgressStore`` factory and the data folder.
Folder queries (``isfile``, ``listdir`` ...) follow in stage B (plan 4.3).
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


@dataclass(frozen=True)
class SessionPorts:
    """Everything :func:`app.core.session.build_runtime_session` reaches outside the core.

    Attributes:
        read_bytes: Reads a seating-plan CSV.
        open_progress_store: Creates the progress store of the session.
        data_dir: Namenfit's data folder (exists); photo sessions keep their log there.
    """

    read_bytes: ReadBytes
    open_progress_store: OpenProgressStore
    data_dir: Path
