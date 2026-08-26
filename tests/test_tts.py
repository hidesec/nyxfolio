from src.core.tts import TTSEngine, TTSState


class TestTTSEngine:
    def test_create_engine(self) -> None:
        engine = TTSEngine()
        assert engine.state == TTSState.IDLE

    def test_rate_limits(self) -> None:
        engine = TTSEngine()
        engine.rate = 50
        assert engine.rate == 80
        engine.rate = 500
        assert engine.rate == 400
        engine.rate = 200
        assert engine.rate == 200

    def test_stop(self) -> None:
        engine = TTSEngine()
        engine.stop()
        assert engine.state == TTSState.IDLE

    def test_clean_text(self) -> None:
        engine = TTSEngine()
        result = engine._clean_text("<p>Hello <b>World</b></p>")
        assert "<p>" not in result
        assert "Hello" in result
        assert "World" in result

    def test_clean_text_empty(self) -> None:
        engine = TTSEngine()
        result = engine._clean_text("")
        assert result == ""
