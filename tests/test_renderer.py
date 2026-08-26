from pathlib import Path

import pytest

from src.core.renderer import ReadingMode, Renderer, RenderConfig, PageSize


class TestRenderConfig:
    def test_default_values(self) -> None:
        config = RenderConfig()
        assert config.font_family == "serif"
        assert config.font_size == 16
        assert config.line_height == 1.5
        assert config.dark_mode is False

    def test_dark_mode(self) -> None:
        config = RenderConfig()
        config.apply_dark_mode()
        assert config.dark_mode is True
        assert config.sepia_mode is False
        assert config.background_color == "#1a1a2e"

    def test_sepia_mode(self) -> None:
        config = RenderConfig()
        config.apply_sepia_mode()
        assert config.sepia_mode is True
        assert config.dark_mode is False
        assert config.background_color == "#f4ecd8"

    def test_light_mode(self) -> None:
        config = RenderConfig()
        config.apply_dark_mode()
        config.apply_light_mode()
        assert config.dark_mode is False
        assert config.sepia_mode is False

    def test_increase_font_size(self) -> None:
        config = RenderConfig()
        config.font_size = 16
        config.increase_font_size()
        assert config.font_size == 18

    def test_increase_font_size_max(self) -> None:
        config = RenderConfig()
        config.font_size = 72
        config.increase_font_size()
        assert config.font_size == 72

    def test_decrease_font_size(self) -> None:
        config = RenderConfig()
        config.font_size = 16
        config.decrease_font_size()
        assert config.font_size == 14

    def test_decrease_font_size_min(self) -> None:
        config = RenderConfig()
        config.font_size = 8
        config.decrease_font_size()
        assert config.font_size == 8

    def test_to_css(self) -> None:
        config = RenderConfig()
        css = config.to_css()
        assert "font-family" in css
        assert "font-size" in css


class TestRenderer:
    def test_create_renderer(self) -> None:
        renderer = Renderer()
        assert renderer.current_page == 0
        assert renderer.total_pages == 0
        assert renderer.progress == 0.0

    def test_load_text_file(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World\n" * 100)
        renderer = Renderer()
        result = renderer.load_book(text_file)
        assert result is True
        assert renderer.total_pages > 0

    def test_load_nonexistent_file(self) -> None:
        renderer = Renderer()
        result = renderer.load_book(Path("/nonexistent/file.txt"))
        assert result is False

    def test_render_page_empty(self) -> None:
        renderer = Renderer()
        content = renderer.render_page(0)
        assert content is None

    def test_next_page(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World\n\nSecond paragraph\n\nThird paragraph")
        renderer = Renderer()
        renderer.load_book(text_file)
        result = renderer.next_page()
        assert result is not None

    def test_previous_page(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World\n\nSecond paragraph\n\nThird paragraph")
        renderer = Renderer()
        renderer.load_book(text_file)
        renderer.next_page()
        result = renderer.previous_page()
        assert result is not None

    def test_go_to_page(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello\n" * 100)
        renderer = Renderer()
        renderer.load_book(text_file)
        result = renderer.go_to_page(0)
        assert result is not None

    def test_go_to_percentage(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello\n" * 100)
        renderer = Renderer()
        renderer.load_book(text_file)
        result = renderer.go_to_percentage(0.5)
        assert result is not None

    def test_set_font_size(self) -> None:
        renderer = Renderer()
        renderer.set_font_size(20)
        assert renderer.config.font_size == 20

    def test_set_dark_mode(self) -> None:
        renderer = Renderer()
        renderer.set_dark_mode(True)
        assert renderer.config.dark_mode is True

    def test_set_sepia_mode(self) -> None:
        renderer = Renderer()
        renderer.set_sepia_mode(True)
        assert renderer.config.sepia_mode is True

    def test_reading_mode_default(self) -> None:
        renderer = Renderer()
        assert renderer.reading_mode == ReadingMode.PAGINATED

    def test_set_reading_mode(self) -> None:
        renderer = Renderer()
        renderer.set_reading_mode(ReadingMode.SCROLLED)
        assert renderer.reading_mode == ReadingMode.SCROLLED

    def test_search_text(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World\nFoo Bar\nHello Again")
        renderer = Renderer()
        renderer.load_book(text_file)
        results = renderer.search_text("Hello")
        assert len(results) == 2
        assert results[0].page == 0

    def test_search_text_no_results(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World")
        renderer = Renderer()
        renderer.load_book(text_file)
        results = renderer.search_text("xyz")
        assert len(results) == 0

    def test_search_text_empty_query(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Hello World")
        renderer = Renderer()
        renderer.load_book(text_file)
        results = renderer.search_text("")
        assert len(results) == 0

    def test_toc_empty(self) -> None:
        renderer = Renderer()
        assert len(renderer.toc.entries) == 0

    def test_get_page_content(self, tmp_path: Path) -> None:
        text_file = tmp_path / "test.txt"
        text_file.write_text("Page one\n\nPage two")
        renderer = Renderer()
        renderer.load_book(text_file)
        content = renderer.get_page_content(0)
        assert "Page one" in content
