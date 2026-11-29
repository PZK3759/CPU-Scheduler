"""Shared process color spectrum derived from DESIGN.md."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.algorithms import pid_sort_key


@dataclass(frozen=True, slots=True)
class ProcessColor:
    hex_code: str
    name: str


PROCESS_PALETTE: tuple[ProcessColor, ...] = (
    ProcessColor("#0E5224", "Forest Green"),
    ProcessColor("#2E7D6B", "Teal Green"),
    ProcessColor("#3B6E8C", "Steel Blue"),
    ProcessColor("#B87D2E", "Amber Ochre"),
    ProcessColor("#635985", "Purple Slate"),
    ProcessColor("#9C4256", "Crimson Rose"),
    ProcessColor("#2D6A4F", "Pine Green"),
    ProcessColor("#7C5C38", "Bronze"),
)

IDLE_STYLE = {
    "fill": "#E4EAE6",
    "border": "#D5DFD8",
    "text": "#57685D",
}


def color_for_index(index: int) -> ProcessColor:
    """Return a deterministic palette entry for a zero-based process index."""
    return PROCESS_PALETTE[index % len(PROCESS_PALETTE)]


def color_for_pid(pid: str, ordered_pids: list[str] | None = None) -> ProcessColor:
    """Map a PID to a consistent color from the DESIGN.md spectrum."""
    if ordered_pids and pid in ordered_pids:
        return color_for_index(ordered_pids.index(pid))

    # Extract trailing digits if present (e.g. P1 -> index 0), otherwise hash stably.
    digits = "".join(ch for ch in pid if ch.isdigit())
    if digits:
        idx = max(0, int(digits) - 1)
        return color_for_index(idx)

    stable_hash = sum(ord(ch) for ch in pid) + len(pid_sort_key(pid))
    return color_for_index(stable_hash)
