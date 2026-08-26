from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .bookmark import Annotation, AnnotationStore, Bookmark
from .book import Book


@dataclass
class ExportData:
    version: str = "1.0"
    exported_at: str = ""
    books: list[dict[str, Any]] = None
    bookmarks: list[dict[str, Any]] = None
    annotations: list[dict[str, Any]] = None

    def __post_init__(self) -> None:
        if self.exported_at == "":
            self.exported_at = datetime.now().isoformat()
        if self.books is None:
            self.books = []
        if self.bookmarks is None:
            self.bookmarks = []
        if self.annotations is None:
            self.annotations = []

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "exported_at": self.exported_at,
            "books": self.books or [],
            "bookmarks": self.bookmarks or [],
            "annotations": self.annotations or [],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExportData:
        return cls(
            version=data.get("version", "1.0"),
            exported_at=data.get("exported_at", ""),
            books=data.get("books", []),
            bookmarks=data.get("bookmarks", []),
            annotations=data.get("annotations", []),
        )


class DataExporter:
    def __init__(self, annotation_store: AnnotationStore) -> None:
        self._store = annotation_store

    def export_all(self, books: list[Book]) -> ExportData:
        export = ExportData()
        for book in books:
            export.books.append(book.to_dict())
        for book in books:
            bookmarks = self._store.get_bookmarks(book.file_hash)
            for bm in bookmarks:
                export.bookmarks.append(bm.to_dict())
            annotations = self._store.get_annotations(book.file_hash)
            for ann in annotations:
                export.annotations.append(ann.to_dict())
        return export

    def export_book(self, book: Book) -> ExportData:
        export = ExportData()
        export.books.append(book.to_dict())
        bookmarks = self._store.get_bookmarks(book.file_hash)
        for bm in bookmarks:
            export.bookmarks.append(bm.to_dict())
        annotations = self._store.get_annotations(book.file_hash)
        for ann in annotations:
            export.annotations.append(ann.to_dict())
        return export

    def export_bookmarks(self, books: list[Book]) -> ExportData:
        export = ExportData()
        for book in books:
            bookmarks = self._store.get_bookmarks(book.file_hash)
            for bm in bookmarks:
                export.bookmarks.append(bm.to_dict())
        return export

    def export_annotations(self, books: list[Book]) -> ExportData:
        export = ExportData()
        for book in books:
            annotations = self._store.get_annotations(book.file_hash)
            for ann in annotations:
                export.annotations.append(ann.to_dict())
        return export

    def save_to_file(self, export: ExportData, file_path: Path) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(export.to_dict(), f, indent=2, ensure_ascii=False)

    def load_from_file(self, file_path: Path) -> Optional[ExportData]:
        if not file_path.exists():
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return ExportData.from_dict(data)
        except (json.JSONDecodeError, KeyError):
            return None

    def import_data(self, export: ExportData) -> int:
        count = 0
        for bm_data in export.bookmarks:
            bm = Bookmark.from_dict(bm_data)
            existing = self._store.has_bookmark(bm.book_hash, bm.page)
            if not existing:
                self._store.add_bookmark(bm)
                count += 1
        for ann_data in export.annotations:
            ann = Annotation.from_dict(ann_data)
            self._store.add_annotation(ann)
            count += 1
        return count
