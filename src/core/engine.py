"""Tick-by-tick CPU scheduling simulation engine."""

from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass

from .algorithms import (
    ALGORITHM_LABELS,
    ALL_ALGORITHMS,
    AlgorithmType,
    pid_sort_key,
)
from .models import (
    GanttBlock,
    Process,
    ProcessResult,
    SimulationResult,
    TickSnapshot,
)


@dataclass(slots=True)
class _RuntimeProcess:
    """Mutable per-process state internal to a single simulation run."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    remaining_time: int
    first_start_time: int | None = None
    completion_time: int | None = None

    @property
    def sort_tiebreak(self) -> tuple[int, tuple[tuple[int, int | str], ...]]:
        return (self.arrival_time, pid_sort_key(self.pid))


def _append_gantt_tick(blocks: list[GanttBlock], pid: str | None, tick_start: int) -> None:
    """Append a 1-tick execution slice, merging with the previous block if contiguous."""
    tick_end = tick_start + 1
    if blocks and blocks[-1].pid == pid and blocks[-1].end == tick_start:
        blocks[-1] = GanttBlock(pid=pid, start=blocks[-1].start, end=tick_end)
    else:
        blocks.append(GanttBlock(pid=pid, start=tick_start, end=tick_end))


def _sort_ready_queue(
    ready: list[_RuntimeProcess],
    algorithm: AlgorithmType,
) -> list[_RuntimeProcess]:
    """Order ready processes according to the non-RR algorithm's selection policy."""
    if algorithm == AlgorithmType.FCFS:
        return sorted(ready, key=lambda p: p.sort_tiebreak)
    if algorithm == AlgorithmType.SJF:
        return sorted(ready, key=lambda p: (p.burst_time, *p.sort_tiebreak))
    if algorithm == AlgorithmType.SRTF:
        return sorted(ready, key=lambda p: (p.remaining_time, *p.sort_tiebreak))
    if algorithm in {AlgorithmType.PRIORITY_NP, AlgorithmType.PRIORITY_P}:
        return sorted(ready, key=lambda p: (p.priority, *p.sort_tiebreak))
    return ready


