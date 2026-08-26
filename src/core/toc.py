from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class TocEntry:
    title: str
    href: str
    page: int = 0
    children: list[TocEntry] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "href": self.href,
            "page": self.page,
            "children": [c.to_dict() for c in self.children],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TocEntry:
        entry = cls(
            title=data.get("title", ""),
            href=data.get("href", ""),
            page=data.get("page", 0),
        )
        for child_data in data.get("children", []):
            entry.children.append(TocEntry.from_dict(child_data))
        return entry


class TocModel:
    def __init__(self) -> None:
        self._entries: list[TocEntry] = []

    @property
    def entries(self) -> list[TocEntry]:
        return list(self._entries)

    def set_entries(self, entries: list[TocEntry]) -> None:
        self._entries = entries

    def find_by_href(self, href: str) -> Optional[TocEntry]:
        return self._find_recursive(self._entries, href)

    def find_by_page(self, page: int) -> Optional[TocEntry]:
        return self._find_by_page_recursive(self._entries, page)

    def get_flat_list(self) -> list[TocEntry]:
        result: list[TocEntry] = []
        self._flatten(self._entries, result)
        return result

    def _find_recursive(
        self, entries: list[TocEntry], href: str
    ) -> Optional[TocEntry]:
        for entry in entries:
            if entry.href == href:
                return entry
            found = self._find_recursive(entry.children, href)
            if found is not None:
                return found
        return None

    def _find_by_page_recursive(
        self, entries: list[TocEntry], page: int
    ) -> Optional[TocEntry]:
        for entry in entries:
            if entry.page == page:
                return entry
            found = self._find_by_page_recursive(entry.children, page)
            if found is not None:
                return found
        return None

    def _flatten(self, entries: list[TocEntry], result: list[TocEntry]) -> None:
        for entry in entries:
            result.append(entry)
            self._flatten(entry.children, result)
