from __future__ import annotations

from pathlib import Path
from typing import Optional


class FileUtils:
    SUPPORTED_EXTENSIONS: set[str] = {".epub", ".pdf", ".cbz", ".cbr", ".fb2", ".mobi", ".txt"}

    @staticmethod
    def is_supported(file_path: Path) -> bool:
        return file_path.suffix.lower() in FileUtils.SUPPORTED_EXTENSIONS

    @staticmethod
    def get_file_size(file_path: Path) -> int:
        return file_path.stat().st_size

    @staticmethod
    def get_file_size_human(file_path: Path) -> str:
        size = FileUtils.get_file_size(file_path)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    @staticmethod
    def ensure_directory(path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def get_unique_filename(directory: Path, filename: str) -> Path:
        file_path = directory / filename
        if not file_path.exists():
            return file_path
        stem = file_path.stem
        suffix = file_path.suffix
        counter = 1
        while file_path.exists():
            file_path = directory / f"{stem}_{counter}{suffix}"
            counter += 1
        return file_path

    @staticmethod
    def safe_delete(file_path: Path) -> bool:
        if not file_path.exists():
            return False
        if file_path.is_file():
            file_path.unlink()
            return True
        return False

    @staticmethod
    def copy_file(source: Path, destination: Path) -> Optional[Path]:
        if not source.exists():
            return None
        import shutil
        dest_path = FileUtils.ensure_directory(destination.parent) / source.name
        shutil.copy2(source, dest_path)
        return dest_path

    @staticmethod
    def get_relative_path(file_path: Path, base_path: Path) -> Path:
        try:
            return file_path.relative_to(base_path)
        except ValueError:
            return file_path

    @staticmethod
    def find_files(directory: Path, extensions: Optional[set[str]] = None) -> list[Path]:
        if not directory.exists():
            return []
        files = []
        for file_path in directory.rglob("*"):
            if file_path.is_file():
                if extensions is None or file_path.suffix.lower() in extensions:
                    files.append(file_path)
        return sorted(files)

    @staticmethod
    def get_home_dir() -> Path:
        return Path.home()

    @staticmethod
    def get_config_dir() -> Path:
        return Path.home() / ".config" / "nyxfolio"

    @staticmethod
    def get_data_dir() -> Path:
        return Path.home() / ".local" / "share" / "nyxfolio"
