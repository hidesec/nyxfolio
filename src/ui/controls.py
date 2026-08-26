from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import GObject, Gtk


class ReadingControls(Gtk.Box):
    __gsignals__ = {
        "page-navigate": (GObject.SignalFlags.RUN_LAST, None, (int,)),
        "zoom-change": (GObject.SignalFlags.RUN_LAST, None, (float,)),
        "theme-change": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "mode-change": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "search-next": (GObject.SignalFlags.RUN_LAST, None, ()),
        "search-previous": (GObject.SignalFlags.RUN_LAST, None, ()),
        "search-changed": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "tts-toggle": (GObject.SignalFlags.RUN_LAST, None, ()),
        "tts-stop": (GObject.SignalFlags.RUN_LAST, None, ()),
        "lookup-wikipedia": (GObject.SignalFlags.RUN_LAST, None, ()),
        "lookup-wiktionary": (GObject.SignalFlags.RUN_LAST, None, ()),
        "direction-change": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "layout-change": (GObject.SignalFlags.RUN_LAST, None, (str,)),
        "export-data": (GObject.SignalFlags.RUN_LAST, None, ()),
    }

    def __init__(self) -> None:
        super().__init__(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
        )
        self._current_page: int = 0
        self._total_pages: int = 0
        self._zoom_level: float = 1.0
        self._setup_ui()
        self.add_css_class("controls")
        self.set_margin_top(8)
        self.set_margin_bottom(8)
        self.set_margin_start(12)
        self.set_margin_end(12)

    def set_current_page(self, page: int) -> None:
        self._current_page = page
        self._page_spin.set_value(page)
        self._update_nav_buttons()

    def set_total_pages(self, total: int) -> None:
        self._total_pages = total
        self._page_spin.set_range(0, max(0, total - 1))
        self._update_nav_buttons()
        self._update_progress_label()

    def set_search_info(self, current: int, total: int) -> None:
        if total > 0:
            self._search_info_label.set_text(f"{current + 1}/{total}")
        else:
            self._search_info_label.set_text("No results")

    def focus_search(self) -> None:
        self._search_entry.grab_focus()

    def _setup_ui(self) -> None:
        self._prev_button = Gtk.Button(icon_name="go-previous-symbolic")
        self._prev_button.set_tooltip_text("Previous page")
        self._prev_button.connect("clicked", self._on_prev_clicked)
        self.append(self._prev_button)

        self._page_spin = Gtk.SpinButton()
        self._page_spin.set_range(0, 0)
        self._page_spin.set_increments(1, 10)
        self._page_spin.set_digits(0)
        self._page_spin.set_width_chars(5)
        self._page_spin.connect("value-changed", self._on_page_spin_changed)
        self.append(self._page_spin)

        self._page_separator = Gtk.Label(label="/")
        self.append(self._page_separator)

        self._total_label = Gtk.Label(label="0")
        self._total_label.set_width_chars(5)
        self.append(self._total_label)

        self._next_button = Gtk.Button(icon_name="go-next-symbolic")
        self._next_button.set_tooltip_text("Next page")
        self._next_button.connect("clicked", self._on_next_clicked)
        self.append(self._next_button)

        separator1 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.append(separator1)

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Find in book...")
        self._search_entry.set_width_chars(16)
        self._search_entry.connect("search-changed", self._on_search_changed)
        self._search_entry.connect("next-match", self._on_search_next)
        self._search_entry.connect("previous-match", self._on_search_previous)
        self._search_entry.connect("stop-search", self._on_search_stop)
        self.append(self._search_entry)

        self._search_info_label = Gtk.Label(label="")
        self._search_info_label.set_width_chars(8)
        self.append(self._search_info_label)

        self._search_prev_button = Gtk.Button(icon_name="go-up-symbolic")
        self._search_prev_button.set_tooltip_text("Previous match")
        self._search_prev_button.connect("clicked", self._on_search_prev_clicked)
        self.append(self._search_prev_button)

        self._search_next_button = Gtk.Button(icon_name="go-down-symbolic")
        self._search_next_button.set_tooltip_text("Next match")
        self._search_next_button.connect("clicked", self._on_search_next_clicked)
        self.append(self._search_next_button)

        separator2 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.append(separator2)

        self._zoom_out_button = Gtk.Button(icon_name="zoom-out-symbolic")
        self._zoom_out_button.set_tooltip_text("Zoom out")
        self._zoom_out_button.connect("clicked", self._on_zoom_out_clicked)
        self.append(self._zoom_out_button)

        self._zoom_label = Gtk.Label(label="100%")
        self._zoom_label.set_width_chars(5)
        self.append(self._zoom_label)

        self._zoom_in_button = Gtk.Button(icon_name="zoom-in-symbolic")
        self._zoom_in_button.set_tooltip_text("Zoom in")
        self._zoom_in_button.connect("clicked", self._on_zoom_in_clicked)
        self.append(self._zoom_in_button)

        separator3 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.append(separator3)

        self._mode_button = Gtk.ToggleButton(icon_name="view-dual-symbolic")
        self._mode_button.set_tooltip_text("Toggle reading mode (paginated/scroll)")
        self._mode_button.connect("toggled", self._on_mode_toggled)
        self.append(self._mode_button)

        self._tools_menu = Gtk.MenuButton()
        self._tools_menu.set_icon_name("emblem-system-symbolic")
        self._tools_menu.set_tooltip_text("Tools")

        tools_popover = Gtk.Popover()
        tools_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=8,
            margin_bottom=8,
            margin_start=8,
            margin_end=8,
        )

        tts_label = Gtk.Label(label="Text-to-Speech")
        tts_label.add_css_class("heading")
        tts_label.set_xalign(0)
        tools_box.append(tts_label)

        tts_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._tts_play_button = Gtk.Button(icon_name="media-playback-start-symbolic")
        self._tts_play_button.set_tooltip_text("Read aloud")
        self._tts_play_button.connect("clicked", self._on_tts_play)
        tts_box.append(self._tts_play_button)

        self._tts_stop_button = Gtk.Button(icon_name="media-playback-stop-symbolic")
        self._tts_stop_button.set_tooltip_text("Stop reading")
        self._tts_stop_button.connect("clicked", self._on_tts_stop)
        tts_box.append(self._tts_stop_button)

        tools_box.append(tts_box)

        lookup_label = Gtk.Label(label="Lookup")
        lookup_label.add_css_class("heading")
        lookup_label.set_xalign(0)
        tools_box.append(lookup_label)

        lookup_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        wiki_button = Gtk.Button(label="Wikipedia")
        wiki_button.connect("clicked", self._on_lookup_wikipedia)
        lookup_box.append(wiki_button)

        dict_button = Gtk.Button(label="Wiktionary")
        dict_button.connect("clicked", self._on_lookup_wiktionary)
        lookup_box.append(dict_button)

        tools_box.append(lookup_box)

        direction_label = Gtk.Label(label="Text Direction")
        direction_label.add_css_class("heading")
        direction_label.set_xalign(0)
        tools_box.append(direction_label)

        self._dir_ltr_button = Gtk.ToggleButton(label="LTR")
        self._dir_rtl_button = Gtk.ToggleButton(label="RTL")
        self._dir_rtl_button.set_group(self._dir_ltr_button)
        self._dir_vert_button = Gtk.ToggleButton(label="Vertical")
        self._dir_vert_button.set_group(self._dir_ltr_button)

        self._dir_ltr_button.connect("toggled", self._on_direction_toggled, "ltr")
        self._dir_rtl_button.connect("toggled", self._on_direction_toggled, "rtl")
        self._dir_vert_button.connect("toggled", self._on_direction_toggled, "vertical")

        self._dir_ltr_button.set_active(True)

        dir_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        dir_box.append(self._dir_ltr_button)
        dir_box.append(self._dir_rtl_button)
        dir_box.append(self._dir_vert_button)
        tools_box.append(dir_box)

        layout_label = Gtk.Label(label="Layout")
        layout_label.add_css_class("heading")
        layout_label.set_xalign(0)
        tools_box.append(layout_label)

        self._layout_reflow = Gtk.ToggleButton(label="Reflowable")
        self._layout_fixed = Gtk.ToggleButton(label="Fixed")
        self._layout_fixed.set_group(self._layout_reflow)

        self._layout_reflow.connect("toggled", self._on_layout_toggled, "reflowable")
        self._layout_fixed.connect("toggled", self._on_layout_toggled, "fixed")

        self._layout_reflow.set_active(True)

        layout_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        layout_box.append(self._layout_reflow)
        layout_box.append(self._layout_fixed)
        tools_box.append(layout_box)

        export_label = Gtk.Label(label="Export")
        export_label.add_css_class("heading")
        export_label.set_xalign(0)
        tools_box.append(export_label)

        export_button = Gtk.Button(label="Export Data")
        export_button.connect("clicked", self._on_export_clicked)
        tools_box.append(export_button)

        tools_popover.set_child(tools_box)
        self._tools_menu.set_popover(tools_popover)
        self.append(self._tools_menu)

        self._theme_menu = Gtk.MenuButton()
        self._theme_menu.set_icon_name("open-menu-symbolic")
        self._theme_menu.set_tooltip_text("Theme")

        theme_popover = Gtk.Popover()
        theme_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=8,
            margin_bottom=8,
            margin_start=8,
            margin_end=8,
        )

        light_button = Gtk.ToggleButton(label="Light")
        light_button.set_group(None)
        light_button.connect("toggled", self._on_theme_toggled, "light")
        theme_box.append(light_button)

        dark_button = Gtk.ToggleButton(label="Dark")
        dark_button.set_group(light_button)
        dark_button.connect("toggled", self._on_theme_toggled, "dark")
        theme_box.append(dark_button)

        sepia_button = Gtk.ToggleButton(label="Sepia")
        sepia_button.set_group(light_button)
        sepia_button.connect("toggled", self._on_theme_toggled, "sepia")
        theme_box.append(sepia_button)

        light_button.set_active(True)

        theme_popover.set_child(theme_box)
        self._theme_menu.set_popover(theme_popover)
        self.append(self._theme_menu)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        self.append(spacer)

        self._progress_bar = Gtk.ProgressBar()
        self._progress_bar.set_size_request(150, -1)
        self._progress_bar.set_show_text(False)
        self.append(self._progress_bar)

        self._progress_label = Gtk.Label(label="0%")
        self._progress_label.set_width_chars(5)
        self.append(self._progress_label)

        self._update_nav_buttons()

    def _update_nav_buttons(self) -> None:
        self._prev_button.set_sensitive(self._current_page > 0)
        self._next_button.set_sensitive(
            self._current_page < self._total_pages - 1
        )
        self._total_label.set_text(str(self._total_pages))
        self._update_progress_label()

    def _update_progress_label(self) -> None:
        if self._total_pages == 0:
            self._progress_label.set_text("0%")
            self._progress_bar.set_fraction(0.0)
        else:
            progress = self._current_page / self._total_pages
            self._progress_label.set_text(f"{progress:.0%}")
            self._progress_bar.set_fraction(progress)

    def _on_prev_clicked(self, button: Gtk.Button) -> None:
        if self._current_page > 0:
            self.emit("page-navigate", self._current_page - 1)

    def _on_next_clicked(self, button: Gtk.Button) -> None:
        if self._current_page < self._total_pages - 1:
            self.emit("page-navigate", self._current_page + 1)

    def _on_page_spin_changed(self, spin: Gtk.SpinButton) -> None:
        page = int(spin.get_value())
        if page != self._current_page:
            self.emit("page-navigate", page)

    def _on_zoom_in_clicked(self, button: Gtk.Button) -> None:
        self._zoom_level = min(3.0, self._zoom_level + 0.1)
        self._zoom_label.set_text(f"{self._zoom_level:.0%}")
        self.emit("zoom-change", self._zoom_level)

    def _on_zoom_out_clicked(self, button: Gtk.Button) -> None:
        self._zoom_level = max(0.3, self._zoom_level - 0.1)
        self._zoom_label.set_text(f"{self._zoom_level:.0%}")
        self.emit("zoom-change", self._zoom_level)

    def _on_theme_toggled(
        self, button: Gtk.ToggleButton, theme: str
    ) -> None:
        if button.get_active():
            self.emit("theme-change", theme)

    def _on_mode_toggled(self, button: Gtk.ToggleButton) -> None:
        mode = "scroll" if button.get_active() else "paginated"
        self.emit("mode-change", mode)

    def _on_direction_toggled(
        self, button: Gtk.ToggleButton, direction: str
    ) -> None:
        if button.get_active():
            self.emit("direction-change", direction)

    def _on_layout_toggled(
        self, button: Gtk.ToggleButton, layout: str
    ) -> None:
        if button.get_active():
            self.emit("layout-change", layout)

    def _on_tts_play(self, button: Gtk.Button) -> None:
        self.emit("tts-toggle")

    def _on_tts_stop(self, button: Gtk.Button) -> None:
        self.emit("tts-stop")

    def _on_lookup_wikipedia(self, button: Gtk.Button) -> None:
        self.emit("lookup-wikipedia")

    def _on_lookup_wiktionary(self, button: Gtk.Button) -> None:
        self.emit("lookup-wiktionary")

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        query = entry.get_text()
        if len(query) >= 2:
            self.emit("search-changed", query)

    def _on_search_next(self, entry: Gtk.SearchEntry) -> None:
        self.emit("search-next")

    def _on_search_previous(self, entry: Gtk.SearchEntry) -> None:
        self.emit("search-previous")

    def _on_search_stop(self, entry: Gtk.SearchEntry) -> None:
        entry.set_text("")
        self._search_info_label.set_text("")

    def _on_search_next_clicked(self, button: Gtk.Button) -> None:
        self.emit("search-next")

    def _on_search_prev_clicked(self, button: Gtk.Button) -> None:
        self.emit("search-previous")

    def _on_export_clicked(self, button: Gtk.Button) -> None:
        self.emit("export-data")
