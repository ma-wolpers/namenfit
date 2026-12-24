"""The core builds a session only through ``SessionPorts`` (no storage, no bw_gui)."""

from __future__ import annotations

import pytest

from app.config import DataSourceSelection
from app.core.layout import load_csv_layout
from app.core.ports import SessionPorts
from app.core.session import _photo_session_id, build_runtime_session, log_path_for_csv


class _FakeStore:
    def __init__(self, path, names):
        self.path, self.names, self.timeline_reset = path, list(names), False

    def reset_session_timeline(self):
        self.timeline_reset = True


def test_csv_is_read_through_the_port_with_line_breaks_kept():
    content = 'Tisch 1,Tisch 2\r\n"Anna\r\nB",Zoë\r\n'.encode("utf-8")

    people, grid, header = load_csv_layout("K.csv", read_bytes=lambda _path: content)

    assert header == ["Tisch 1", "Tisch 2"]
    assert grid == [["K::Anna\r\nB", "K::Zoë"]]  # the grid holds person keys
    assert set(people) == {"K::Anna\r\nB", "K::Zoë"}


def test_session_uses_the_ports_for_reading_and_the_progress_store(tmp_path):
    csv_path = tmp_path / "Klasse.csv"
    csv_path = str(csv_path)
    reads = []

    def read_bytes(path):
        reads.append(path)
        return b"Tisch 1\nAnna\n"

    ports = _ports(tmp_path, read_bytes=read_bytes, files={csv_path})
    selection = DataSourceSelection(csv_paths=(csv_path,), photo_folders=())

    runtime = build_runtime_session(selection, 1, ports=ports)

    assert reads == [csv_path]
    assert runtime.progress_store.path == log_path_for_csv(csv_path)
    assert runtime.progress_store.names == ["Klasse::Anna"]
    assert runtime.progress_store.timeline_reset


def _ports(tmp_path, *, read_bytes=None, files=(), folders=None):
    """Ports without any disk access: *files* exist, *folders* maps a folder to its names."""
    folders = folders or {}
    return SessionPorts(
        read_bytes=read_bytes or (lambda _path: b""),
        is_file=lambda path: path in files,
        list_folder=lambda folder: list(folders[folder]) if folder in folders else None,
        open_progress_store=_FakeStore,
        data_dir=tmp_path,
    )


def test_photo_session_key_is_unchanged_by_the_folder_port(tmp_path):
    """The key names the progress file; it was computed from ``sorted(os.listdir(...))``.

    The expected value was computed with the previous implementation on a real folder
    with the same names; the port's order must not matter.
    """
    names = ["notiz.txt", "Zoë.jpeg", "anna.JPG", "Ben.png"]

    key = _photo_session_id(["Ablage/Klasse 7b"], lambda _folder: list(names))

    assert key == "dae7feaf53b32499"
    assert _photo_session_id(["Ablage/Klasse 7b"], lambda _folder: list(reversed(names))) == key


def test_photo_session_lists_the_folder_through_the_port(tmp_path):
    folder = "Ablage/Klasse 7b"
    ports = _ports(tmp_path, folders={folder: ["Ben.png", "notiz.txt"]})
    selection = DataSourceSelection(csv_paths=(), photo_folders=(folder,))

    runtime = build_runtime_session(selection, 1, ports=ports)

    assert runtime.progress_store.names == ["Klasse 7b::Ben"]
    assert runtime.progress_store.path.startswith(str(tmp_path))


def test_missing_sources_are_reported_by_the_core(tmp_path):
    ports = _ports(tmp_path)

    with pytest.raises(ValueError, match="CSV-Datei nicht gefunden"):
        build_runtime_session(DataSourceSelection(csv_paths=("weg.csv",), photo_folders=()), 1, ports=ports)
    with pytest.raises(ValueError, match="Foto-Ordner nicht gefunden"):
        build_runtime_session(
            DataSourceSelection(csv_paths=(), photo_folders=("weg",)), 1, ports=ports
        )