def run_simulation(
    processes: list[Process],
    algorithm: AlgorithmType,
    time_quantum: int = 2,
) -> SimulationResult:
    """Pre-compute a complete tick-by-tick simulation for the given algorithm.

    Deep-copies input processes so caller state is never mutated.
    """
    if not processes:
        raise ValueError("At least one process is required to run a simulation.")
    if algorithm == AlgorithmType.ROUND_ROBIN and time_quantum < 1:
        raise ValueError("Time quantum must be >= 1 for Round Robin.")

    copied_inputs = deepcopy(processes)
    seen_pids: set[str] = set()
    runtime_procs: list[_RuntimeProcess] = []
    runtime_by_pid: dict[str, _RuntimeProcess] = {}
    for proc in copied_inputs:
        if proc.pid in seen_pids:
            raise ValueError(f"Duplicate PID '{proc.pid}' is not allowed.")
        seen_pids.add(proc.pid)
        rt_proc = _RuntimeProcess(
            pid=proc.pid,
            arrival_time=proc.arrival_time,
            burst_time=proc.burst_time,
            priority=proc.priority,
            remaining_time=proc.burst_time,
        )
        runtime_procs.append(rt_proc)
        runtime_by_pid[proc.pid] = rt_proc

    runtime_procs.sort(key=lambda p: p.sort_tiebreak)

    total_processes = len(runtime_procs)
    arrivals_by_tick: dict[int, list[_RuntimeProcess]] = {}
    for proc in runtime_procs:
        arrivals_by_tick.setdefault(proc.arrival_time, []).append(proc)

    rr_queue: deque[_RuntimeProcess] = deque()
    ready_pool: list[_RuntimeProcess] = []
    current: _RuntimeProcess | None = None
    slice_used = 0
    completed_count = 0
    completed_list: list[_RuntimeProcess] = []
    started_list: list[_RuntimeProcess] = []

    gantt_blocks: list[GanttBlock] = []
    snapshots: list[TickSnapshot] = []
    busy_ticks = 0
    t = 0

    while completed_count < total_processes:
        arrivals = arrivals_by_tick.get(t, [])
        arrived_now = [p.pid for p in arrivals]

        if algorithm == AlgorithmType.ROUND_ROBIN:
            # New arrivals enter the FIFO queue before a quantum-expired process yields.
            for proc in arrivals:
                rr_queue.append(proc)

            if current is not None and slice_used >= time_quantum:
                rr_queue.append(current)
                current = None
                slice_used = 0

            if current is None and rr_queue:
                current = rr_queue.popleft()
                slice_used = 0

            waiting_pids = [p.pid for p in rr_queue]
        else:
            ready_pool.extend(arrivals)

            if algorithm in {AlgorithmType.SRTF, AlgorithmType.PRIORITY_P}:
                if current is not None:
                    ready_pool.append(current)
                    current = None

            ordered = _sort_ready_queue(ready_pool, algorithm)
            if current is None and ordered:
                current = ordered[0]
                ready_pool = ordered[1:]
            else:
                ready_pool = ordered

            waiting_pids = [p.pid for p in ready_pool]

        # Execute the 1-tick interval [t, t + 1)
        if current is not None:
            if current.first_start_time is None:
                current.first_start_time = t
                started_list.append(current)
            current.remaining_time -= 1
            slice_used += 1
            busy_ticks += 1

            running_pid: str | None = current.pid
            running_remaining = current.remaining_time
            _append_gantt_tick(gantt_blocks, current.pid, t)

            if current.remaining_time == 0:
                current.completion_time = t + 1
                completed_count += 1
                completed_list.append(current)
                current = None
                slice_used = 0
        else:
            running_pid = None
            running_remaining = 0
            _append_gantt_tick(gantt_blocks, None, t)

        next_time = t + 1

        if completed_list:
            n_done = len(completed_list)
            avg_ct: float | None = sum(p.completion_time for p in completed_list if p.completion_time is not None) / n_done
            avg_tat: float | None = sum(
                (p.completion_time - p.arrival_time) for p in completed_list if p.completion_time is not None
            ) / n_done
            avg_wt: float | None = sum(
                (p.completion_time - p.arrival_time - p.burst_time)
                for p in completed_list
                if p.completion_time is not None
            ) / n_done
        else:
            avg_ct = None
            avg_tat = None
            avg_wt = None

        if started_list:
            avg_rt: float | None = sum(
                (p.first_start_time - p.arrival_time) for p in started_list if p.first_start_time is not None
            ) / len(started_list)
        else:
            avg_rt = None

        cpu_util = (busy_ticks / next_time) * 100.0

        snapshots.append(
            TickSnapshot(
                time=next_time,
                running_pid=running_pid,
                running_remaining=running_remaining,
                ready_queue=waiting_pids,
                arrived_now=arrived_now,
                gantt_blocks=list(gantt_blocks),
                avg_ct=avg_ct,
                avg_tat=avg_tat,
                avg_wt=avg_wt,
                avg_rt=avg_rt,
                cpu_utilization=cpu_util,
                completed_pids=[p.pid for p in completed_list],
            )
        )

        t = next_time

    process_results: list[ProcessResult] = []
    for orig in copied_inputs:
        proc = runtime_by_pid[orig.pid]
        assert proc.first_start_time is not None
        assert proc.completion_time is not None
        tat = proc.completion_time - proc.arrival_time
        wt = tat - proc.burst_time
        rt = proc.first_start_time - proc.arrival_time
        process_results.append(
            ProcessResult(
                pid=proc.pid,
                arrival_time=proc.arrival_time,
                burst_time=proc.burst_time,
                priority=proc.priority,
                first_start_time=proc.first_start_time,
                completion_time=proc.completion_time,
                turnaround_time=tat,
                waiting_time=wt,
                response_time=rt,
            )
        )

    total_time = t
    final_avg_ct = sum(r.completion_time for r in process_results) / total_processes
    final_avg_tat = sum(r.turnaround_time for r in process_results) / total_processes
    final_avg_wt = sum(r.waiting_time for r in process_results) / total_processes
    final_avg_rt = sum(r.response_time for r in process_results) / total_processes
    final_cpu_util = (busy_ticks / total_time) * 100.0 if total_time > 0 else 0.0

    return SimulationResult(
        algorithm=ALGORITHM_LABELS[algorithm],
        time_quantum=time_quantum if algorithm == AlgorithmType.ROUND_ROBIN else None,
        process_results=process_results,
        gantt_blocks=gantt_blocks,
        snapshots=snapshots,
        total_time=total_time,
        busy_ticks=busy_ticks,
        avg_ct=final_avg_ct,
        avg_tat=final_avg_tat,
        avg_wt=final_avg_wt,
        avg_rt=final_avg_rt,
        cpu_utilization=final_cpu_util,
    )


def compare_all(
    processes: list[Process],
    time_quantum: int = 2,
) -> dict[AlgorithmType, SimulationResult]:
    """Run all 6 scheduling algorithms on deep-copied inputs and return results."""
    results: dict[AlgorithmType, SimulationResult] = {}
    for algo in ALL_ALGORITHMS:
        results[algo] = run_simulation(deepcopy(processes), algo, time_quantum=time_quantum)
    return results
