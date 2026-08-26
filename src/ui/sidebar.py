from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import GObject, Gtk

from ..core.book import Book
from ..core.library import Library, LibraryFilter


class BookRow(Gtk.ListBoxRow):
    def __init__(self, book: Book) -> None:
        super().__init__()
        self._book = book
        self._setup_ui()

    @property
    def book(self) -> Book:
        return self._book

    def _setup_ui(self) -> None:
        box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
            margin_top=8,
            margin_bottom=8,
            margin_start=12,
            margin_end=12,
        )

        icon = Gtk.Image.new_from_icon_name("document-open-symbolic")
        icon.set_pixel_size(32)
        box.append(icon)

        info_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=2,
        )

        title_label = Gtk.Label(
            label=self._book.display_title,
            xalign=0,
        )
        title_label.add_css_class("title-4")
        title_label.set_ellipsize(3)
        info_box.append(title_label)

        author_label = Gtk.Label(
            label=self._book.display_author,
            xalign=0,
        )
        author_label.add_css_class("dim-label")
        author_label.set_ellipsize(3)
        info_box.append(author_label)

        box.append(info_box)

        if self._book.progress > 0:
            progress_label = Gtk.Label(
                label=f"{self._book.progress:.0%}",
                xalign=1,
            )
            progress_label.add_css_class("caption")
            box.append(progress_label)

        self.set_child(box)


class Sidebar(Gtk.Box):
    __gsignals__ = {
        "book-selected": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "filter-changed": (GObject.SignalFlags.RUN_LAST, None, (LibraryFilter,)),
    }

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._library: Optional[Library] = None
        self._current_filter: LibraryFilter = LibraryFilter.ALL
        self._setup_ui()
        self.add_css_class("sidebar")

    def set_library(self, library: Library) -> None:
        self._library = library
        self.refresh_all()

    def refresh_all(self) -> None:
        self._refresh_filter_buttons()
        self.refresh_books(self._current_filter)

    def refresh_books(self, filter_type: LibraryFilter) -> None:
        self._current_filter = filter_type
        self._book_list_box.remove_all()

        if self._library is None:
            return

        books = self._library.filter_books(filter_type)
        for book in books:
            row = BookRow(book)
            self._book_list_box.append(row)

    def _refresh_filter_buttons(self) -> None:
        pass

    def _setup_ui(self) -> None:
        header_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )

        title = Gtk.Label(label="Library")
        title.add_css_class("title-2")
        header_box.append(title)

        self.append(header_box)

        self._filter_bar = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=6,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        self._setup_filter_buttons()
        self.append(self._filter_bar)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Search books...")
        self._search_entry.set_margin_start(12)
        self._search_entry.set_margin_end(12)
        self._search_entry.set_margin_bottom(12)
        self._search_entry.connect("search-changed", self._on_search_changed)
        self.append(self._search_entry)

        self._book_list_box = Gtk.ListBox()
        self._book_list_box.setSelectionMode(Gtk.SelectionMode.SINGLE)
        self._book_list_box.set_filter_func(self._filter_func)
        self._book_list_box.connect("row-selected", self._on_row_selected)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(self._book_list_box)
        scrolled.set_vexpand(True)
        self.append(scrolled)

    def _setup_filter_buttons(self) -> None:
        filters = [
            ("All", LibraryFilter.ALL),
            ("EPUB", LibraryFilter.EPUB),
            ("PDF", LibraryFilter.PDF),
            ("Comic", LibraryFilter.CBZ),
            ("Recent", LibraryFilter.RECENT),
            ("Favorites", LibraryFilter.FAVORITES),
        ]

        self._filter_buttons: dict[LibraryFilter, Gtk.ToggleButton] = {}
        for label, filter_type in filters:
            button = Gtk.ToggleButton(label=label)
            button.set_group(self._filter_buttons.get(LibraryFilter.ALL))
            button.connect("toggled", self._on_filter_toggled, filter_type)
            self._filter_bar.append(button)
            self._filter_buttons[filter_type] = button

        if LibraryFilter.ALL in self._filter_buttons:
            self._filter_buttons[LibraryFilter.ALL].set_active(True)

    def _on_filter_toggled(
        self, button: Gtk.ToggleButton, filter_type: LibraryFilter
    ) -> None:
        if button.get_active():
            self._current_filter = filter_type
            self._book_list_box.invalidate_filter()
            self.emit("filter-changed", filter_type)

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self._book_list_box.invalidate_filter()

    def _filter_func(self, row: Gtk.ListBoxRow) -> bool:
        if not isinstance(row, BookRow):
            return False
        search_text = self._search_entry.get_text().lower()
        if search_text:
            return (
                search_text in row.book.display_title.lower()
                or search_text in row.book.display_author.lower()
            )
        return True

    def _on_row_selected(
        self, list_box: Gtk.ListBox, row: Optional[Gtk.ListBoxRow]
    ) -> None:
        if row is not None and isinstance(row, BookRow):
            self.emit("book-selected", row.book.file_hash)
