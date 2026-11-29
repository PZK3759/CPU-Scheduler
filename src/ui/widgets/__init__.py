"""Reusable UI widgets for the CPU scheduling simulator."""

from .gantt_widget import GanttWidget
from .kpi_card import KpiCard
from .palette import IDLE_STYLE, ProcessColor, color_for_pid

__all__ = [
    "GanttWidget",
    "IDLE_STYLE",
    "KpiCard",
    "ProcessColor",
    "color_for_pid",
]
