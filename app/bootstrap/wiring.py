"""Composition root of Namenfit: data folder, stores, file ports and their warnings."""

from __future__ import annotations

from dataclasses import dataclass

from app.app_info import APP_INFO, AppInfo
from app.config import app_state_file, discover_app_paths
from app.core.ports import SessionPorts
from app.storage.app_state_store import AppStateStore
from app.storage.progress import ProgressStore
from app.storage.source_queries import is_source_file, list_folder_names
from app.ui.dialog_services import messagebox
from app.ui.save_warning import (
    APP_STATE_NOT_SAVED_CONSEQUENCE,
    APP_STATE_NOT_SAVED_TITLE,
    PROGRESS_NOT_SAVED_CONSEQUENCE,
    PROGRESS_NOT_SAVED_TITLE,
    SaveFailureWarning,
)
from bw_gui.files import AppPaths, read_bytes
from bw_gui.runtime import AppShellConfig


@dataclass(frozen=True)
class AppDependencies:
    """Composition-root payload for Namenfit GUI startup."""

    app_info: AppInfo
    shell_config: AppShellConfig
    paths: AppPaths
    recent_store: AppStateStore
    session_ports: SessionPorts


def build_gui_dependencies() -> AppDependencies:
    """Build GUI dependencies: persisted app state, session file ports, save warnings.

    Both stores report failed saves to a :class:`SaveFailureWarning` (one dialog per
    distinct problem); ``bw_gui.files.read_bytes`` reads the seating-plan CSVs.

    Raises:
        FileServiceError: The data folder could not be created.
    """
    paths = discover_app_paths()
    recent_store = AppStateStore(
        app_state_file(paths),
        max_entries=5,
        on_save_error=SaveFailureWarning(
            APP_STATE_NOT_SAVED_TITLE, APP_STATE_NOT_SAVED_CONSEQUENCE, messagebox.showwarning
        ),
    )
    progress_warning = SaveFailureWarning(
        PROGRESS_NOT_SAVED_TITLE, PROGRESS_NOT_SAVED_CONSEQUENCE, messagebox.showwarning
    )

    def open_progress_store(log_path, names):
        return ProgressStore(log_path, names, on_save_error=progress_warning)

    return AppDependencies(
        app_info=APP_INFO,
        shell_config=AppShellConfig(
            title=APP_INFO.window_title,
            geometry="980x860",
            min_width=760,
            min_height=620,
        ),
        paths=paths,
        recent_store=recent_store,
        session_ports=SessionPorts(
            read_bytes=read_bytes,
            is_file=is_source_file,
            list_folder=list_folder_names,
            open_progress_store=open_progress_store,
            data_dir=paths.data_dir,
        ),
    )
