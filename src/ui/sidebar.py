from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import GObject, Gtk

from ..core.book import Book
from ..core.bookmark import Annotation, Bookmark
from ..core.library import Library, LibraryFilter
from ..core.toc import TocEntry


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


class TocRow(Gtk.ListBoxRow):
    def __init__(self, entry: TocEntry, depth: int = 0) -> None:
        super().__init__()
        self._entry = entry
        self._depth = depth
        self._setup_ui()

    @property
    def entry(self) -> TocEntry:
        return self._entry

    def _setup_ui(self) -> None:
        label = Gtk.Label(
            label=self._entry.title,
            xalign=0,
        )
        label.set_ellipsize(3)
        label.set_margin_start(self._depth * 16)
        self.set_child(label)


class BookmarkRow(Gtk.ListBoxRow):
    def __init__(self, bookmark: Bookmark) -> None:
        super().__init__()
        self._bookmark = bookmark
        self._setup_ui()

    @property
    def bookmark(self) -> Bookmark:
        return self._bookmark

    def _setup_ui(self) -> None:
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=2,
            margin_top=8,
            margin_bottom=8,
            margin_start=12,
            margin_end=12,
        )

        title = Gtk.Label(
            label=self._bookmark.title or f"Page {self._bookmark.page + 1}",
            xalign=0,
        )
        title.add_css_class("title-4")
        title.set_ellipsize(3)
        box.append(title)

        page_label = Gtk.Label(
            label=f"Page {self._bookmark.page + 1}",
            xalign=0,
        )
        page_label.add_css_class("dim-label")
        box.append(page_label)

        self.set_child(box)


class AnnotationRow(Gtk.ListBoxRow):
    def __init__(self, annotation: Annotation) -> None:
        super().__init__()
        self._annotation = annotation
        self._setup_ui()

    @property
    def annotation(self) -> Annotation:
        return self._annotation

    def _setup_ui(self) -> None:
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=2,
            margin_top=8,
            margin_bottom=8,
            margin_start=12,
            margin_end=12,
        )

        text = Gtk.Label(
            label=self._annotation.selected_text[:100],
            xalign=0,
        )
        text.add_css_class("title-4")
        text.set_ellipsize(3)
        box.append(text)

        if self._annotation.note:
            note_label = Gtk.Label(
                label=self._annotation.note,
                xalign=0,
            )
            note_label.add_css_class("dim-label")
            note_label.set_ellipsize(3)
            box.append(note_label)

        page_label = Gtk.Label(
            label=f"Page {self._annotation.page + 1}",
            xalign=0,
        )
        page_label.add_css_class("caption")
        box.append(page_label)

        self.set_child(box)


