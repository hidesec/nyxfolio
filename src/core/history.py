from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class HistoryEntry:
    page: int
    scroll_position: float = 0.0


class NavigationHistory:
    def __init__(self, max_size: int = 100) -> None:
        self._max_size = max_size
        self._back_stack: list[HistoryEntry] = []
        self._forward_stack: list[HistoryEntry] = []
        self._current: Optional[HistoryEntry] = None

    @property
    def can_go_back(self) -> bool:
        return len(self._back_stack) > 0

    @property
    def can_go_forward(self) -> bool:
        return len(self._forward_stack) > 0

    @property
    def current(self) -> Optional[HistoryEntry]:
        return self._current

    @property
    def back_stack_size(self) -> int:
        return len(self._back_stack)

    @property
    def forward_stack_size(self) -> int:
        return len(self._forward_stack)

    def push(self, page: int, scroll_position: float = 0.0) -> None:
        entry = HistoryEntry(page=page, scroll_position=scroll_position)
        if self._current is not None:
            self._back_stack.append(self._current)
            if len(self._back_stack) > self._max_size:
                self._back_stack.pop(0)
        self._current = entry
        self._forward_stack.clear()

    def go_back(self) -> Optional[HistoryEntry]:
        if not self._back_stack:
            return None
        if self._current is not None:
            self._forward_stack.append(self._current)
        self._current = self._back_stack.pop()
        return self._current

    def go_forward(self) -> Optional[HistoryEntry]:
        if not self._forward_stack:
            return None
        if self._current is not None:
            self._back_stack.append(self._current)
        self._current = self._forward_stack.pop()
        return self._current

    def clear(self) -> None:
        self._back_stack.clear()
        self._forward_stack.clear()
        self._current = None

    def get_back_entries(self) -> list[HistoryEntry]:
        return list(reversed(self._back_stack))

    def get_forward_entries(self) -> list[HistoryEntry]:
        return list(self._forward_stack)
