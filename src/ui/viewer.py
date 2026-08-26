from __future__ import annotations

from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")

from gi.repository import GObject, Gtk, WebKit

from ..core.renderer import Renderer


class BookViewer(Gtk.ScrolledWindow):
    __gsignals__ = {
        "page-changed": (GObject.SignalFlags.RUN_LAST, None, (int,)),
    }

    def __init__(self) -> None:
        super().__init__()
        self._renderer: Optional[Renderer] = None
        self._current_page: int = 0
        self._setup_webview()
        self._setup_scroll()

    def set_renderer(self, renderer: Renderer) -> None:
        self._renderer = renderer

    def load_page(self, page: int) -> None:
        if self._renderer is None:
            return
        content = self._renderer.render_page(page)
        if content is not None:
            self._webview.load_html(content, None)
            self._current_page = page

    def set_content(self, html: str) -> None:
        self._webview.load_html(html, None)

    def refresh(self) -> None:
        if self._renderer is not None:
            content = self._renderer.render_page(self._current_page)
            if content is not None:
                self._webview.load_html(content, None)

    def next_page(self) -> None:
        if self._renderer is None:
            return
        content = self._renderer.next_page()
        if content is not None:
            self._webview.load_html(content, None)
            self._current_page = self._renderer.current_page
            self.emit("page-changed", self._current_page)

    def previous_page(self) -> None:
        if self._renderer is None:
            return
        content = self._renderer.previous_page()
        if content is not None:
            self._webview.load_html(content, None)
            self._current_page = self._renderer.current_page
            self.emit("page-changed", self._current_page)

    @property
    def current_page(self) -> int:
        return self._current_page

    def _setup_webview(self) -> None:
        self._webview = WebKit.WebView()
        self._webview.set_vexpand(True)
        self._webview.set_hexpand(True)

        settings = self._webview.get_settings()
        settings.set_enable_javascript(True)
        settings.set_enable_page_cache(True)
        settings.set_enable_smooth_scrolling(True)

        self._webview.load_html(self._get_empty_page(), None)
        self.set_child(self._webview)

    def _setup_scroll(self) -> None:
        self.set_policy(
            Gtk.PolicyType.NEVER,
            Gtk.PolicyType.AUTOMATIC,
        )
        self.set_kinetic_scrolling(True)

    def _get_empty_page(self) -> str:
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    font-family: sans-serif;
                    color: #999;
                }
                .empty-state {
                    text-align: center;
                }
                .empty-state h2 {
                    margin: 0 0 8px 0;
                    font-size: 24px;
                }
                .empty-state p {
                    margin: 0;
                    font-size: 14px;
                }
            </style>
        </head>
        <body>
            <div class="empty-state">
                <h2>No book open</h2>
                <p>Open a book or select one from the library</p>
            </div>
        </body>
        </html>
        """

    def do_size_allocate(self, width: int, height: int, baseline: int) -> None:
        super().do_size_allocate(width, height, baseline)
        if self._renderer is not None:
            self._renderer.config.margin_horizontal = max(20, width // 10)