class Sidebar(Gtk.Box):
    __gsignals__ = {
        "book-selected": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "filter-changed": (GObject.SignalFlags.RUN_LAST, None, (int,)),
        "toc-activated": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "bookmark-activated": (GObject.SignalFlags.RUN_LAST, None, (str, int)),
        "bookmark-toggle": (GObject.SignalFlags.RUN_LAST, None, ()),
        "bookmark-remove": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "annotation-remove": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "search-activated": (GObject.SignalFlags.RUN_LAST, None, (str,)),
    }

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self._library: Optional[Library] = None
        self._current_filter: LibraryFilter = LibraryFilter.ALL
        self._current_book_hash: Optional[str] = None
        self._setup_ui()
        self.add_css_class("sidebar")

    def set_library(self, library: Library) -> None:
        self._library = library
        self.refresh_all()

    def set_current_book(self, book_hash: str) -> None:
        self._current_book_hash = book_hash

    def refresh_all(self) -> None:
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

    def refresh_toc(self, entries: list[TocEntry]) -> None:
        self._toc_list_box.remove_all()
        self._add_toc_entries(entries, 0)

    def _add_toc_entries(self, entries: list[TocEntry], depth: int) -> None:
        for entry in entries:
            row = TocRow(entry, depth)
            self._toc_list_box.append(row)
            self._add_toc_entries(entry.children, depth + 1)

    def refresh_bookmarks(self, bookmarks: list[Bookmark]) -> None:
        self._bookmark_list_box.remove_all()
        for bm in bookmarks:
            row = BookmarkRow(bm)
            self._bookmark_list_box.append(row)

    def refresh_annotations(self, annotations: list[Annotation]) -> None:
        self._annotation_list_box.remove_all()
        for ann in annotations:
            row = AnnotationRow(ann)
            self._annotation_list_box.append(row)

    def set_bookmark_button_active(self, active: bool) -> None:
        self._bookmark_toggle_button.set_active(active)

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

        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self._stack.set_transition_duration(200)

        self._book_list_box = Gtk.ListBox()
        self._book_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._book_list_box.set_filter_func(self._filter_func)
        self._book_list_box.connect("row-selected", self._on_row_selected)

        book_scrolled = Gtk.ScrolledWindow()
        book_scrolled.set_child(self._book_list_box)
        book_scrolled.set_vexpand(True)
        self._stack.add_titled(book_scrolled, "library", "Library")

        self._toc_list_box = Gtk.ListBox()
        self._toc_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._toc_list_box.connect("row-activated", self._on_toc_activated)

        toc_scrolled = Gtk.ScrolledWindow()
        toc_scrolled.set_child(self._toc_list_box)
        toc_scrolled.set_vexpand(True)
        self._stack.add_titled(toc_scrolled, "toc", "Contents")

        self._bookmark_list_box = Gtk.ListBox()
        self._bookmark_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._bookmark_list_box.connect("row-activated", self._on_bookmark_activated)

        bookmark_scrolled = Gtk.ScrolledWindow()
        bookmark_scrolled.set_child(self._bookmark_list_box)
        bookmark_scrolled.set_vexpand(True)
        self._stack.add_titled(bookmark_scrolled, "bookmarks", "Bookmarks")

        self._annotation_list_box = Gtk.ListBox()
        self._annotation_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._annotation_list_box.connect("row-activated", self._on_annotation_activated)

        annotation_scrolled = Gtk.ScrolledWindow()
        annotation_scrolled.set_child(self._annotation_list_box)
        annotation_scrolled.set_vexpand(True)
        self._stack.add_titled(annotation_scrolled, "annotations", "Annotations")

        self.append(self._stack)

        self._stack_switcher = Gtk.StackSwitcher()
        self._stack_switcher.set_stack(self._stack)
        self._stack_switcher.set_margin_top(6)
        self._stack_switcher.set_margin_bottom(6)
        self.append(self._stack_switcher)

        self._book_action_bar = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=6,
            margin_start=12,
            margin_end=12,
            margin_bottom=6,
        )

        self._bookmark_toggle_button = Gtk.ToggleButton(icon_name="bookmark-new-symbolic")
        self._bookmark_toggle_button.set_tooltip_text("Toggle bookmark")
        self._bookmark_toggle_button.connect("toggled", self._on_bookmark_toggled)
        self._book_action_bar.append(self._bookmark_toggle_button)

        self._bookmark_remove_button = Gtk.Button(icon_name="user-trash-symbolic")
        self._bookmark_remove_button.set_tooltip_text("Remove bookmark")
        self._bookmark_remove_button.connect("clicked", self._on_bookmark_remove_clicked)
        self._book_action_bar.append(self._bookmark_remove_button)

        self._annotation_remove_button = Gtk.Button(icon_name="user-trash-symbolic")
        self._annotation_remove_button.set_tooltip_text("Remove annotation")
        self._annotation_remove_button.connect("clicked", self._on_annotation_remove_clicked)
        self._book_action_bar.append(self._annotation_remove_button)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        self._book_action_bar.append(spacer)

        self.append(self._book_action_bar)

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
            if hasattr(self, "_book_list_box"):
                self._book_list_box.invalidate_filter()
            self.emit("filter-changed", filter_type.value)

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

    def _on_toc_activated(
        self, list_box: Gtk.ListBox, row: Gtk.ListBoxRow
    ) -> None:
        if isinstance(row, TocRow):
            self.emit("toc-activated", row.entry.href)

    def _on_bookmark_activated(
        self, list_box: Gtk.ListBox, row: Gtk.ListBoxRow
    ) -> None:
        if isinstance(row, BookmarkRow):
            self.emit("bookmark-activated", row.bookmark.book_hash, row.bookmark.page)

    def _on_bookmark_toggled(self, button: Gtk.ToggleButton) -> None:
        self.emit("bookmark-toggle")

    def _on_bookmark_remove_clicked(self, button: Gtk.Button) -> None:
        row = self._bookmark_list_box.get_selected_row()
        if isinstance(row, BookmarkRow) and self._current_book_hash:
            self.emit("bookmark-remove", row.bookmark.id)

    def _on_annotation_activated(
        self, list_box: Gtk.ListBox, row: Gtk.ListBoxRow
    ) -> None:
        if isinstance(row, AnnotationRow):
            pass

    def _on_annotation_remove_clicked(self, button: Gtk.Button) -> None:
        row = self._annotation_list_box.get_selected_row()
        if isinstance(row, AnnotationRow):
            self.emit("annotation-remove", row.annotation.id)
