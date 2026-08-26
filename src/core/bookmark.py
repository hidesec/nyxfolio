from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4


@dataclass
class Bookmark:
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    book_hash: str = ""
    page: int = 0
    position: float = 0.0
    title: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "book_hash": self.book_hash,
            "page": self.page,
            "position": self.position,
            "title": self.title,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Bookmark:
        bm = cls()
        bm.id = data.get("id", bm.id)
        bm.book_hash = data.get("book_hash", "")
        bm.page = data.get("page", 0)
        bm.position = data.get("position", 0.0)
        bm.title = data.get("title", "")
        created_at = data.get("created_at")
        if created_at:
            bm.created_at = datetime.fromisoformat(created_at)
        return bm


@dataclass
class Annotation:
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    book_hash: str = ""
    page: int = 0
    start_offset: int = 0
    end_offset: int = 0
    selected_text: str = ""
    note: str = ""
    color: str = "#ffff00"
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "book_hash": self.book_hash,
            "page": self.page,
            "start_offset": self.start_offset,
            "end_offset": self.end_offset,
            "selected_text": self.selected_text,
            "note": self.note,
            "color": self.color,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Annotation:
        ann = cls()
        ann.id = data.get("id", ann.id)
        ann.book_hash = data.get("book_hash", "")
        ann.page = data.get("page", 0)
        ann.start_offset = data.get("start_offset", 0)
        ann.end_offset = data.get("end_offset", 0)
        ann.selected_text = data.get("selected_text", "")
        ann.note = data.get("note", "")
        ann.color = data.get("color", "#ffff00")
        created_at = data.get("created_at")
        if created_at:
            ann.created_at = datetime.fromisoformat(created_at)
        return ann


class AnnotationStore:
    def __init__(self, store_path: Path) -> None:
        self._store_path = store_path
        self._bookmarks: dict[str, list[Bookmark]] = {}
        self._annotations: dict[str, list[Annotation]] = {}
        self._load()

    def get_bookmarks(self, book_hash: str) -> list[Bookmark]:
        return list(self._bookmarks.get(book_hash, []))

    def add_bookmark(self, bookmark: Bookmark) -> None:
        if bookmark.book_hash not in self._bookmarks:
            self._bookmarks[bookmark.book_hash] = []
        self._bookmarks[bookmark.book_hash].append(bookmark)
        self._save()

    def remove_bookmark(self, book_hash: str, bookmark_id: str) -> bool:
        if book_hash not in self._bookmarks:
            return False
        bookmarks = self._bookmarks[book_hash]
        for i, bm in enumerate(bookmarks):
            if bm.id == bookmark_id:
                bookmarks.pop(i)
                self._save()
                return True
        return False

    def has_bookmark(self, book_hash: str, page: int) -> Optional[Bookmark]:
        for bm in self._bookmarks.get(book_hash, []):
            if bm.page == page:
                return bm
        return None

    def get_annotations(self, book_hash: str) -> list[Annotation]:
        return list(self._annotations.get(book_hash, []))

    def add_annotation(self, annotation: Annotation) -> None:
        if annotation.book_hash not in self._annotations:
            self._annotations[annotation.book_hash] = []
        self._annotations[annotation.book_hash].append(annotation)
        self._save()

    def remove_annotation(self, book_hash: str, annotation_id: str) -> bool:
        if book_hash not in self._annotations:
            return False
        annotations = self._annotations[book_hash]
        for i, ann in enumerate(annotations):
            if ann.id == annotation_id:
                annotations.pop(i)
                self._save()
                return True
        return False

    def update_annotation(self, book_hash: str, annotation: Annotation) -> bool:
        if book_hash not in self._annotations:
            return False
        annotations = self._annotations[book_hash]
        for i, ann in enumerate(annotations):
            if ann.id == annotation.id:
                annotations[i] = annotation
                self._save()
                return True
        return False

    def _load(self) -> None:
        if not self._store_path.exists():
            return
        try:
            with open(self._store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for bm_data in data.get("bookmarks", []):
                bm = Bookmark.from_dict(bm_data)
                if bm.book_hash not in self._bookmarks:
                    self._bookmarks[bm.book_hash] = []
                self._bookmarks[bm.book_hash].append(bm)
            for ann_data in data.get("annotations", []):
                ann = Annotation.from_dict(ann_data)
                if ann.book_hash not in self._annotations:
                    self._annotations[ann.book_hash] = []
                self._annotations[ann.book_hash].append(ann)
        except (json.JSONDecodeError, KeyError):
            pass

    def _save(self) -> None:
        data = {
            "bookmarks": [
                bm.to_dict()
                for bms in self._bookmarks.values()
                for bm in bms
            ],
            "annotations": [
                ann.to_dict()
                for anns in self._annotations.values()
                for ann in anns
            ],
        }
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._store_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
