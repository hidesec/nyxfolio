from src.core.history import HistoryEntry, NavigationHistory


class TestHistoryEntry:
    def test_create_entry(self) -> None:
        entry = HistoryEntry(page=5, scroll_position=0.3)
        assert entry.page == 5
        assert entry.scroll_position == 0.3


class TestNavigationHistory:
    def test_create_history(self) -> None:
        history = NavigationHistory()
        assert history.can_go_back is False
        assert history.can_go_forward is False
        assert history.current is None

    def test_push(self) -> None:
        history = NavigationHistory()
        history.push(0)
        assert history.current is not None
        assert history.current.page == 0
        assert history.can_go_back is False

    def test_push_multiple(self) -> None:
        history = NavigationHistory()
        history.push(0)
        history.push(1)
        history.push(2)
        assert history.current.page == 2
        assert history.can_go_back is True
        assert history.back_stack_size == 2

    def test_go_back(self) -> None:
        history = NavigationHistory()
        history.push(0)
        history.push(1)
        entry = history.go_back()
        assert entry is not None
        assert entry.page == 0
        assert history.can_go_forward is True

    def test_go_forward(self) -> None:
        history = NavigationHistory()
        history.push(0)
        history.push(1)
        history.go_back()
        entry = history.go_forward()
        assert entry is not None
        assert entry.page == 1

    def test_go_back_empty(self) -> None:
        history = NavigationHistory()
        entry = history.go_back()
        assert entry is None

    def test_go_forward_empty(self) -> None:
        history = NavigationHistory()
        entry = history.go_forward()
        assert entry is None

    def test_push_clears_forward(self) -> None:
        history = NavigationHistory()
        history.push(0)
        history.push(1)
        history.go_back()
        assert history.can_go_forward is True
        history.push(2)
        assert history.can_go_forward is False

    def test_clear(self) -> None:
        history = NavigationHistory()
        history.push(0)
        history.push(1)
        history.clear()
        assert history.can_go_back is False
        assert history.can_go_forward is False
        assert history.current is None

    def test_max_size(self) -> None:
        history = NavigationHistory(max_size=3)
        for i in range(10):
            history.push(i)
        assert history.back_stack_size <= 3
