from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any, Optional

from .toc import TocEntry, TocModel


class RenderBackend(Enum):
    WEBKIT = auto()
    POPPLER = auto()
    MUPDF = auto()
    NATIVE = auto()


class PageSize(Enum):
    FIT_WIDTH = auto()
    FIT_PAGE = auto()
    CUSTOM = auto()


class ReadingMode(Enum):
    PAGINATED = auto()
    SCROLLED = auto()


class TextDirection(Enum):
    LTR = auto()
    RTL = auto()
    VERTICAL = auto()


class LayoutMode(Enum):
    REFLOWABLE = auto()
    FIXED = auto()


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
    reading_mode: ReadingMode = ReadingMode.PAGINATED
    text_direction: TextDirection = TextDirection.LTR
    layout_mode: LayoutMode = LayoutMode.REFLOWABLE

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
        direction_css = ""
        if self.text_direction == TextDirection.RTL:
            direction_css = "direction: rtl; unicode-bidi: bidi-override;"
        elif self.text_direction == TextDirection.VERTICAL:
            direction_css = (
                "writing-mode: vertical-rl; "
                "text-orientation: mixed; "
                "height: 100vh; "
                "overflow-x: auto; "
                "overflow-y: hidden;"
            )

        layout_css = ""
        if self.layout_mode == LayoutMode.FIXED:
            layout_css = (
                "img { max-width: none; max-height: 100vh; }"
            )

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
            {direction_css}
        }}
        img {{
            max-width: 100%;
            height: auto;
        }}
        {layout_css}
        .highlight {{
            background-color: #ffff00;
            padding: 1px 2px;
        }}
        .search-match {{
            background-color: #ff9632;
            padding: 1px 2px;
        }}
        .search-match-current {{
            background-color: #ff5722;
            padding: 1px 2px;
        }}
        """


@dataclass
class SearchResult:
    page: int
    offset: int
    context: str


class Renderer:
    def __init__(self, config: Optional[RenderConfig] = None) -> None:
        self._config = config or RenderConfig()
        self._current_page: int = 0
        self._total_pages: int = 0
        self._book_path: Optional[Path] = None
        self._content: Optional[str] = None
        self._raw_contents: list[str] = []
        self._toc = TocModel()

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

    @property
    def toc(self) -> TocModel:
        return self._toc

    @property
    def reading_mode(self) -> ReadingMode:
        return self._config.reading_mode

    def load_book(self, file_path: Path) -> bool:
        if not file_path.exists():
            return False
        self._book_path = file_path
        self._current_page = 0
        self._raw_contents = []
        self._load_content()
        return True

    def render_page(self, page: int) -> Optional[str]:
        if self._content is None:
            return None
        if page < 0 or page >= self._total_pages:
            return None
        self._current_page = page
        return self._wrap_content(self._get_page_content(page))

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

    def set_reading_mode(self, mode: ReadingMode) -> None:
        self._config.reading_mode = mode

    def set_text_direction(self, direction: TextDirection) -> None:
        self._config.text_direction = direction

    def set_layout_mode(self, mode: LayoutMode) -> None:
        self._config.layout_mode = mode

    def detect_text_direction(self) -> TextDirection:
        if not self._raw_contents:
            return TextDirection.LTR
        sample = self._raw_contents[0][:2000]
        rtl_chars = sum(
            1 for c in sample
            if '\u0590' <= c <= '\u08FF' or '\uFB50' <= c <= '\uFDFF' or '\uFE70' <= c <= '\uFEFF'
        )
        if rtl_chars > len(sample) * 0.3:
            return TextDirection.RTL
        return TextDirection.LTR

    def search_text(self, query: str) -> list[SearchResult]:
        if not query or not self._raw_contents:
            return []
        results: list[SearchResult] = []
        query_lower = query.lower()
        for page_idx, content in enumerate(self._raw_contents):
            content_lower = content.lower()
            start = 0
            while True:
                pos = content_lower.find(query_lower, start)
                if pos == -1:
                    break
                context_start = max(0, pos - 40)
                context_end = min(len(content), pos + len(query) + 40)
                context = content[context_start:context_end].replace("\n", " ").strip()
                results.append(SearchResult(
                    page=page_idx,
                    offset=pos,
                    context=f"...{context}...",
                ))
                start = pos + 1
        return results

    def get_page_content(self, page: int) -> str:
        return self._get_page_content(page)

    def _get_page_content(self, page: int) -> str:
        if not self._raw_contents:
            return self._content or ""
        if page < len(self._raw_contents):
            return self._raw_contents[page]
        return ""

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
                self._raw_contents = []
                for html_file in html_files:
                    raw = zf.read(html_file).decode("utf-8", errors="replace")
                    self._raw_contents.append(raw)
                self._total_pages = max(1, len(html_files))
                self._content = "\n".join(self._raw_contents)
                self._extract_toc_epub(zf)
        except Exception:
            self._content = "<p>Error loading EPUB file</p>"
            self._total_pages = 1

    def _extract_toc_epub(self, zf: Any) -> None:
        toc_entries: list[TocEntry] = []
        for name in zf.namelist():
            if name.endswith((".ncx",)):
                try:
                    ncx_data = zf.read(name).decode("utf-8", errors="replace")
                    toc_entries = self._parse_ncx(ncx_data)
                    break
                except Exception:
                    continue
        if not toc_entries:
            for name in zf.namelist():
                if "nav" in name.lower() and name.endswith((".html", ".xhtml", ".htm")):
                    try:
                        nav_data = zf.read(name).decode("utf-8", errors="replace")
                        toc_entries = self._parse_nav(nav_data)
                        break
                    except Exception:
                        continue
        self._toc.set_entries(toc_entries)

    def _parse_ncx(self, ncx_data: str) -> list[TocEntry]:
        entries: list[TocEntry] = []
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(ncx_data)
            ns = {"ncx": "http://www.daisy.org/z3986/2005/ncx/"}
            nav_points = root.findall(".//ncx:navPoint", ns)
            for np in nav_points:
                label_el = np.find("ncx:navLabel/ncx:text", ns)
                content_el = np.find("ncx:content", ns)
                if label_el is not None and content_el is not None:
                    title = label_el.text or ""
                    href = content_el.get("src", "")
                    entries.append(TocEntry(title=title, href=href))
        except Exception:
            pass
        return entries

    def _parse_nav(self, nav_data: str) -> list[TocEntry]:
        entries: list[TocEntry] = []
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(nav_data)
            ns = {"xhtml": "http://www.w3.org/1999/xhtml", "epub": "http://www.idpf.org/2007/ops"}
            nav_el = root.find(".//epub:nav", ns) or root.find(".//{http://www.w3.org/1999/xhtml}nav")
            if nav_el is None:
                return entries
            ol_el = nav_el.find("xhtml:ol", ns)
            if ol_el is None:
                return entries
            entries = self._parse_nav_ol(ol_el, ns)
        except Exception:
            pass
        return entries

    def _parse_nav_ol(self, ol_el: Any, ns: dict[str, str]) -> list[TocEntry]:
        entries: list[TocEntry] = []
        for li in ol_el.findall("xhtml:li", ns):
            a_el = li.find("xhtml:a", ns)
            if a_el is not None:
                title = a_el.text or ""
                href = a_el.get("href", "")
                entry = TocEntry(title=title, href=href)
                sub_ol = li.find("xhtml:ol", ns)
                if sub_ol is not None:
                    entry.children = self._parse_nav_ol(sub_ol, ns)
                entries.append(entry)
        return entries

    def _load_pdf(self) -> None:
        try:
            import fitz
            doc = fitz.open(str(self._book_path))
            self._total_pages = len(doc)
            self._raw_contents = []
            for page in doc:
                text = page.get_text()
                self._raw_contents.append(f"<p>{text}</p>")
            self._content = "\n".join(self._raw_contents)
            doc.close()
        except ImportError:
            self._content = "<p>PDF support requires PyMuPDF</p>"
            self._total_pages = 1

    def _load_comic(self) -> None:
        try:
            import base64
            import zipfile
            with zipfile.ZipFile(self._book_path, "r") as zf:
                image_files = [
                    n for n in zf.namelist()
                    if n.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                ]
                image_files.sort()
                self._raw_contents = []
                for img_file in image_files:
                    img_data = zf.read(img_file)
                    ext = img_file.rsplit(".", 1)[-1].lower()
                    mime = {
                        "jpg": "image/jpeg",
                        "jpeg": "image/jpeg",
                        "png": "image/png",
                        "gif": "image/gif",
                        "webp": "image/webp",
                    }.get(ext, "image/jpeg")
                    b64 = base64.b64encode(img_data).decode("ascii")
                    self._raw_contents.append(
                        f'<div style="text-align:center"><img src="data:{mime};base64,{b64}" style="max-width:100%;max-height:100vh"/></div>'
                    )
                self._total_pages = max(1, len(image_files))
                self._content = self._raw_contents[0] if self._raw_contents else ""
        except Exception:
            self._content = "<p>Error loading comic file</p>"
            self._total_pages = 1

    def _load_text(self) -> None:
        try:
            with open(self._book_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            paragraphs = content.split("\n\n")
            self._raw_contents = []
            for para in paragraphs:
                if para.strip():
                    self._raw_contents.append(f"<p>{para.strip()}</p>")
            if not self._raw_contents:
                self._raw_contents = ["<p>Empty file</p>"]
            self._total_pages = len(self._raw_contents)
            self._content = "\n".join(self._raw_contents)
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
