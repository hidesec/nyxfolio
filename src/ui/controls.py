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

        separator2 = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.append(separator2)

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
