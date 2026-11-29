"""Algorithm definitions and process selection helpers."""

from __future__ import annotations

import re
from enum import StrEnum


class AlgorithmType(StrEnum):
    """Supported CPU scheduling algorithms."""

    FCFS = "FCFS"
    SJF = "SJF"
    SRTF = "SRTF"
    PRIORITY_NP = "PRIORITY_NP"
    PRIORITY_P = "PRIORITY_P"
    ROUND_ROBIN = "ROUND_ROBIN"


ALGORITHM_LABELS: dict[AlgorithmType, str] = {
    AlgorithmType.FCFS: "FCFS (Non-Preemptive)",
    AlgorithmType.SJF: "SJF (Non-Preemptive)",
    AlgorithmType.SRTF: "SRTF (Preemptive)",
    AlgorithmType.PRIORITY_NP: "Priority (Non-Preemptive)",
    AlgorithmType.PRIORITY_P: "Priority (Preemptive)",
    AlgorithmType.ROUND_ROBIN: "Round Robin (Preemptive)",
}

ALL_ALGORITHMS: tuple[AlgorithmType, ...] = (
    AlgorithmType.FCFS,
    AlgorithmType.SJF,
    AlgorithmType.SRTF,
    AlgorithmType.PRIORITY_NP,
    AlgorithmType.PRIORITY_P,
    AlgorithmType.ROUND_ROBIN,
)


def is_preemptive(algorithm: AlgorithmType) -> bool:
    """Return True if the scheduling policy can preempt a running process."""
    return algorithm in {
        AlgorithmType.SRTF,
        AlgorithmType.PRIORITY_P,
        AlgorithmType.ROUND_ROBIN,
    }


def uses_priority(algorithm: AlgorithmType) -> bool:
    """Return True if the algorithm considers process priority values."""
    return algorithm in {
        AlgorithmType.PRIORITY_NP,
        AlgorithmType.PRIORITY_P,
    }


def uses_quantum(algorithm: AlgorithmType) -> bool:
    """Return True if the algorithm uses a configurable time quantum."""
    return algorithm == AlgorithmType.ROUND_ROBIN


_PID_CHUNK_RE = re.compile(r"(\d+)")


def pid_sort_key(pid: str) -> tuple[tuple[int, int | str], ...]:
    """Natural sort key so 'P2' sorts before 'P10'."""
    parts = _PID_CHUNK_RE.split(pid.strip())
    key: list[tuple[int, int | str]] = []
    for part in parts:
        if not part:
            continue
        if part.isdigit():
            key.append((0, int(part)))
        else:
            key.append((1, part.lower()))
    return tuple(key)
