from pathlib import Path

import pytest

from src.core.book import Book, BookFormat
from src.core.library import Library, LibraryConfig, LibraryFilter


@pytest.fixture
def library_config(tmp_path: Path) -> LibraryConfig:
    return LibraryConfig(
        library_path=tmp_path / "books",
        metadata_path=tmp_path / "metadata.json",
    )


@pytest.fixture
def library(library_config: LibraryConfig) -> Library:
    return Library(library_config)


@pytest.fixture
def sample_book(tmp_path: Path) -> Book:
    book_file = tmp_path / "sample.epub"
    book_file.write_text("test content")
    return Book(book_file)


class TestLibrary:
    def test_create_library(self, library: Library) -> None:
        assert len(library.books) == 0

    def test_add_book(self, library: Library, sample_book: Book) -> None:
        result = library.add_book(sample_book)
        assert result is True
        assert len(library.books) == 1

    def test_add_duplicate_book(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        result = library.add_book(sample_book)
        assert result is False
        assert len(library.books) == 1

    def test_remove_book(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        result = library.remove_book(sample_book.file_hash)
        assert result is True
        assert len(library.books) == 0

    def test_remove_nonexistent_book(self, library: Library) -> None:
        result = library.remove_book("nonexistent_hash")
        assert result is False

    def test_get_book(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        book = library.get_book(sample_book.file_hash)
        assert book is not None
        assert book.file_path == sample_book.file_path

    def test_toggle_favorite(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        result = library.toggle_favorite(sample_book.file_hash)
        assert result is True
        assert library.is_favorite(sample_book.file_hash)

    def test_toggle_favorite_off(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        library.toggle_favorite(sample_book.file_hash)
        result = library.toggle_favorite(sample_book.file_hash)
        assert result is False
        assert not library.is_favorite(sample_book.file_hash)

    def test_add_to_recent(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        library.add_to_recent(sample_book.file_hash)
        recent = library.get_recent()
        assert len(recent) == 1
        assert recent[0].file_path == sample_book.file_path

    def test_filter_books(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        all_books = library.filter_books(LibraryFilter.ALL)
        assert len(all_books) == 1
        epub_books = library.filter_books(LibraryFilter.EPUB)
        assert len(epub_books) == 1
        pdf_books = library.filter_books(LibraryFilter.PDF)
        assert len(pdf_books) == 0

    def test_search(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        results = library.search("sample")
        assert len(results) == 1

    def test_search_no_results(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        results = library.search("nonexistent")
        assert len(results) == 0

    def test_sort_books(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        sorted_books = library.sort_books()
        assert len(sorted_books) == 1

    def test_update_book(self, library: Library, sample_book: Book) -> None:
        library.add_book(sample_book)
        sample_book.progress = 0.75
        library.update_book(sample_book)
        book = library.get_book(sample_book.file_hash)
        assert book is not None
        assert book.progress == 0.75
