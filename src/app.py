from __future__ import annotations

import sys
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk

from .core.bookmark import AnnotationStore
from .core.library import Library, LibraryConfig
from .core.renderer import Renderer, RenderConfig
from .ui.window import MainWindow
from .utils.config import ConfigManager
from .utils.file_utils import FileUtils


class Application(Adw.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id="com.nyxfolio.nyxfolio",
            flags=Gio.ApplicationFlags.HANDLES_OPEN,
        )
        self._config_manager = ConfigManager()
        self._library: Optional[Library] = None
        self._renderer: Optional[Renderer] = None
        self._annotation_store: Optional[AnnotationStore] = None
        self._window: Optional[MainWindow] = None
        self.connect("activate", self._on_activate)
        self.connect("open", self._on_open)
        self.connect("shutdown", self._on_shutdown)

    def _on_activate(self, application: Adw.Application) -> None:
        self._config_manager.load()
        self._init_core()
        self._create_window()

    def _on_open(
        self,
        application: Adw.Application,
        files: list[Gio.File],
        n_files: int,
        hint: str,
    ) -> None:
        self._config_manager.load()
        self._init_core()
        self._create_window()

        if files:
            first_file = files[0]
            file_path = first_file.get_path()
            if file_path:
                self._open_file(file_path)

    def _on_shutdown(self, application: Adw.Application) -> None:
        if self._window is not None:
            width, height = self._window.get_default_size()
            maximized = self._window.is_maximized()
            self._config_manager.update_window(width, height, maximized)
        self._config_manager.save()

    def _init_core(self) -> None:
        config = self._config_manager.config
        library_config = LibraryConfig.default(config.library.library_path)
        FileUtils.ensure_directory(config.library.library_path)
        self._library = Library(library_config)
        self._renderer = Renderer(RenderConfig())
        annotation_path = FileUtils.get_config_dir() / "annotations.json"
        self._annotation_store = AnnotationStore(annotation_path)

    def _create_window(self) -> None:
        self._window = MainWindow(self)
        config = self._config_manager.config

        self._window.set_default_size(config.window.width, config.window.height)
        if config.window.maximized:
            self._window.maximize()

        self._window.set_library(self._library)
        self._window.set_renderer(self._renderer)
        self._window.set_annotation_store(self._annotation_store)
        self._window.present()

        if self._library.config.library_path.exists():
            self._library.scan_directory(self._library.config.library_path)
            self._window._sidebar.refresh_all()

    def _open_file(self, file_path: str) -> None:
        from .core.book import Book
        path = FileUtils.get_home_dir() / file_path
        if not path.exists():
            path = FileUtils.get_config_dir() / file_path
        if not path.exists():
            return
        try:
            book = Book(path)
            if self._library:
                self._library.add_book(book)
                if self._window:
                    self._window._sidebar.refresh_all()
                    self._window._on_book_selected(self._window._sidebar, book.file_hash)
        except (ValueError, FileNotFoundError):
            pass


def main() -> int:
    app = Application()
    return app.run(sys.argv)
