"""Data models for the CPU scheduling simulation engine."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Process:
    """Represents an input process for CPU scheduling."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 1

    def __post_init__(self) -> None:
        self.pid = self.pid.strip()
        if not self.pid:
            raise ValueError("Process PID must not be empty.")
        if self.arrival_time < 0:
            raise ValueError(f"Arrival time for {self.pid} must be >= 0.")
        if self.burst_time < 1:
            raise ValueError(f"Burst time for {self.pid} must be >= 1.")


@dataclass(frozen=True, slots=True)
class GanttBlock:
    """A contiguous execution interval on the CPU timeline.

    ``pid`` is ``None`` when the CPU is IDLE during ``[start, end)``.
    """

    pid: str | None
    start: int
    end: int

    @property
    def duration(self) -> int:
        return self.end - self.start

    @property
    def is_idle(self) -> bool:
        return self.pid is None


@dataclass(frozen=True, slots=True)
class TickSnapshot:
    """Immutable state captured after executing the tick ``[time - 1, time)``."""

    time: int
    running_pid: str | None
    running_remaining: int
    ready_queue: list[str]
    arrived_now: list[str]
    gantt_blocks: list[GanttBlock]
    avg_ct: float | None
    avg_tat: float | None
    avg_wt: float | None
    avg_rt: float | None
    cpu_utilization: float
    completed_pids: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ProcessResult:
    """Final scheduling metrics computed for a single process."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    first_start_time: int
    completion_time: int
    turnaround_time: int
    waiting_time: int
    response_time: int


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Complete output of a single scheduling algorithm run."""

    algorithm: str
    time_quantum: int | None
    process_results: list[ProcessResult]
    gantt_blocks: list[GanttBlock]
    snapshots: list[TickSnapshot]
    total_time: int
    busy_ticks: int
    avg_ct: float
    avg_tat: float
    avg_wt: float
    avg_rt: float
    cpu_utilization: float
