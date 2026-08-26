from src.core.footnotes import Footnote, FootnoteExtractor


class TestFootnote:
    def test_create_footnote(self) -> None:
        fn = Footnote(id="fn1", href="ch01.html#fn1", content="This is a footnote")
        assert fn.id == "fn1"
        assert fn.content == "This is a footnote"


class TestFootnoteExtractor:
    def test_create_extractor(self) -> None:
        ext = FootnoteExtractor()
        assert len(ext.footnotes) == 0

    def test_extract_epub_footnotes(self) -> None:
        ext = FootnoteExtractor()
        html = '''
        <p>Text with <sup><a href="#fn1">1</a></sup> reference.</p>
        <div epub:type="footnotes">
            <li id="fn1">Footnote content here</li>
        </div>
        '''
        result = ext.extract(html)
        assert len(result) > 0

    def test_extract_inline_footnotes(self) -> None:
        ext = FootnoteExtractor()
        html = '<p>Text <sup><a href="#fn1">1</a></sup> more text</p>'
        result = ext.extract(html)
        assert "fn1" in result

    def test_get_footnote(self) -> None:
        ext = FootnoteExtractor()
        html = '<p>Text <sup><a href="#fn1">1</a></sup></p>'
        ext.extract(html)
        fn = ext.get_footnote("#fn1")
        assert fn is not None

    def test_inject_popup_scripts(self) -> None:
        ext = FootnoteExtractor()
        html = "<html><body><p>Content</p></body></html>"
        result = ext.inject_popup_scripts(html)
        assert "<script>" in result
        assert "footnote-popup" in result
