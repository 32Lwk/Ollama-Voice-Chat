"""Tests for config."""
import os

import pytest


def test_end_phrases_default():
    from backend.config import END_PHRASES
    assert "バイバイ" in END_PHRASES
    assert "終了" in END_PHRASES


def test_target_sample_rate():
    from backend.config import TARGET_SAMPLE_RATE
    assert TARGET_SAMPLE_RATE == 16000


def test_max_audio_bytes():
    from backend.config import MAX_AUDIO_BYTES
    assert MAX_AUDIO_BYTES > 0
