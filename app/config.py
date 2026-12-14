"""Zentrale Konfiguration und Datenquellenmodelle fuer den Namens-Trainer."""

from dataclasses import dataclass
from pathlib import Path

from bw_libs.shared_gui_core import ensure_bw_gui_on_path

ensure_bw_gui_on_path()

from bw_gui.files import AppPaths  # noqa: E402

from .app_info import APP_INFO  # noqa: E402
from .core.models import MODE_COMBINED, MODE_CSV, MODE_PHOTO  # noqa: E402

# The portable marker search starts at the program folder, not at the working
# directory (a double-click may start Namenfit from anywhere).
_PROGRAM_DIR = Path(__file__).resolve().parent  # bw-files: module_file portable search anchor


def discover_app_paths(start_dir: Path | None = None) -> AppPaths:
    """Return Namenfit's data folder (``bw_gui.files.AppPaths``, created if missing).

    Args:
        start_dir: Where the portable marker search starts; defaults to the
            program folder.

    Raises:
        FileServiceError: The data folder could not be created.
    """
    return AppPaths.discover(APP_INFO.appdata_folder, start_dir=start_dir or _PROGRAM_DIR)


def app_state_file(paths: AppPaths) -> Path:
    """Primary app-state store location."""

    return paths.data_dir / "app_state.json"


@dataclass(frozen=True)
class DataSourceSelection:
    """Auswahl aus dem Startdialog."""

    csv_paths: tuple[str, ...]
    photo_folders: tuple[str, ...]
    prompt_limit: int | None = None
    learning_settings: dict | None = None

    @property
    def csv_path(self):
        return self.csv_paths[0] if self.csv_paths else None

    @property
    def photo_folder(self):
        return self.photo_folders[0] if self.photo_folders else None

    @property
    def mode(self):
        if self.csv_paths and self.photo_folders:
            return MODE_COMBINED
        if self.csv_paths:
            return MODE_CSV
        return MODE_PHOTO
