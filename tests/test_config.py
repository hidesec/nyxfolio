from pathlib import Path

import pytest

from src.utils.config import Config, ConfigManager, WindowConfig, ReaderConfig, LibraryConfig


class TestWindowConfig:
    def test_default_values(self) -> None:
        config = WindowConfig()
        assert config.width == 1200
        assert config.height == 800
        assert config.maximized is False


class TestReaderConfig:
    def test_default_values(self) -> None:
        config = ReaderConfig()
        assert config.font_family == "serif"
        assert config.font_size == 16
        assert config.dark_mode is False


class TestLibraryConfig:
    def test_default_values(self) -> None:
        config = LibraryConfig()
        assert config.auto_scan is True
        assert config.max_recent == 50


class TestConfig:
    def test_default_values(self) -> None:
        config = Config()
        assert config.version == "0.1.0"

    def test_to_dict(self) -> None:
        config = Config()
        data = config.to_dict()
        assert "window" in data
        assert "reader" in data
        assert "library" in data

    def test_from_dict(self) -> None:
        data = {
            "window": {"width": 800, "height": 600},
            "reader": {"font_size": 20},
            "library": {"auto_scan": False},
        }
        config = Config.from_dict(data)
        assert config.window.width == 800
        assert config.window.height == 600
        assert config.reader.font_size == 20
        assert config.library.auto_scan is False


class TestConfigManager:
    def test_create_manager(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        assert manager.config is not None

    def test_load_default(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        config = manager.load()
        assert config.version == "0.1.0"

    def test_save_and_load(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        manager.config.reader.font_size = 24
        manager.save()

        manager2 = ConfigManager(tmp_path / "config")
        manager2.load()
        assert manager2.config.reader.font_size == 24

    def test_reset(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        manager.config.reader.font_size = 24
        manager.save()
        manager.reset()
        assert manager.config.reader.font_size == 16

    def test_update_window(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        manager.update_window(1024, 768, True)
        assert manager.config.window.width == 1024
        assert manager.config.window.height == 768
        assert manager.config.window.maximized is True

    def test_update_reader(self, tmp_path: Path) -> None:
        manager = ConfigManager(tmp_path / "config")
        manager.update_reader(font_size=24, dark_mode=True)
        assert manager.config.reader.font_size == 24
        assert manager.config.reader.dark_mode is True
