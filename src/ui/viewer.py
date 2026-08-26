from __future__ import annotations

import time
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("WebKit", "6.0")

from gi.repository import Gdk, GObject, Gtk, WebKit

from ..core.renderer import Renderer, SearchResult


class BookViewer(Gtk.ScrolledWindow):
    __gsignals__ = {
        "page-changed": (GObject.SignalFlags.RUN_LAST, None, (int,)),
        "text-selected": (GObject.SignalFlags.RUN_LAST, None, (str, int, int)),
        "word-double-clicked": (GObject.SignalFlags.RUN_LAST, None, (str, int, int)),
        "swipe-left": (GObject.SignalFlags.RUN_LAST, None, ()),
        "swipe-right": (GObject.SignalFlags.RUN_LAST, None, ()),
    }

    def __init__(self) -> None:
        super().__init__()
        self._renderer: Optional[Renderer] = None
        self._current_page: int = 0
        self._search_results: list[SearchResult] = []
        self._current_search_index: int = -1
        self._swipe_start_x: float = 0
        self._swipe_start_y: float = 0
        self._swipe_start_time: float = 0
        self._swipe_threshold: float = 80.0
        self._swipe_time_limit: float = 0.5
        self._setup_webview()
        self._setup_scroll()
        self._setup_gestures()

    def set_renderer(self, renderer: Renderer) -> None:
        self._renderer = renderer

    def load_page(self, page: int) -> None:
        if self._renderer is None:
            return
        content = self._renderer.render_page(page)
        if content is not None:
            content = self._inject_all_scripts(content)
            self._webview.load_html(content, None)
            self._current_page = page

    def set_content(self, html: str) -> None:
        self._webview.load_html(html, None)

    def refresh(self) -> None:
        if self._renderer is not None:
            content = self._renderer.render_page(self._current_page)
            if content is not None:
                content = self._inject_all_scripts(content)
                self._webview.load_html(content, None)

    def next_page(self) -> None:
        if self._renderer is None:
            return
        content = self._renderer.next_page()
        if content is not None:
            content = self._inject_all_scripts(content)
            self._webview.load_html(content, None)
            self._current_page = self._renderer.current_page
            self.emit("page-changed", self._current_page)

    def previous_page(self) -> None:
        if self._renderer is None:
            return
        content = self._renderer.previous_page()
        if content is not None:
            content = self._inject_all_scripts(content)
            self._webview.load_html(content, None)
            self._current_page = self._renderer.current_page
            self.emit("page-changed", self._current_page)

    def search_in_page(self, query: str) -> list[SearchResult]:
        if self._renderer is None:
            return []
        self._search_results = self._renderer.search_text(query)
        self._current_search_index = -1
        return self._search_results

    def next_search_result(self) -> Optional[SearchResult]:
        if not self._search_results:
            return None
        self._current_search_index = (
            (self._current_search_index + 1) % len(self._search_results)
        )
        result = self._search_results[self._current_search_index]
        if result.page != self._current_page:
            self.load_page(result.page)
        self._highlight_search_match(result)
        return result

    def previous_search_result(self) -> Optional[SearchResult]:
        if not self._search_results:
            return None
        self._current_search_index = (
            (self._current_search_index - 1) % len(self._search_results)
        )
        result = self._search_results[self._current_search_index]
        if result.page != self._current_page:
            self.load_page(result.page)
        self._highlight_search_match(result)
        return result

    def clear_search(self) -> None:
        self._search_results = []
        self._current_search_index = -1

    def go_to_href(self, href: str) -> None:
        if self._renderer is None or not self._renderer._raw_contents:
            return
        for i, content in enumerate(self._renderer._raw_contents):
            if href in content:
                self.load_page(i)
                break

    def show_lookup_result(self, x: int, y: int, title: str, summary: str, url: str, source: str) -> None:
        from ..core.lookup import LookupResult
        result = LookupResult(word=title, title=title, summary=summary, url=url, source=source)
        from ..core.lookup import LookupPopup
        js = LookupPopup.show_result_js(x, y, result)
        self._webview.run_javascript(js, None, None, None)

    def speak_selected_text(self) -> None:
        js = """
        (function() {
            var sel = window.getSelection();
            if (sel && sel.rangeCount > 0) {
                var text = sel.toString().trim();
                if (text.length > 0) {
                    window.__nyx_tts_text = text;
                }
            }
        })();
        """
        self._webview.run_javascript(js, None, None, None)

    @property
    def current_page(self) -> int:
        return self._current_page

    @property
    def webview(self) -> WebKit.WebView:
        return self._webview

    def _highlight_search_match(self, result: SearchResult) -> None:
        js = f"""
        (function() {{
            var body = document.body;
            var walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
            var offset = 0;
            while (walker.nextNode()) {{
                var node = walker.currentNode;
                var nodeLen = node.textContent.length;
                if (offset + nodeLen > {result.offset}) {{
                    var range = document.createRange();
                    range.setStart(node, {result.offset} - offset);
                    range.setEnd(node, {result.offset} - offset + {len(result.context)});
                    var span = document.createElement('span');
                    span.className = 'search-match-current';
                    range.surroundContents(span);
                    span.scrollIntoView({{behavior: 'smooth', block: 'center'}});
                    break;
                }}
                offset += nodeLen;
            }}
        }})();
        """
        self._webview.run_javascript(js, None, None, None)

    @property
    def search_result_count(self) -> int:
        return len(self._search_results)

    @property
    def current_search_index(self) -> int:
        return self._current_search_index

    def _inject_all_scripts(self, html: str) -> str:
        from ..core.footnotes import FootnoteExtractor
        from ..core.lookup import LookupPopup
        extractor = FootnoteExtractor()
        html = extractor.inject_popup_scripts(html)
        html = LookupPopup.inject_scripts(html)
        return html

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

    def _setup_gestures(self) -> None:
        self._click_controller = Gtk.GestureClick()
        self._click_controller.set_button(0)
        self._click_controller.connect("pressed", self._on_click_pressed)
        self._click_controller.connect("released", self._on_click_released)
        self._webview.add_controller(self._click_controller)

        self._drag_controller = Gtk.GestureDrag()
        self._drag_controller.connect("drag-begin", self._on_drag_begin)
        self._drag_controller.connect("drag-update", self._on_drag_update)
        self._drag_controller.connect("drag-end", self._on_drag_end)
        self._webview.add_controller(self._drag_controller)

    def _on_click_pressed(self, gesture: Gtk.GestureClick, n_press: int, x: float, y: float) -> None:
        pass

    def _on_click_released(self, gesture: Gtk.GestureClick, n_press: int, x: float, y: float) -> None:
        if n_press == 2:
            js = """
            (function() {
                var sel = window.getSelection();
                if (sel && sel.rangeCount > 0) {
                    var text = sel.toString().trim();
                    if (text.length > 0 && text.length < 100) {
                        var range = sel.getRangeAt(0);
                        var rect = range.getBoundingClientRect();
                        window.__nyx_selected_word = text;
                        window.__nyx_selected_x = rect.left;
                        window.__nyx_selected_y = rect.top;
                    }
                }
            })();
            """
            self._webview.run_javascript(js, None, None, None)

    def _on_drag_begin(self, gesture: Gtk.GestureDrag, start_x: float, start_y: float) -> None:
        self._swipe_start_x = start_x
        self._swipe_start_y = start_y
        self._swipe_start_time = time.time()

    def _on_drag_update(self, gesture: Gtk.GestureDrag, offset_x: float, offset_y: float) -> None:
        pass

    def _on_drag_end(self, gesture: Gtk.GestureDrag, offset_x: float, offset_y: float) -> None:
        elapsed = time.time() - self._swipe_start_time
        if elapsed > self._swipe_time_limit:
            return
        dx = offset_x
        dy = offset_y
        if abs(dx) > self._swipe_threshold and abs(dx) > abs(dy) * 1.5:
            if dx < 0:
                self.emit("swipe-left")
            else:
                self.emit("swipe-right")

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
