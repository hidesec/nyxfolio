from pathlib import Path

import pytest

from src.core.bookmark import Annotation, AnnotationStore, Bookmark


class TestBookmark:
    def test_create_bookmark(self) -> None:
        bm = Bookmark(book_hash="abc123", page=5, title="Chapter 1")
        assert bm.book_hash == "abc123"
        assert bm.page == 5
        assert bm.title == "Chapter 1"
        assert len(bm.id) == 12

    def test_bookmark_to_dict(self) -> None:
        bm = Bookmark(book_hash="abc123", page=5, title="Chapter 1")
        data = bm.to_dict()
        assert data["book_hash"] == "abc123"
        assert data["page"] == 5
        assert data["title"] == "Chapter 1"
        assert "id" in data
        assert "created_at" in data

    def test_bookmark_from_dict(self) -> None:
        data = {
            "id": "test123",
            "book_hash": "abc123",
            "page": 5,
            "position": 0.5,
            "title": "Chapter 1",
            "created_at": "2026-01-01T00:00:00",
        }
        bm = Bookmark.from_dict(data)
        assert bm.id == "test123"
        assert bm.book_hash == "abc123"
        assert bm.page == 5
        assert bm.position == 0.5


class TestAnnotation:
    def test_create_annotation(self) -> None:
        ann = Annotation(
            book_hash="abc123",
            page=5,
            selected_text="Hello World",
            note="Important",
        )
        assert ann.book_hash == "abc123"
        assert ann.page == 5
        assert ann.selected_text == "Hello World"
        assert ann.note == "Important"
        assert ann.color == "#ffff00"

    def test_annotation_to_dict(self) -> None:
        ann = Annotation(
            book_hash="abc123",
            page=5,
            selected_text="Hello World",
        )
        data = ann.to_dict()
        assert data["book_hash"] == "abc123"
        assert data["selected_text"] == "Hello World"
        assert "id" in data

    def test_annotation_from_dict(self) -> None:
        data = {
            "id": "test123",
            "book_hash": "abc123",
            "page": 5,
            "start_offset": 10,
            "end_offset": 20,
            "selected_text": "Hello",
            "note": "Note",
            "color": "#ff0000",
            "created_at": "2026-01-01T00:00:00",
        }
        ann = Annotation.from_dict(data)
        assert ann.id == "test123"
        assert ann.color == "#ff0000"
        assert ann.start_offset == 10


class TestAnnotationStore:
    def test_create_store(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        assert len(store.get_bookmarks("abc")) == 0
        assert len(store.get_annotations("abc")) == 0

    def test_add_bookmark(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        bm = Bookmark(book_hash="abc123", page=5)
        store.add_bookmark(bm)
        bookmarks = store.get_bookmarks("abc123")
        assert len(bookmarks) == 1
        assert bookmarks[0].page == 5

    def test_remove_bookmark(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        bm = Bookmark(book_hash="abc123", page=5)
        store.add_bookmark(bm)
        result = store.remove_bookmark("abc123", bm.id)
        assert result is True
        assert len(store.get_bookmarks("abc123")) == 0

    def test_has_bookmark(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        bm = Bookmark(book_hash="abc123", page=5)
        store.add_bookmark(bm)
        found = store.has_bookmark("abc123", 5)
        assert found is not None
        not_found = store.has_bookmark("abc123", 10)
        assert not_found is None

    def test_add_annotation(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        ann = Annotation(book_hash="abc123", page=5, selected_text="Hello")
        store.add_annotation(ann)
        annotations = store.get_annotations("abc123")
        assert len(annotations) == 1
        assert annotations[0].selected_text == "Hello"

    def test_remove_annotation(self, tmp_path: Path) -> None:
        store = AnnotationStore(tmp_path / "store.json")
        ann = Annotation(book_hash="abc123", page=5, selected_text="Hello")
        store.add_annotation(ann)
        result = store.remove_annotation("abc123", ann.id)
        assert result is True
        assert len(store.get_annotations("abc123")) == 0

    def test_persistence(self, tmp_path: Path) -> None:
        store_path = tmp_path / "store.json"
        store1 = AnnotationStore(store_path)
        bm = Bookmark(book_hash="abc123", page=5)
        store1.add_bookmark(bm)

        store2 = AnnotationStore(store_path)
        bookmarks = store2.get_bookmarks("abc123")
        assert len(bookmarks) == 1
