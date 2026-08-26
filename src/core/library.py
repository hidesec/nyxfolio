from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Callable, Optional

from .book import Book, BookFormat


class LibraryFilter(Enum):
    ALL = auto()
    EPUB = auto()
    PDF = auto()
    CBZ = auto()
    CBR = auto()
    RECENT = auto()
    FAVORITES = auto()


@dataclass
class LibraryConfig:
    library_path: Path
    metadata_path: Path
    max_recent: int = 50

    @classmethod
    def default(cls, base_dir: Path) -> LibraryConfig:
        return cls(
            library_path=base_dir / "books",
            metadata_path=base_dir / "metadata.json",
        )


class Library:
    def __init__(self, config: LibraryConfig) -> None:
        self._config = config
        self._books: dict[str, Book] = {}
        self._favorites: set[str] = set()
        self._recent: list[str] = []
        self._load_metadata()

    @property
    def books(self) -> list[Book]:
        return list(self._books.values())

    @property
    def config(self) -> LibraryConfig:
        return self._config

    def get_book(self, file_hash: str) -> Optional[Book]:
        return self._books.get(file_hash)

    def add_book(self, book: Book) -> bool:
        if book.file_hash in self._books:
            return False
        self._books[book.file_hash] = book
        self._save_metadata()
        return True

    def remove_book(self, file_hash: str) -> bool:
        if file_hash not in self._books:
            return False
        del self._books[file_hash]
        self._favorites.discard(file_hash)
        self._recent = [h for h in self._recent if h != file_hash]
        self._save_metadata()
        return True

    def update_book(self, book: Book) -> None:
        self._books[book.file_hash] = book
        self._save_metadata()

    def toggle_favorite(self, file_hash: str) -> bool:
        if file_hash in self._favorites:
            self._favorites.discard(file_hash)
            self._save_metadata()
            return False
        self._favorites.add(file_hash)
        self._save_metadata()
        return True

    def is_favorite(self, file_hash: str) -> bool:
        return file_hash in self._favorites

    def add_to_recent(self, file_hash: str) -> None:
        if file_hash in self._recent:
            self._recent.remove(file_hash)
        self._recent.insert(0, file_hash)
        if len(self._recent) > self._config.max_recent:
            self._recent = self._recent[: self._config.max_recent]
        self._save_metadata()

    def get_recent(self) -> list[Book]:
        return [
            self._books[h]
            for h in self._recent
            if h in self._books
        ]

    def get_favorites(self) -> list[Book]:
        return [
            self._books[h]
            for h in self._favorites
            if h in self._books
        ]

    def filter_books(self, filter_type: LibraryFilter) -> list[Book]:
        if filter_type == LibraryFilter.ALL:
            return self.books
        if filter_type == LibraryFilter.RECENT:
            return self.get_recent()
        if filter_type == LibraryFilter.FAVORITES:
            return self.get_favorites()
        format_map = {
            LibraryFilter.EPUB: BookFormat.EPUB,
            LibraryFilter.PDF: BookFormat.PDF,
            LibraryFilter.CBZ: BookFormat.CBZ,
            LibraryFilter.CBR: BookFormat.CBR,
        }
        target_format = format_map.get(filter_type)
        if target_format is None:
            return self.books
        return [b for b in self.books if b.format == target_format]

    def search(self, query: str) -> list[Book]:
        query_lower = query.lower()
        return [
            book
            for book in self.books
            if query_lower in book.display_title.lower()
            or query_lower in book.display_author.lower()
            or query_lower in book.metadata.publisher.lower()
        ]

    def scan_directory(self, directory: Path) -> list[Book]:
        new_books = []
        for file_path in directory.rglob("*"):
            if file_path.is_file():
                try:
                    book = Book(file_path)
                    if book.file_hash not in self._books:
                        self.add_book(book)
                        new_books.append(book)
                except (ValueError, FileNotFoundError):
                    continue
        return new_books

    def sort_books(
        self,
        key: Callable[[Book], str] = lambda b: b.display_title,
        reverse: bool = False,
    ) -> list[Book]:
        return sorted(self.books, key=key, reverse=reverse)

    def _load_metadata(self) -> None:
        if not self._config.metadata_path.exists():
            return
        try:
            with open(self._config.metadata_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for book_data in data.get("books", []):
                try:
                    book = Book.from_dict(book_data)
                    self._books[book.file_hash] = book
                except (ValueError, FileNotFoundError):
                    continue
            self._favorites = set(data.get("favorites", []))
            self._recent = data.get("recent", [])
        except (json.JSONDecodeError, KeyError):
            pass

    def _save_metadata(self) -> None:
        data = {
            "books": [book.to_dict() for book in self._books.values()],
            "favorites": list(self._favorites),
            "recent": self._recent,
        }
        self._config.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._config.metadata_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
