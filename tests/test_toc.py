from src.core.toc import TocEntry, TocModel


class TestTocEntry:
    def test_create_entry(self) -> None:
        entry = TocEntry(title="Chapter 1", href="ch01.html")
        assert entry.title == "Chapter 1"
        assert entry.href == "ch01.html"
        assert entry.children == []

    def test_entry_with_children(self) -> None:
        child = TocEntry(title="Section 1.1", href="ch01.html#s1")
        parent = TocEntry(title="Chapter 1", href="ch01.html", children=[child])
        assert len(parent.children) == 1
        assert parent.children[0].title == "Section 1.1"

    def test_entry_to_dict(self) -> None:
        entry = TocEntry(title="Chapter 1", href="ch01.html")
        data = entry.to_dict()
        assert data["title"] == "Chapter 1"
        assert data["href"] == "ch01.html"
        assert "children" in data

    def test_entry_from_dict(self) -> None:
        data = {
            "title": "Chapter 1",
            "href": "ch01.html",
            "page": 5,
            "children": [
                {"title": "Section 1.1", "href": "ch01.html#s1", "children": []}
            ],
        }
        entry = TocEntry.from_dict(data)
        assert entry.title == "Chapter 1"
        assert entry.page == 5
        assert len(entry.children) == 1


class TestTocModel:
    def test_create_model(self) -> None:
        model = TocModel()
        assert len(model.entries) == 0

    def test_set_entries(self) -> None:
        model = TocModel()
        entries = [
            TocEntry(title="Chapter 1", href="ch01.html"),
            TocEntry(title="Chapter 2", href="ch02.html"),
        ]
        model.set_entries(entries)
        assert len(model.entries) == 2

    def test_find_by_href(self) -> None:
        model = TocModel()
        entries = [
            TocEntry(title="Chapter 1", href="ch01.html"),
            TocEntry(title="Chapter 2", href="ch02.html"),
        ]
        model.set_entries(entries)
        found = model.find_by_href("ch01.html")
        assert found is not None
        assert found.title == "Chapter 1"
        not_found = model.find_by_href("ch99.html")
        assert not_found is None

    def test_find_by_page(self) -> None:
        model = TocModel()
        entries = [
            TocEntry(title="Chapter 1", href="ch01.html", page=0),
            TocEntry(title="Chapter 2", href="ch02.html", page=5),
        ]
        model.set_entries(entries)
        found = model.find_by_page(5)
        assert found is not None
        assert found.title == "Chapter 2"

    def test_flat_list(self) -> None:
        model = TocModel()
        child = TocEntry(title="Section 1.1", href="ch01.html#s1")
        parent = TocEntry(title="Chapter 1", href="ch01.html", children=[child])
        model.set_entries([parent])
        flat = model.get_flat_list()
        assert len(flat) == 2
        assert flat[0].title == "Chapter 1"
        assert flat[1].title == "Section 1.1"

    def test_find_nested(self) -> None:
        model = TocModel()
        grandchild = TocEntry(title="Section 1.1.1", href="ch01.html#s1_1")
        child = TocEntry(
            title="Section 1.1", href="ch01.html#s1", children=[grandchild]
        )
        parent = TocEntry(title="Chapter 1", href="ch01.html", children=[child])
        model.set_entries([parent])
        found = model.find_by_href("ch01.html#s1_1")
        assert found is not None
        assert found.title == "Section 1.1.1"
