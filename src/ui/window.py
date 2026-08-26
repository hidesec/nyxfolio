from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk

from ..core.library import Library, LibraryFilter
from ..core.renderer import Renderer
from .controls import ReadingControls
from .sidebar import Sidebar
from .viewer import BookViewer


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application)
        self._library: Optional[Library] = None
        self._renderer: Optional[Renderer] = None
        self._setup_window()
        self._setup_layout()
        self._setup_actions()
        self._setup_shortcuts()

    def set_library(self, library: Library) -> None:
        self._library = library
        self._sidebar.set_library(library)

    def set_renderer(self, renderer: Renderer) -> None:
        self._renderer = renderer
        self._viewer.set_renderer(renderer)

    def _setup_window(self) -> None:
        self.set_title("NyxIolio")
        self.set_default_size(1200, 800)
        self.set_size_request(800, 600)

        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            .sidebar {
                background-color: @theme_bg_color;
            }
            .viewer {
                background-color: @theme_base_color;
            }
            .controls {
                background-color: @theme_bg_color;
                border-top: 1px solid @theme_fg_color;
            }
        """)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _setup_layout(self) -> None:
        self._toast_overlay = Adw.ToastOverlay()
        self.set_content(self._toast_overlay)

        self._breakpoint = Adw.Breakpoint.new(800.0)
        self._breakpoint.add_setter(self._sidebar, "reveal", False)
        self.add_breakpoint(self._breakpoint)

        self._main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self._toast_overlay.set_child(self._main_box)

        self._sidebar = Sidebar()
        self._sidebar.set_size_request(280, -1)
        self._sidebar.connect("book-selected", self._on_book_selected)
        self._sidebar.connect("filter-changed", self._on_filter_changed)
        self._main_box.append(self._sidebar)

        self._paned = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        self._main_box.append(self._paned)

        self._viewer = BookViewer()
        self._viewer.connect("page-changed", self._on_page_changed)
        self._paned.set_start_child(self._viewer)

        self._controls = ReadingControls()
        self._controls.connect("page-navigate", self._on_page_navigate)
        self._controls.connect("zoom-change", self._on_zoom_change)
        self._controls.connect("theme-change", self._on_theme_change)
        self._paned.set_end_child(self._controls)

    def _setup_actions(self) -> None:
        open_action = Gio.SimpleAction.new("open-file", None)
        open_action.connect("activate", self._on_open_file)
        self.add_action(open_action)

        preferences_action = Gio.SimpleAction.new("preferences", None)
        preferences_action.connect("activate", self._on_preferences)
        self.add_action(preferences_action)

        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about)
        self.add_action(about_action)

        fullscreen_action = Gio.SimpleAction.new("fullscreen", None)
        fullscreen_action.connect("activate", self._on_fullscreen)
        self.add_action(fullscreen_action)

    def _setup_shortcuts(self) -> None:
        self.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("<Control>o"),
                Gtk.ActionEntry.new("open-file", None),
            )
        )
        self.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("F11"),
                Gtk.ActionEntry.new("fullscreen", None),
            )
        )
        self.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("<Control>plus"),
                Gtk.ActionEntry.new("zoom-in", None),
            )
        )
        self.add_shortcut(
            Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string("<Control>minus"),
                Gtk.ActionEntry.new("zoom-out", None),
            )
        )

    def _on_book_selected(self, sidebar: Sidebar, book_hash: str) -> None:
        if self._library is None:
            return
        book = self._library.get_book(book_hash)
        if book is None:
            return
        if self._renderer is not None:
            self._renderer.load_book(book.file_path)
            self._viewer.load_page(0)
            self._controls.set_total_pages(self._renderer.total_pages)
            self._controls.set_current_page(0)
            self._library.add_to_recent(book_hash)

    def _on_filter_changed(self, sidebar: Sidebar, filter_type: LibraryFilter) -> None:
        if self._library is not None:
            self._sidebar.refresh_books(filter_type)

    def _on_page_changed(self, viewer: BookViewer, page: int) -> None:
        self._controls.set_current_page(page)

    def _on_page_navigate(
        self, controls: ReadingControls, page: int
    ) -> None:
        if self._renderer is not None:
            content = self._renderer.go_to_page(page)
            if content is not None:
                self._viewer.set_content(content)

    def _on_zoom_change(
        self, controls: ReadingControls, zoom_level: float
    ) -> None:
        if self._renderer is not None:
            self._renderer.config.zoom_level = zoom_level
            self._viewer.refresh()

    def _on_theme_change(
        self, controls: ReadingControls, theme: str
    ) -> None:
        if self._renderer is not None:
            if theme == "dark":
                self._renderer.set_dark_mode(True)
            elif theme == "sepia":
                self._renderer.set_sepia_mode(True)
            else:
                self._renderer.set_light_mode()
            self._viewer.refresh()

    def _on_open_file(self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]) -> None:
        dialog = Gtk.FileDialog()
        dialog.set_title("Open Book")

        epub_filter = Gtk.FileFilter()
        epub_filter.set_name("EPUB files")
        epub_filter.add_pattern("*.epub")

        pdf_filter = Gtk.FileFilter()
        pdf_filter.set_name("PDF files")
        pdf_filter.add_pattern("*.pdf")

        comic_filter = Gtk.FileFilter()
        comic_filter.set_name("Comic files")
        comic_filter.add_pattern("*.cbz")
        comic_filter.add_pattern("*.cbr")

        all_filter = Gtk.FileFilter()
        all_filter.set_name("All files")
        all_filter.add_pattern("*")

        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(epub_filter)
        filters.append(pdf_filter)
        filters.append(comic_filter)
        filters.append(all_filter)
        dialog.set_filters(filters)

        dialog.open(self, None, self._on_file_opened)

    def _on_file_opened(
        self, dialog: Gtk.FileDialog, result: Gio.AsyncResult
    ) -> None:
        try:
            file = dialog.open_finish(result)
            if file is not None and self._library is not None:
                from ..core.book import Book
                book = Book(file.get_path())
                self._library.add_book(book)
                self._sidebar.refresh_all()
                self._on_book_selected(self._sidebar, book.file_hash)
        except GLib.Error:
            pass

    def _on_preferences(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        pass

    def _on_about(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        about = Adw.AboutWindow(
            transient_for=self,
            application_name="NyxIolio",
            developer_name="NyxIolio Developers",
            version="0.1.0",
            developers=["NyxIolio Developers"],
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/hidesec/nyxfolio",
            issue_url="https://github.com/hidesec/nyxfolio/issues",
        )
        about.present()

    def _on_fullscreen(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        if self.is_fullscreen():
            self.unfullscreen()
        else:
            self.fullscreen()
