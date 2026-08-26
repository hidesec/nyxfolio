from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class WindowConfig:
    width: int = 1200
    height: int = 800
    maximized: bool = False
    fullscreen: bool = False


@dataclass
class ReaderConfig:
    font_family: str = "serif"
    font_size: int = 16
    line_height: float = 1.5
    margin_horizontal: int = 40
    margin_vertical: int = 20
    background_color: str = "#ffffff"
    text_color: str = "#000000"
    dark_mode: bool = False
    sepia_mode: bool = False


@dataclass
class LibraryConfig:
    library_path: Path = field(default_factory=lambda: Path.home() / "Books")
    auto_scan: bool = True
    sort_by: str = "title"
    sort_reverse: bool = False
    max_recent: int = 50


@dataclass
class Config:
    window: WindowConfig = field(default_factory=WindowConfig)
    reader: ReaderConfig = field(default_factory=ReaderConfig)
    library: LibraryConfig = field(default_factory=LibraryConfig)
    version: str = "0.1.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "window": {
                "width": self.window.width,
                "height": self.window.height,
                "maximized": self.window.maximized,
                "fullscreen": self.window.fullscreen,
            },
            "reader": {
                "font_family": self.reader.font_family,
                "font_size": self.reader.font_size,
                "line_height": self.reader.line_height,
                "margin_horizontal": self.reader.margin_horizontal,
                "margin_vertical": self.reader.margin_vertical,
                "background_color": self.reader.background_color,
                "text_color": self.reader.text_color,
                "dark_mode": self.reader.dark_mode,
                "sepia_mode": self.reader.sepia_mode,
            },
            "library": {
                "library_path": str(self.library.library_path),
                "auto_scan": self.library.auto_scan,
                "sort_by": self.library.sort_by,
                "sort_reverse": self.library.sort_reverse,
                "max_recent": self.library.max_recent,
            },
            "version": self.version,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Config:
        config = cls()
        window_data = data.get("window", {})
        config.window.width = window_data.get("width", 1200)
        config.window.height = window_data.get("height", 800)
        config.window.maximized = window_data.get("maximized", False)
        config.window.fullscreen = window_data.get("fullscreen", False)

        reader_data = data.get("reader", {})
        config.reader.font_family = reader_data.get("font_family", "serif")
        config.reader.font_size = reader_data.get("font_size", 16)
        config.reader.line_height = reader_data.get("line_height", 1.5)
        config.reader.margin_horizontal = reader_data.get("margin_horizontal", 40)
        config.reader.margin_vertical = reader_data.get("margin_vertical", 20)
        config.reader.background_color = reader_data.get("background_color", "#ffffff")
        config.reader.text_color = reader_data.get("text_color", "#000000")
        config.reader.dark_mode = reader_data.get("dark_mode", False)
        config.reader.sepia_mode = reader_data.get("sepia_mode", False)

        library_data = data.get("library", {})
        library_path = library_data.get("library_path")
        if library_path:
            config.library.library_path = Path(library_path)
        config.library.auto_scan = library_data.get("auto_scan", True)
        config.library.sort_by = library_data.get("sort_by", "title")
        config.library.sort_reverse = library_data.get("sort_reverse", False)
        config.library.max_recent = library_data.get("max_recent", 50)

        config.version = data.get("version", "0.1.0")
        return config


class ConfigManager:
    def __init__(self, config_dir: Optional[Path] = None) -> None:
        self._config_dir = config_dir or Path.home() / ".config" / "nyxfolio"
        self._config_file = self._config_dir / "config.json"
        self._config = Config()

    @property
    def config(self) -> Config:
        return self._config

    def load(self) -> Config:
        if not self._config_file.exists():
            return self._config
        try:
            with open(self._config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._config = Config.from_dict(data)
        except (json.JSONDecodeError, KeyError, ValueError):
            pass
        return self._config

    def save(self) -> None:
        self._config_dir.mkdir(parents=True, exist_ok=True)
        with open(self._config_file, "w", encoding="utf-8") as f:
            json.dump(self._config.to_dict(), f, indent=2, ensure_ascii=False)

    def reset(self) -> None:
        self._config = Config()
        self.save()

    def update_window(self, width: int, height: int, maximized: bool) -> None:
        self._config.window.width = width
        self._config.window.height = height
        self._config.window.maximized = maximized
        self.save()

    def update_reader(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            if hasattr(self._config.reader, key):
                setattr(self._config.reader, key, value)
        self.save()
