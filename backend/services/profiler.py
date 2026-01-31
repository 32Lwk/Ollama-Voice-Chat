"""Profiling for STT, TTS, LLM to identify bottlenecks."""
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProfileStats:
    stt_times: list[float] = field(default_factory=list)
    llm_first_chunk_times: list[float] = field(default_factory=list)
    llm_total_times: list[float] = field(default_factory=list)
    tts_times: list[float] = field(default_factory=list)
    tts_chunk_counts: list[int] = field(default_factory=list)

    def add_stt(self, elapsed: float) -> None:
        self.stt_times.append(elapsed)

    def add_llm(self, first_chunk: float, total: float) -> None:
        self.llm_first_chunk_times.append(first_chunk)
        self.llm_total_times.append(total)

    def add_tts(self, elapsed: float, chunk_count: int) -> None:
        self.tts_times.append(elapsed)
        self.tts_chunk_counts.append(chunk_count)

    def to_dict(self) -> dict:
        def avg(lst: list[float]) -> float:
            return sum(lst) / len(lst) if lst else 0

        return {
            "stt": {"avg_ms": avg(self.stt_times) * 1000, "count": len(self.stt_times)},
            "llm": {
                "first_chunk_avg_ms": avg(self.llm_first_chunk_times) * 1000,
                "total_avg_ms": avg(self.llm_total_times) * 1000,
                "count": len(self.llm_total_times),
            },
            "tts": {
                "avg_ms": avg(self.tts_times) * 1000,
                "avg_chunks": avg(self.tts_chunk_counts) if self.tts_chunk_counts else 0,
                "count": len(self.tts_times),
            },
        }


_global_stats = ProfileStats()


@contextmanager
def profile_stt():
    start = time.perf_counter()
    try:
        yield
    finally:
        _global_stats.add_stt(time.perf_counter() - start)


@contextmanager
def profile_llm():
    start = time.perf_counter()
    first_chunk: Optional[float] = None

    def record_first_chunk():
        nonlocal first_chunk
        if first_chunk is None:
            first_chunk = time.perf_counter() - start

    try:
        yield record_first_chunk
    finally:
        total = time.perf_counter() - start
        _global_stats.add_llm(first_chunk or total, total)


@contextmanager
def profile_tts(chunk_count: int = 0):
    start = time.perf_counter()
    count = [chunk_count]  # mutable

    def add_chunk():
        count[0] += 1

    try:
        yield add_chunk
    finally:
        _global_stats.add_tts(time.perf_counter() - start, count[0])


def get_stats() -> dict:
    return _global_stats.to_dict()


def reset_stats() -> None:
    global _global_stats
    _global_stats = ProfileStats()
