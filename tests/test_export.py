from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.core.book import Book, BookFormat, BookMetadata
from src.core.bookmark import Annotation, AnnotationStore, Bookmark
from src.core.export import DataExporter, ExportData


@pytest.fixture
def annotation_store(tmp_path) -> AnnotationStore:
    return AnnotationStore(tmp_path / "store.json")


@pytest.fixture
def exporter(annotation_store: AnnotationStore) -> DataExporter:
    return DataExporter(annotation_store)


@pytest.fixture
def sample_book(tmp_path) -> Book:
    book_file = tmp_path / "test.epub"
    book_file.touch()
    book = Book(file_path=book_file)
    book.metadata.title = "Test Book"
    book.metadata.author = "Test Author"
    book.metadata.language = "en"
    return book


@pytest.fixture
def sample_bookmarks(sample_book: Book) -> list[Bookmark]:
    return [
        Bookmark(
            book_hash=sample_book.file_hash,
            page=10,
            position=0.1,
            title="Bookmark 1",
        ),
        Bookmark(
            book_hash=sample_book.file_hash,
            page=50,
            position=0.5,
            title="Bookmark 2",
        ),
    ]


@pytest.fixture
def sample_annotations(sample_book: Book) -> list[Annotation]:
    return [
        Annotation(
            book_hash=sample_book.file_hash,
            page=20,
            start_offset=0,
            end_offset=100,
            selected_text="Test annotation",
            color="yellow",
        ),
    ]


class TestExportData:
    def test_init_defaults(self) -> None:
        export = ExportData()
        assert export.version == "1.0"
        assert export.exported_at != ""
        assert export.books == []
        assert export.bookmarks == []
        assert export.annotations == []

    def test_to_dict(self) -> None:
        export = ExportData(
            books=[{"title": "Book"}],
            bookmarks=[{"page": 1}],
            annotations=[{"text": "Note"}],
        )
        d = export.to_dict()
        assert d["version"] == "1.0"
        assert len(d["books"]) == 1
        assert len(d["bookmarks"]) == 1
        assert len(d["annotations"]) == 1

    def test_from_dict(self) -> None:
        data = {
            "version": "2.0",
            "exported_at": "2025-01-01T00:00:00",
            "books": [{"title": "A"}],
            "bookmarks": [{"page": 5}],
            "annotations": [{"text": "N"}],
        }
        export = ExportData.from_dict(data)
        assert export.version == "2.0"
        assert len(export.books) == 1
        assert len(export.bookmarks) == 1
        assert len(export.annotations) == 1

    def test_from_dict_missing_fields(self) -> None:
        export = ExportData.from_dict({})
        assert export.version == "1.0"
        assert export.books == []


class TestDataExporter:
    def test_export_all(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
        sample_bookmarks: list[Bookmark],
        sample_annotations: list[Annotation],
    ) -> None:
        for bm in sample_bookmarks:
            annotation_store.add_bookmark(bm)
        for ann in sample_annotations:
            annotation_store.add_annotation(ann)

        export = exporter.export_all([sample_book])
        assert len(export.books) == 1
        assert len(export.bookmarks) == 2
        assert len(export.annotations) == 1

    def test_export_book(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
    ) -> None:
        bm = Bookmark(
            book_hash=sample_book.file_hash,
            page=5,
            position=0.05,
            title="Test",
        )
        annotation_store.add_bookmark(bm)

        export = exporter.export_book(sample_book)
        assert len(export.books) == 1
        assert len(export.bookmarks) == 1

    def test_export_bookmarks(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
        sample_bookmarks: list[Bookmark],
    ) -> None:
        for bm in sample_bookmarks:
            annotation_store.add_bookmark(bm)

        export = exporter.export_bookmarks([sample_book])
        assert len(export.bookmarks) == 2
        assert len(export.books) == 0

    def test_export_annotations(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
        sample_annotations: list[Annotation],
    ) -> None:
        for ann in sample_annotations:
            annotation_store.add_annotation(ann)

        export = exporter.export_annotations([sample_book])
        assert len(export.annotations) == 1
        assert len(export.books) == 0

    def test_save_and_load(self, exporter: DataExporter) -> None:
        export = ExportData(
            books=[{"title": "Test"}],
            bookmarks=[{"page": 1}],
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "export.json"
            exporter.save_to_file(export, path)

            loaded = exporter.load_from_file(path)
            assert loaded is not None
            assert loaded.version == "1.0"
            assert len(loaded.books) == 1
            assert len(loaded.bookmarks) == 1

    def test_load_nonexistent(self, exporter: DataExporter) -> None:
        result = exporter.load_from_file(Path("/tmp/nonexistent.json"))
        assert result is None

    def test_import_data(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
    ) -> None:
        bm = Bookmark(
            book_hash=sample_book.file_hash,
            page=10,
            position=0.1,
            title="Imported",
        )
        export = ExportData(
            bookmarks=[bm.to_dict()],
            annotations=[],
        )

        count = exporter.import_data(export)
        assert count == 1
        assert len(annotation_store.get_bookmarks(sample_book.file_hash)) == 1

    def test_import_no_duplicates(
        self,
        exporter: DataExporter,
        annotation_store: AnnotationStore,
        sample_book: Book,
    ) -> None:
        bm = Bookmark(
            book_hash=sample_book.file_hash,
            page=10,
            position=0.1,
            title="Duplicate",
        )
        annotation_store.add_bookmark(bm)

        export = ExportData(bookmarks=[bm.to_dict()])
        count = exporter.import_data(export)
        assert count == 0
        assert len(annotation_store.get_bookmarks(sample_book.file_hash)) == 1
