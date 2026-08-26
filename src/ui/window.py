from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from ..core.book import Book
from ..core.bookmark import Annotation, AnnotationStore, Bookmark
from ..core.export import DataExporter, ExportData
from ..core.history import NavigationHistory
from ..core.library import Library, LibraryFilter
from ..core.lookup import LookupPopup, LookupService
from ..core.renderer import LayoutMode, ReadingMode, Renderer, TextDirection
from ..core.tts import TTSEngine
from .controls import ReadingControls
from .sidebar import Sidebar
from .viewer import BookViewer


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application)
        self._library: Optional[Library] = None
        self._renderer: Optional[Renderer] = None
        self._annotation_store: Optional[AnnotationStore] = None
        self._current_book: Optional[Book] = None
        self._history = NavigationHistory()
        self._tts = TTSEngine()
        self._lookup = LookupService()
        self._exporter: Optional[DataExporter] = None
        self._is_fullscreen: bool = False
        self._auto_hide_timeout: Optional[int] = None
        self._auto_hide_delay: int = 3
        self._last_mouse_time: float = 0
        self._setup_window()
        self._setup_layout()
        self._setup_actions()
        self._setup_shortcuts()
        self._setup_mouse_tracking()
        self.connect("notify::is-maximized", self._on_maximized_changed)

    def set_library(self, library: Library) -> None:
        self._library = library
        self._sidebar.set_library(library)

    def set_renderer(self, renderer: Renderer) -> None:
        self._renderer = renderer
        self._viewer.set_renderer(renderer)

    def set_annotation_store(self, store: AnnotationStore) -> None:
        self._annotation_store = store
        self._exporter = DataExporter(store)

    def _setup_window(self) -> None:
        self.set_title("NyxIolio")
        self.set_default_size(800, 700)
        self.set_size_request(400, 300)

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

        self._vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._toast_overlay.set_child(self._vbox)

        self._header = Adw.HeaderBar()
        self._vbox.append(self._header)

        open_button = Gtk.Button(icon_name="document-open-symbolic")
        open_button.set_tooltip_text("Open book")
        open_button.connect("clicked", lambda b: self.activate_action("open-file"))
        self._header.pack_start(open_button)

        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic")
        menu_button.set_tooltip_text("Menu")
        menu_model = Gio.Menu()
        menu_model.append("Preferences", "win.preferences")
        menu_model.append("About", "win.about")
        menu_button.set_menu_model(menu_model)
        self._header.pack_start(menu_button)

        self._main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self._main_box.set_vexpand(True)
        self._vbox.append(self._main_box)

        self._sidebar = Sidebar()
        self._sidebar.set_hexpand(False)
        self._sidebar.connect("book-selected", self._on_book_selected)
        self._sidebar.connect("filter-changed", self._on_filter_changed)
        self._sidebar.connect("toc-activated", self._on_toc_activated)
        self._sidebar.connect("bookmark-activated", self._on_bookmark_activated)
        self._sidebar.connect("bookmark-toggle", self._on_bookmark_toggle)
        self._sidebar.connect("bookmark-remove", self._on_bookmark_remove)
        self._sidebar.connect("annotation-remove", self._on_annotation_remove)

        self._sidebar_revealer = Gtk.Revealer()
        self._sidebar_revealer.set_child(self._sidebar)
        self._sidebar_revealer.set_reveal_child(True)
        self._sidebar_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_LEFT)
        self._sidebar_revealer.set_hexpand(False)
        self._main_box.append(self._sidebar_revealer)

        self._sidebar_separator = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self._main_box.append(self._sidebar_separator)

        self._content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._content_box.set_hexpand(True)
        self._content_box.set_vexpand(True)
        self._main_box.append(self._content_box)

        condition = Adw.BreakpointCondition.new_length(
            Adw.BreakpointConditionLengthType.MAX_WIDTH, 700, Adw.LengthUnit.PX
        )
        self._breakpoint = Adw.Breakpoint.new(condition)
        self._breakpoint.add_setter(self._sidebar_revealer, "reveal-child", False)
        self._breakpoint.add_setter(self._sidebar_separator, "visible", False)
        self.add_breakpoint(self._breakpoint)

        self._paned = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        self._content_box.append(self._paned)

        self._viewer = BookViewer()
        self._viewer.connect("page-changed", self._on_page_changed)
        self._viewer.connect("swipe-left", self._on_swipe_left)
        self._viewer.connect("swipe-right", self._on_swipe_right)
        self._paned.set_start_child(self._viewer)

        self._controls = ReadingControls()
        self._controls.connect("page-navigate", self._on_page_navigate)
        self._controls.connect("zoom-change", self._on_zoom_change)
        self._controls.connect("theme-change", self._on_theme_change)
        self._controls.connect("mode-change", self._on_mode_change)
        self._controls.connect("search-changed", self._on_search_changed)
        self._controls.connect("search-next", self._on_search_next)
        self._controls.connect("search-previous", self._on_search_previous)
        self._controls.connect("tts-toggle", self._on_tts_toggle)
        self._controls.connect("tts-stop", self._on_tts_stop)
        self._controls.connect("lookup-wikipedia", self._on_lookup_wikipedia)
        self._controls.connect("lookup-wiktionary", self._on_lookup_wiktionary)
        self._controls.connect("direction-change", self._on_direction_change)
        self._controls.connect("layout-change", self._on_layout_change)
        self._controls.connect("export-data", self._on_export_data)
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

        back_action = Gio.SimpleAction.new("go-back", None)
        back_action.connect("activate", self._on_go_back)
        self.add_action(back_action)

        forward_action = Gio.SimpleAction.new("go-forward", None)
        forward_action.connect("activate", self._on_go_forward)
        self.add_action(forward_action)

        tts_action = Gio.SimpleAction.new("tts-speak", None)
        tts_action.connect("activate", self._on_tts_speak_selection)
        self.add_action(tts_action)

        export_action = Gio.SimpleAction.new("export", None)
        export_action.connect("activate", self._on_export_dialog)
        self.add_action(export_action)

        import_action = Gio.SimpleAction.new("import", None)
        import_action.connect("activate", self._on_import_dialog)
        self.add_action(import_action)

        next_page_action = Gio.SimpleAction.new("next-page", None)
        next_page_action.connect("activate", self._on_action_next_page)
        self.add_action(next_page_action)

        prev_page_action = Gio.SimpleAction.new("prev-page", None)
        prev_page_action.connect("activate", self._on_action_prev_page)
        self.add_action(prev_page_action)

        font_up_action = Gio.SimpleAction.new("font-up", None)
        font_up_action.connect("activate", self._on_action_font_up)
        self.add_action(font_up_action)

        font_down_action = Gio.SimpleAction.new("font-down", None)
        font_down_action.connect("activate", self._on_action_font_down)
        self.add_action(font_down_action)

        search_action = Gio.SimpleAction.new("focus-search", None)
        search_action.connect("activate", self._on_action_focus_search)
        self.add_action(search_action)

        sidebar_action = Gio.SimpleAction.new("toggle-sidebar", None)
        sidebar_action.connect("activate", self._on_action_toggle_sidebar)
        self.add_action(sidebar_action)

        exit_fs_action = Gio.SimpleAction.new("exit-fullscreen", None)
        exit_fs_action.connect("activate", self._on_exit_fullscreen)
        self.add_action(exit_fs_action)

    def _setup_shortcuts(self) -> None:
        shortcuts = {
            "<Control>o": "open-file",
            "<Control>O": "open-file",
            "F11": "fullscreen",
            "Escape": "exit-fullscreen",
            "<Control>plus": "zoom-in",
            "<Control>equal": "zoom-in",
            "<Control>minus": "zoom-out",
            "<Alt>Left": "go-back",
            "<Alt>Right": "go-forward",
            "<Control>t": "tts-speak",
            "<Control>e": "export",
            "<Control>i": "import",
            "Right": "next-page",
            "Left": "prev-page",
            "space": "next-page",
            "BackSpace": "prev-page",
            "<Control>Up": "font-up",
            "<Control>Down": "font-down",
            "<Control>f": "focus-search",
            "<Control>b": "toggle-sidebar",
        }
        for trigger_str, action_name in shortcuts.items():
            trigger = Gtk.ShortcutTrigger.parse_string(trigger_str)
            shortcut = Gtk.Shortcut.new(
                trigger,
                Gtk.NamedAction.new(f"win.{action_name}"),
            )
            self.add_shortcut(shortcut)

    def _setup_mouse_tracking(self) -> None:
        self._motion_controller = Gtk.EventControllerMotion()
        self._motion_controller.connect("motion", self._on_mouse_motion)
        self.add_controller(self._motion_controller)

    def _on_mouse_motion(self, controller: Gtk.EventControllerMotion, x: float, y: float) -> None:
        self._last_mouse_time = time.time()
        if self._is_fullscreen:
            self._show_controls()
            self._schedule_auto_hide()

    def _schedule_auto_hide(self) -> None:
        if self._auto_hide_timeout is not None:
            GLib.source_remove(self._auto_hide_timeout)
        self._auto_hide_timeout = GLib.timeout_add_seconds(
            self._auto_hide_delay, self._auto_hide_controls
        )

    def _auto_hide_controls(self) -> bool:
        if not self._is_fullscreen:
            return False
        elapsed = time.time() - self._last_mouse_time
        if elapsed >= self._auto_hide_delay:
            self._hide_controls()
        return False

    def _show_controls(self) -> None:
        self._sidebar_revealer.set_reveal_child(True)

    def _hide_controls(self) -> None:
        if not self._is_fullscreen:
            return
        self._sidebar_revealer.set_reveal_child(False)

    def _on_maximized_changed(self, window: Gtk.Window, param: GLib.ParamSpec) -> None:
        if not self.is_maximized():
            self.set_default_size(800, 700)
            self.resize(800, 700)

    def _on_book_selected(self, sidebar: Sidebar, book_hash: str) -> None:
        if self._library is None:
            return
        book = self._library.get_book(book_hash)
        if book is None:
            return
        self._current_book = book
        self._history.clear()
        if self._renderer is not None:
            self._renderer.load_book(book.file_path)
            detected_dir = self._renderer.detect_text_direction()
            self._renderer.set_text_direction(detected_dir)
            start_page = book.page if book.page > 0 else 0
            self._history.push(start_page)
            self._viewer.load_page(start_page)
            self._controls.set_total_pages(self._renderer.total_pages)
            self._controls.set_current_page(start_page)
            self._library.add_to_recent(book_hash)
            self._sidebar.set_current_book(book_hash)
            self._sidebar.refresh_toc(self._renderer.toc.entries)
            self._update_bookmark_state()
            self._update_sidebar_annotations()

    def _on_filter_changed(self, sidebar: Sidebar, filter_value: int) -> None:
        if self._library is not None:
            filter_type = LibraryFilter(filter_value)
            self._sidebar.refresh_books(filter_type)

    def _on_toc_activated(self, sidebar: Sidebar, href: str) -> None:
        if self._renderer is not None and self._viewer is not None:
            self._viewer.go_to_href(href)

    def _on_bookmark_activated(
        self, sidebar: Sidebar, book_hash: str, page: int
    ) -> None:
        if self._renderer is not None:
            self._history.push(page)
            content = self._renderer.go_to_page(page)
            if content is not None:
                self._viewer.set_content(content)
                self._controls.set_current_page(page)

    def _on_bookmark_toggle(self, sidebar: Sidebar) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        existing = self._annotation_store.has_bookmark(
            self._current_book.file_hash, self._viewer.current_page
        )
        if existing:
            self._annotation_store.remove_bookmark(
                self._current_book.file_hash, existing.id
            )
            self._sidebar.set_bookmark_button_active(False)
        else:
            bookmark = Bookmark(
                book_hash=self._current_book.file_hash,
                page=self._viewer.current_page,
                position=self._viewer.current_page / max(1, self._renderer.total_pages - 1) if self._renderer else 0,
                title=f"Page {self._viewer.current_page + 1}",
            )
            self._annotation_store.add_bookmark(bookmark)
            self._sidebar.set_bookmark_button_active(True)
        self._refresh_bookmarks()

    def _on_bookmark_remove(self, sidebar: Sidebar, bookmark_id: str) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        self._annotation_store.remove_bookmark(
            self._current_book.file_hash, bookmark_id
        )
        self._refresh_bookmarks()

    def _on_annotation_remove(self, sidebar: Sidebar, annotation_id: str) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        self._annotation_store.remove_annotation(
            self._current_book.file_hash, annotation_id
        )
        self._update_sidebar_annotations()

    def _on_page_changed(self, viewer: BookViewer, page: int) -> None:
        self._controls.set_current_page(page)
        self._history.push(page)
        if self._current_book is not None:
            self._current_book.page = page
            if self._renderer is not None:
                self._current_book.progress = self._renderer.progress
            if self._library is not None:
                self._library.update_book(self._current_book)
        self._update_bookmark_state()

    def _on_page_navigate(
        self, controls: ReadingControls, page: int
    ) -> None:
        if self._renderer is not None:
            self._history.push(page)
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

    def _on_mode_change(
        self, controls: ReadingControls, mode: str
    ) -> None:
        if self._renderer is not None:
            if mode == "scroll":
                self._renderer.set_reading_mode(ReadingMode.SCROLLED)
            else:
                self._renderer.set_reading_mode(ReadingMode.PAGINATED)
            self._viewer.refresh()

    def _on_direction_change(
        self, controls: ReadingControls, direction: str
    ) -> None:
        if self._renderer is not None:
            mapping = {
                "ltr": TextDirection.LTR,
                "rtl": TextDirection.RTL,
                "vertical": TextDirection.VERTICAL,
            }
            self._renderer.set_text_direction(mapping.get(direction, TextDirection.LTR))
            self._viewer.refresh()

    def _on_layout_change(
        self, controls: ReadingControls, layout: str
    ) -> None:
        if self._renderer is not None:
            if layout == "fixed":
                self._renderer.set_layout_mode(LayoutMode.FIXED)
            else:
                self._renderer.set_layout_mode(LayoutMode.REFLOWABLE)
            self._viewer.refresh()

    def _on_search_changed(
        self, controls: ReadingControls, query: str
    ) -> None:
        results = self._viewer.search_in_page(query)
        if results:
            self._controls.set_search_info(0, len(results))
            self._viewer.next_search_result()
        else:
            self._controls.set_search_info(0, 0)

    def _on_search_next(self, controls: ReadingControls) -> None:
        result = self._viewer.next_search_result()
        if result:
            self._controls.set_search_info(
                self._viewer.current_search_index,
                self._viewer.search_result_count,
            )

    def _on_search_previous(self, controls: ReadingControls) -> None:
        result = self._viewer.previous_search_result()
        if result:
            self._controls.set_search_info(
                self._viewer.current_search_index,
                self._viewer.search_result_count,
            )

    def _on_tts_toggle(self, controls: ReadingControls) -> None:
        if self._tts.state.value == 1:
            self._tts.pause()
        elif self._tts.state.value == 2:
            self._tts.resume()
        else:
            self._on_tts_speak_page()

    def _on_tts_stop(self, controls: ReadingControls) -> None:
        self._tts.stop()

    def _on_tts_speak_page(self) -> None:
        if self._renderer is None:
            return
        content = self._renderer.get_page_content(self._viewer.current_page)
        import re
        text = re.sub(r'<[^>]+>', ' ', content)
        text = re.sub(r'\s+', ' ', text).strip()
        if text:
            self._tts.speak(text)

    def _on_tts_speak_selection(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        js = """
        (function() {
            var sel = window.getSelection();
            if (sel && sel.rangeCount > 0) {
                return sel.toString().trim();
            }
            return '';
        })();
        """
        self._viewer.webview.run_javascript(
            js, None, self._on_tts_got_selection, None
        )

    def _on_tts_got_selection(
        self, webview: WebKit.WebView, result: WebKit.JavascriptResult
    ) -> None:
        try:
            js_result = webview.run_javascript_finish(result)
            if js_result is not None:
                value = js_result.get_js_value()
                if value is not None and value.is_string():
                    text = value.to_string()
                    if text:
                        self._tts.speak(text)
        except Exception:
            pass

    def _on_lookup_wikipedia(self, controls: ReadingControls) -> None:
        self._do_lookup("wikipedia")

    def _on_lookup_wiktionary(self, controls: ReadingControls) -> None:
        self._do_lookup("wiktionary")

    def _do_lookup(self, source: str) -> None:
        js = """
        (function() {
            var sel = window.getSelection();
            if (sel && sel.rangeCount > 0) {
                var text = sel.toString().trim();
                if (text.length > 0 && text.length < 100) {
                    var range = sel.getRangeAt(0);
                    var rect = range.getBoundingClientRect();
                    return JSON.stringify({word: text, x: rect.left, y: rect.top});
                }
            }
            return '';
        })();
        """
        self._viewer.webview.run_javascript(
            js, None,
            lambda w, r: self._on_lookup_got_word(w, r, source),
            None,
        )

    def _on_lookup_got_word(
        self, webview: WebKit.WebView, result: WebKit.JavascriptResult, source: str
    ) -> None:
        try:
            js_result = webview.run_javascript_finish(result)
            if js_result is None:
                return
            value = js_result.get_js_value()
            if value is None or not value.is_string():
                return
            import json
            data = json.loads(value.to_string())
            word = data["word"]
            x = int(data["x"])
            y = int(data["y"])

            if source == "wikipedia":
                lookup_result = self._lookup.lookup_wikipedia(word)
            else:
                lookup_result = self._lookup.lookup_wiktionary(word)

            if lookup_result:
                self._viewer.show_lookup_result(
                    x, y,
                    lookup_result.title,
                    lookup_result.summary,
                    lookup_result.url,
                    lookup_result.source,
                )
        except Exception:
            pass

    def _on_swipe_left(self, viewer: BookViewer) -> None:
        self._viewer.next_page()

    def _on_swipe_right(self, viewer: BookViewer) -> None:
        self._viewer.previous_page()

    def _on_go_back(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        entry = self._history.go_back()
        if entry and self._renderer is not None:
            content = self._renderer.go_to_page(entry.page)
            if content is not None:
                self._viewer.set_content(content)
                self._controls.set_current_page(entry.page)

    def _on_go_forward(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        entry = self._history.go_forward()
        if entry and self._renderer is not None:
            content = self._renderer.go_to_page(entry.page)
            if content is not None:
                self._viewer.set_content(content)
                self._controls.set_current_page(entry.page)

    def _on_action_next_page(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        self._viewer.next_page()

    def _on_action_prev_page(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        self._viewer.previous_page()

    def _on_action_font_up(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        if self._renderer is not None:
            self._renderer.config.increase_font_size()
            self._viewer.refresh()

    def _on_action_font_down(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        if self._renderer is not None:
            self._renderer.config.decrease_font_size()
            self._viewer.refresh()

    def _on_action_focus_search(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        self._controls.focus_search()

    def _on_action_toggle_sidebar(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        current = self._sidebar_revealer.get_reveal_child()
        self._sidebar_revealer.set_reveal_child(not current)

    def _on_export_data(self, controls: ReadingControls) -> None:
        self._on_export_dialog(None, None)

    def _on_export_dialog(
        self, action: Optional[Gio.SimpleAction], parameter: Optional[Gio.Variant]
    ) -> None:
        if self._exporter is None or self._library is None:
            return
        dialog = Gtk.FileDialog()
        dialog.set_title("Export Data")
        dialog.set_initial_name("nyxfolio-export.json")

        json_filter = Gtk.FileFilter()
        json_filter.set_name("JSON files")
        json_filter.add_pattern("*.json")

        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(json_filter)
        dialog.set_filters(filters)

        dialog.save(self, None, self._on_export_file_saved)

    def _on_export_file_saved(
        self, dialog: Gtk.FileDialog, result: Gio.AsyncResult
    ) -> None:
        try:
            file = dialog.save_finish(result)
            if file is not None and self._exporter is not None and self._library is not None:
                export = self._exporter.export_all(self._library.books)
                self._exporter.save_to_file(export, Path(file.get_path()))
                toast = Adw.Toast(title="Data exported successfully")
                self._toast_overlay.add_toast(toast)
        except GLib.Error:
            pass

    def _on_import_dialog(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        if self._exporter is None:
            return
        dialog = Gtk.FileDialog()
        dialog.set_title("Import Data")

        json_filter = Gtk.FileFilter()
        json_filter.set_name("JSON files")
        json_filter.add_pattern("*.json")

        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(json_filter)
        dialog.set_filters(filters)

        dialog.open(self, None, self._on_import_file_opened)

    def _on_import_file_opened(
        self, dialog: Gtk.FileDialog, result: Gio.AsyncResult
    ) -> None:
        try:
            file = dialog.open_finish(result)
            if file is not None and self._exporter is not None:
                export = self._exporter.load_from_file(Path(file.get_path()))
                if export is not None:
                    count = self._exporter.import_data(export)
                    toast = Adw.Toast(title=f"Imported {count} items")
                    self._toast_overlay.add_toast(toast)
                    self._sidebar.refresh_all()
        except GLib.Error:
            pass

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
        if self._is_fullscreen:
            self.unfullscreen()
            self._is_fullscreen = False
            self._show_controls()
            if self._auto_hide_timeout is not None:
                GLib.source_remove(self._auto_hide_timeout)
                self._auto_hide_timeout = None
        else:
            self.fullscreen()
            self._is_fullscreen = True
            self._last_mouse_time = time.time()
            self._schedule_auto_hide()

    def _on_exit_fullscreen(
        self, action: Gio.SimpleAction, parameter: Optional[Gio.Variant]
    ) -> None:
        if self._is_fullscreen:
            self.unfullscreen()
            self._is_fullscreen = False
            self._show_controls()
            if self._auto_hide_timeout is not None:
                GLib.source_remove(self._auto_hide_timeout)
                self._auto_hide_timeout = None

    def _update_bookmark_state(self) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        existing = self._annotation_store.has_bookmark(
            self._current_book.file_hash, self._viewer.current_page
        )
        self._sidebar.set_bookmark_button_active(existing is not None)

    def _refresh_bookmarks(self) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        bookmarks = self._annotation_store.get_bookmarks(self._current_book.file_hash)
        self._sidebar.refresh_bookmarks(bookmarks)

    def _update_sidebar_annotations(self) -> None:
        if self._current_book is None or self._annotation_store is None:
            return
        annotations = self._annotation_store.get_annotations(self._current_book.file_hash)
        self._sidebar.refresh_annotations(annotations)
        self._refresh_bookmarks()
