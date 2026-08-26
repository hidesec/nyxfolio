import tempfile
from pathlib import Path

import pytest

from src.core.book import Book, BookFormat, BookMetadata


class TestBookFormat:
    def test_from_extension_epub(self) -> None:
        assert BookFormat.from_extension(".epub") == BookFormat.EPUB

    def test_from_extension_pdf(self) -> None:
        assert BookFormat.from_extension(".pdf") == BookFormat.PDF

    def test_from_extension_cbz(self) -> None:
        assert BookFormat.from_extension(".cbz") == BookFormat.CBZ

    def test_from_extension_txt(self) -> None:
        assert BookFormat.from_extension(".txt") == BookFormat.TXT

    def test_from_extension_unknown(self) -> None:
        assert BookFormat.from_extension(".xyz") == BookFormat.TXT

    def test_mime_type(self) -> None:
        assert BookFormat.EPUB.mime_type == "application/epub+zip"
        assert BookFormat.PDF.mime_type == "application/pdf"


class TestBookMetadata:
    def test_default_values(self) -> None:
        metadata = BookMetadata()
        assert metadata.title == ""
        assert metadata.author == ""
        assert metadata.publisher == ""

    def test_to_dict(self) -> None:
        metadata = BookMetadata()
        metadata.title = "Test Book"
        metadata.author = "Author"
        data = metadata.to_dict()
        assert data["title"] == "Test Book"
        assert data["author"] == "Author"

    def test_from_dict(self) -> None:
        data = {
            "title": "Test Book",
            "author": "Author",
            "publisher": "Publisher",
        }
        metadata = BookMetadata.from_dict(data)
        assert metadata.title == "Test Book"
        assert metadata.author == "Author"
        assert metadata.publisher == "Publisher"


class TestBook:
    def test_create_book(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        assert book.file_path == book_file
        assert book.format == BookFormat.EPUB
        assert book.display_title == "test"

    def test_book_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            Book(Path("/nonexistent/file.epub"))

    def test_book_hash(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.write_text("test content")
        book = Book(book_file)
        assert len(book.file_hash) == 64

    def test_book_progress(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        book.progress = 0.5
        assert book.progress == 0.5

    def test_book_progress_invalid(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        with pytest.raises(ValueError):
            book.progress = 1.5

    def test_book_page(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        book.page = 10
        assert book.page == 10

    def test_book_page_negative(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        with pytest.raises(ValueError):
            book.page = -1

    def test_book_equality(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.write_text("same content")
        book1 = Book(book_file)
        book2 = Book(book_file)
        assert book1 == book2

    def test_book_repr(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        assert "test" in repr(book)

    def test_book_to_dict(self, tmp_path: Path) -> None:
        book_file = tmp_path / "test.epub"
        book_file.touch()
        book = Book(book_file)
        data = book.to_dict()
        assert "file_path" in data
        assert "format" in data
        assert "metadata" in data
