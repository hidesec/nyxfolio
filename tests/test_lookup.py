from src.core.lookup import LookupPopup, LookupResult, LookupService


class TestLookupResult:
    def test_create_result(self) -> None:
        result = LookupResult(
            word="hello",
            title="Hello",
            summary="A greeting",
            url="https://example.com",
            source="Wikipedia",
        )
        assert result.word == "hello"
        assert result.source == "Wikipedia"


class TestLookupPopup:
    def test_inject_scripts(self) -> None:
        html = "<html><body><p>Content</p></body></html>"
        result = LookupPopup.inject_scripts(html)
        assert "lookup-popup" in result
        assert "document.createElement" in result

    def test_show_result_js(self) -> None:
        result = LookupResult(
            word="test",
            title="Test",
            summary="A test",
            url="https://example.com",
            source="Wikipedia",
        )
        js = LookupPopup.show_result_js(100, 200, result)
        assert "100" in js
        assert "200" in js
        assert "Wikipedia" in js


class TestLookupService:
    def test_create_service(self) -> None:
        service = LookupService()
        assert service._timeout == 5

    def test_lookup_timeout(self) -> None:
        service = LookupService(timeout=1)
        assert service._timeout == 1
