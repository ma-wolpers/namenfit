"""The core builds a session only through ``SessionPorts`` (no storage, no bw_gui)."""

from __future__ import annotations

from app.config import DataSourceSelection
from app.core.layout import load_csv_layout
from app.core.ports import SessionPorts
from app.core.session import build_runtime_session, log_path_for_csv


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
    csv_path.write_text("Tisch 1\nAnna\n", encoding="utf-8")  # isfile check stays until stage B
    reads = []

    def read_bytes(path):
        reads.append(path)
        return b"Tisch 1\nAnna\n"

    ports = SessionPorts(read_bytes=read_bytes, open_progress_store=_FakeStore, data_dir=tmp_path)
    selection = DataSourceSelection(csv_paths=(str(csv_path),), photo_folders=())

    runtime = build_runtime_session(selection, 1, ports=ports)

    assert reads == [str(csv_path)]
    assert runtime.progress_store.path == log_path_for_csv(str(csv_path))
    assert runtime.progress_store.names == ["Klasse::Anna"]
    assert runtime.progress_store.timeline_reset
