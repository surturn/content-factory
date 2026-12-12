"""Whisper hears the name as "Sidney"; transcripts must say "Sydney"."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from batch_transcribe import spell


@pytest.mark.parametrize("heard,written", [
    ("Sidney", "Sydney"), ("Sidney,", "Sydney,"), ("Sidney's", "Sydney's"),
    ("Sydney", "Sydney"), ("Sidneyville", "Sidneyville"),
])
def test_the_name_is_spelled_right(heard, written):
    assert spell(heard) == written
