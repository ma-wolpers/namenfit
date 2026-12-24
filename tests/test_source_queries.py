"""Folder and file questions about data sources go through ``storage/source_queries`` (stage B)."""

from __future__ import annotations

import os

import pytest
from bw_gui.files import FileAccessError

from app.storage import source_queries
from app.storage.source_queries import is_source_file, is_source_folder, list_folder_names


def test_empty_path_is_neither_file_nor_folder(tmp_path, monkeypatch):
    """``Path("")`` is the current folder; the old ``os.path`` meaning stays: no source."""
    monkeypatch.chdir(tmp_path)

    assert not is_source_folder("")
    assert not is_source_file("")
    assert list_folder_names("") is None


def test_file_and_folder_are_told_apart(tmp_path):
    csv_path = tmp_path / "Klasse.csv"
    csv_path.write_text("Tisch 1\n", encoding="utf-8")

    assert is_source_file(str(csv_path)) and not is_source_folder(str(csv_path))
    assert is_source_folder(str(tmp_path)) and not is_source_file(str(tmp_path))
    assert not is_source_file(str(tmp_path / "fehlt.csv"))


def test_folder_listing_names_every_entry_like_listdir(tmp_path):
    for name in ("Ben.png", ".versteckt.png", "notiz.txt"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "Unterordner").mkdir()

    assert sorted(list_folder_names(str(tmp_path))) == sorted(os.listdir(tmp_path))


def test_missing_or_non_folder_lists_nothing(tmp_path):
    a_file = tmp_path / "Ben.png"
    a_file.write_bytes(b"")

    assert list_folder_names(str(tmp_path / "fehlt")) is None
    assert list_folder_names(str(a_file)) is None


def test_unreadable_folder_raises_instead_of_vanishing(tmp_path, monkeypatch):
    """``None`` would read as "nicht gefunden" and drop the source from the recent list."""

    def refuse(folder):
        raise FileAccessError(f"Kein Zugriff: {folder}")

    monkeypatch.setattr(source_queries, "list_entries", refuse)

    with pytest.raises(FileAccessError):
        list_folder_names(str(tmp_path))
