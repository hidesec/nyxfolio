from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Optional


class RenderBackend(Enum):
    WEBKIT = auto()
    POPPLER = auto()
    MUPDF = auto()
    NATIVE = auto()


class PageSize(Enum):
    FIT_WIDTH = auto()
    FIT_PAGE = auto()
    CUSTOM = auto()


@dataclass
class RenderConfig:
    font_family: str = "serif"
    font_size: int = 16
    line_height: float = 1.5
    margin_horizontal: int = 40
    margin_vertical: int = 20
    background_color: str = "#ffffff"
    text_color: str = "#000000"
    page_size: PageSize = PageSize.FIT_WIDTH
    zoom_level: float = 1.0
    brightness: float = 1.0
    contrast: float = 1.0
    grayscale: bool = False
    dark_mode: bool = False
    sepia_mode: bool = False

    def apply_dark_mode(self) -> None:
        self.dark_mode = True
        self.sepia_mode = False
        self.background_color = "#1a1a2e"
        self.text_color = "#e0e0e0"

    def apply_sepia_mode(self) -> None:
        self.sepia_mode = True
        self.dark_mode = False
        self.background_color = "#f4ecd8"
        self.text_color = "#5b4636"

    def apply_light_mode(self) -> None:
        self.dark_mode = False
        self.sepia_mode = False
        self.background_color = "#ffffff"
        self.text_color = "#000000"

    def increase_font_size(self) -> None:
        if self.font_size < 72:
            self.font_size += 2

    def decrease_font_size(self) -> None:
        if self.font_size > 8:
            self.font_size -= 2

    def to_css(self) -> str:
        return f"""
        body {{
            font-family: {self.font_family};
            font-size: {self.font_size}px;
            line-height: {self.line_height};
            color: {self.text_color};
            background-color: {self.background_color};
            margin: {self.margin_vertical}px {self.margin_horizontal}px;
            filter: brightness({self.brightness}) contrast({self.contrast});
            {"filter: grayscale(100%);" if self.grayscale else ""}
        }}
        img {{
            max-width: 100%;
            height: auto;
        }}
        """


class Renderer:
    def __init__(self, config: Optional[RenderConfig] = None) -> None:
        self._config = config or RenderConfig()
        self._current_page: int = 0
        self._total_pages: int = 0
        self._book_path: Optional[Path] = None
        self._content: Optional[str] = None

    @property
    def config(self) -> RenderConfig:
        return self._config

    @config.setter
    def config(self, value: RenderConfig) -> None:
        self._config = value

    @property
    def current_page(self) -> int:
        return self._current_page

    @property
    def total_pages(self) -> int:
        return self._total_pages

    @property
    def progress(self) -> float:
        if self._total_pages == 0:
            return 0.0
        return self._current_page / self._total_pages

    @property
    def book_path(self) -> Optional[Path]:
        return self._book_path

    def load_book(self, file_path: Path) -> bool:
        if not file_path.exists():
            return False
        self._book_path = file_path
        self._current_page = 0
        self._load_content()
        return True

    def render_page(self, page: int) -> Optional[str]:
        if self._content is None:
            return None
        if page < 0 or page >= self._total_pages:
            return None
        self._current_page = page
        return self._wrap_content(self._content)

    def next_page(self) -> Optional[str]:
        if self._current_page < self._total_pages - 1:
            return self.render_page(self._current_page + 1)
        return None

    def previous_page(self) -> Optional[str]:
        if self._current_page > 0:
            return self.render_page(self._current_page - 1)
        return None

    def go_to_page(self, page: int) -> Optional[str]:
        return self.render_page(page)

    def go_to_percentage(self, percentage: float) -> Optional[str]:
        if not 0.0 <= percentage <= 1.0:
            return None
        page = int(percentage * self._total_pages)
        return self.render_page(min(page, self._total_pages - 1))

    def set_font_size(self, size: int) -> None:
        self._config.font_size = size

    def set_dark_mode(self, enabled: bool) -> None:
        if enabled:
            self._config.apply_dark_mode()
        else:
            self._config.apply_light_mode()

    def set_sepia_mode(self, enabled: bool) -> None:
        if enabled:
            self._config.apply_sepia_mode()
        else:
            self._config.apply_light_mode()

    def _load_content(self) -> None:
        if self._book_path is None:
            return
        suffix = self._book_path.suffix.lower()
        if suffix == ".epub":
            self._load_epub()
        elif suffix == ".pdf":
            self._load_pdf()
        elif suffix in (".cbz", ".cbr"):
            self._load_comic()
        elif suffix == ".txt":
            self._load_text()
        else:
            self._content = f"<p>Unsupported format: {suffix}</p>"
            self._total_pages = 1

    def _load_epub(self) -> None:
        try:
            import zipfile
            with zipfile.ZipFile(self._book_path, "r") as zf:
                html_files = [
                    n for n in zf.namelist()
                    if n.endswith((".html", ".xhtml", ".htm"))
                ]
                html_files.sort()
                content_parts = []
                for html_file in html_files:
                    content_parts.append(zf.read(html_file).decode("utf-8", errors="replace"))
                self._content = "\n".join(content_parts)
                self._total_pages = max(1, len(html_files))
        except Exception:
            self._content = "<p>Error loading EPUB file</p>"
            self._total_pages = 1

    def _load_pdf(self) -> None:
        try:
            import fitz
            doc = fitz.open(str(self._book_path))
            self._total_pages = len(doc)
            self._content = ""
            doc.close()
        except ImportError:
            self._content = "<p>PDF support requires PyMuPDF</p>"
            self._total_pages = 1

    def _load_comic(self) -> None:
        try:
            import zipfile
            with zipfile.ZipFile(self._book_path, "r") as zf:
                image_files = [
                    n for n in zf.namelist()
                    if n.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                ]
                image_files.sort()
                self._total_pages = len(image_files)
                self._content = ""
        except Exception:
            self._content = "<p>Error loading comic file</p>"
            self._total_pages = 1

    def _load_text(self) -> None:
        try:
            with open(self._book_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            lines = content.split("\n")
            self._total_pages = max(1, len(lines) // 50)
            self._content = content
        except Exception:
            self._content = "<p>Error loading text file</p>"
            self._total_pages = 1

    def _wrap_content(self, content: str) -> str:
        css = self._config.to_css()
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>{css}</style>
        </head>
        <body>
            {content}
        </body>
        </html>
        """
