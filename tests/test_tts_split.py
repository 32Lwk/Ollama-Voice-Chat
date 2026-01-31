"""Tests for TTS text splitting."""
from backend.services.tts import split_text_for_tts


def test_split_basic():
    chunks = split_text_for_tts("こんにちは。今日は良い天気ですね。")
    assert len(chunks) == 2
    assert chunks[0] == "こんにちは。"
    assert chunks[1] == "今日は良い天気ですね。"


def test_split_brackets_ignored():
    chunks = split_text_for_tts("これは（例です。テスト）です。")
    assert len(chunks) >= 1
    assert "（例です。テスト）" in "".join(chunks)


def test_split_empty():
    assert split_text_for_tts("") == []
    assert split_text_for_tts("   ") == []
