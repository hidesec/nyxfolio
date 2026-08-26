from __future__ import annotations

import hashlib
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Optional


class BookFormat(Enum):
    EPUB = auto()
    PDF = auto()
    CBZ = auto()
    CBR = auto()
    FB2 = auto()
    MOBI = auto()
    TXT = auto()

    @classmethod
    def from_extension(cls, extension: str) -> BookFormat:
        mapping = {
            ".epub": cls.EPUB,
            ".pdf": cls.PDF,
            ".cbz": cls.CBZ,
            ".cbr": cls.CBR,
            ".fb2": cls.FB2,
            ".mobi": cls.MOBI,
            ".txt": cls.TXT,
        }
        return mapping.get(extension.lower(), cls.TXT)

    @property
    def mime_type(self) -> str:
        mime_map = {
            BookFormat.EPUB: "application/epub+zip",
            BookFormat.PDF: "application/pdf",
            BookFormat.CBZ: "application/x-cbz",
            BookFormat.CBR: "application/x-cbr",
            BookFormat.FB2: "application/x-fictionbook+xml",
            BookFormat.MOBI: "application/x-mobipocket-ebook",
            BookFormat.TXT: "text/plain",
        }
        return mime_map[self]


class BookMetadata:
    def __init__(self) -> None:
        self.title: str = ""
        self.author: str = ""
        self.publisher: str = ""
        self.language: str = ""
        self.isbn: str = ""
        self.description: str = ""
        self.cover_path: Optional[Path] = None
        self.created_at: datetime = datetime.now()
        self.modified_at: datetime = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "author": self.author,
            "publisher": self.publisher,
            "language": self.language,
            "isbn": self.isbn,
            "description": self.description,
            "cover_path": str(self.cover_path) if self.cover_path else None,
            "created_at": self.created_at.isoformat(),
            "modified_at": self.modified_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BookMetadata:
        metadata = cls()
        metadata.title = data.get("title", "")
        metadata.author = data.get("author", "")
        metadata.publisher = data.get("publisher", "")
        metadata.language = data.get("language", "")
        metadata.isbn = data.get("isbn", "")
        metadata.description = data.get("description", "")
        cover_path = data.get("cover_path")
        if cover_path:
            metadata.cover_path = Path(cover_path)
        created_at = data.get("created_at")
        if created_at:
            metadata.created_at = datetime.fromisoformat(created_at)
        modified_at = data.get("modified_at")
        if modified_at:
            metadata.modified_at = datetime.fromisoformat(modified_at)
        return metadata


class Book:
    def __init__(self, file_path: Path) -> None:
        if not file_path.exists():
            raise FileNotFoundError(f"Book file not found: {file_path}")
        self._file_path = file_path
        self._format = BookFormat.from_extension(file_path.suffix)
        self._metadata = BookMetadata()
        self._file_hash: Optional[str] = None
        self._page: int = 0
        self._progress: float = 0.0
        self._last_read: Optional[datetime] = None

    @property
    def file_path(self) -> Path:
        return self._file_path

    @property
    def format(self) -> BookFormat:
        return self._format

    @property
    def metadata(self) -> BookMetadata:
        return self._metadata

    @metadata.setter
    def metadata(self, value: BookMetadata) -> None:
        self._metadata = value

    @property
    def file_hash(self) -> str:
        if self._file_hash is None:
            self._file_hash = self._compute_hash()
        return self._file_hash

    @property
    def page(self) -> int:
        return self._page

    @page.setter
    def page(self, value: int) -> None:
        if value < 0:
            raise ValueError("Page cannot be negative")
        self._page = value
        self._last_read = datetime.now()

    @property
    def progress(self) -> float:
        return self._progress

    @progress.setter
    def progress(self, value: float) -> None:
        if not 0.0 <= value <= 1.0:
            raise ValueError("Progress must be between 0.0 and 1.0")
        self._progress = value
        self._last_read = datetime.now()

    @property
    def last_read(self) -> Optional[datetime]:
        return self._last_read

    @property
    def display_title(self) -> str:
        return self._metadata.title or self._file_path.stem

    @property
    def display_author(self) -> str:
        return self._metadata.author or "Unknown Author"

    def _compute_hash(self) -> str:
        sha256 = hashlib.sha256()
        with open(self._file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": str(self._file_path),
            "format": self._format.name,
            "metadata": self._metadata.to_dict(),
            "page": self._page,
            "progress": self._progress,
            "last_read": self._last_read.isoformat() if self._last_read else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Book:
        book = cls(Path(data["file_path"]))
        book._format = BookFormat[data["format"]]
        book._metadata = BookMetadata.from_dict(data.get("metadata", {}))
        book._page = data.get("page", 0)
        book._progress = data.get("progress", 0.0)
        last_read = data.get("last_read")
        if last_read:
            book._last_read = datetime.fromisoformat(last_read)
        return book

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Book):
            return NotImplemented
        return self.file_hash == other.file_hash

    def __hash__(self) -> int:
        return hash(self.file_hash)

    def __repr__(self) -> str:
        return f"Book(title={self.display_title!r}, format={self._format.name})"
