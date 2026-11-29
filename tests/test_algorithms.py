"""Unit tests for all 6 CPU scheduling algorithms and tick-by-tick engine."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.core.algorithms import ALL_ALGORITHMS, AlgorithmType  # noqa: E402
from src.core.engine import compare_all, run_simulation  # noqa: E402
from src.core.models import GanttBlock, Process  # noqa: E402


def _by_pid(result):
    return {r.pid: r for r in result.process_results}


class TestSchedulingAlgorithms(unittest.TestCase):
    def test_fcfs_standard(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=4),
            Process("P2", arrival_time=1, burst_time=3),
            Process("P3", arrival_time=2, burst_time=1),
        ]
        res = run_simulation(procs, AlgorithmType.FCFS)
        m = _by_pid(res)

        self.assertEqual((m["P1"].completion_time, m["P1"].turnaround_time, m["P1"].waiting_time, m["P1"].response_time), (4, 4, 0, 0))
        self.assertEqual((m["P2"].completion_time, m["P2"].turnaround_time, m["P2"].waiting_time, m["P2"].response_time), (7, 6, 3, 3))
        self.assertEqual((m["P3"].completion_time, m["P3"].turnaround_time, m["P3"].waiting_time, m["P3"].response_time), (8, 6, 5, 5))

        self.assertTrue(math.isclose(res.avg_ct, 19 / 3))
        self.assertTrue(math.isclose(res.avg_tat, 16 / 3))
        self.assertTrue(math.isclose(res.avg_wt, 8 / 3))
        self.assertTrue(math.isclose(res.avg_rt, 8 / 3))
        self.assertTrue(math.isclose(res.cpu_utilization, 100.0))
        self.assertEqual(
            res.gantt_blocks,
            [GanttBlock("P1", 0, 4), GanttBlock("P2", 4, 7), GanttBlock("P3", 7, 8)],
        )

    def test_sjf_non_preemptive(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=7),
            Process("P2", arrival_time=2, burst_time=4),
            Process("P3", arrival_time=4, burst_time=1),
            Process("P4", arrival_time=5, burst_time=4),
        ]
        res = run_simulation(procs, AlgorithmType.SJF)
        m = _by_pid(res)

        self.assertEqual(m["P1"].completion_time, 7)
        self.assertEqual(m["P3"].completion_time, 8)
        self.assertEqual(m["P2"].completion_time, 12)
        self.assertEqual(m["P4"].completion_time, 16)

        self.assertTrue(math.isclose(res.avg_ct, 10.75))
        self.assertTrue(math.isclose(res.avg_tat, 8.0))
        self.assertTrue(math.isclose(res.avg_wt, 4.0))
        self.assertTrue(math.isclose(res.avg_rt, 4.0))
        self.assertEqual(
            res.gantt_blocks,
            [
                GanttBlock("P1", 0, 7),
                GanttBlock("P3", 7, 8),
                GanttBlock("P2", 8, 12),
                GanttBlock("P4", 12, 16),
            ],
        )

    def test_srtf_preemptive(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=8),
            Process("P2", arrival_time=1, burst_time=4),
            Process("P3", arrival_time=2, burst_time=9),
            Process("P4", arrival_time=3, burst_time=5),
        ]
        res = run_simulation(procs, AlgorithmType.SRTF)
        m = _by_pid(res)

        self.assertEqual((m["P1"].completion_time, m["P1"].waiting_time, m["P1"].response_time), (17, 9, 0))
        self.assertEqual((m["P2"].completion_time, m["P2"].waiting_time, m["P2"].response_time), (5, 0, 0))
        self.assertEqual((m["P3"].completion_time, m["P3"].waiting_time, m["P3"].response_time), (26, 15, 15))
        self.assertEqual((m["P4"].completion_time, m["P4"].waiting_time, m["P4"].response_time), (10, 2, 2))

        self.assertTrue(math.isclose(res.avg_wt, 6.5))
        self.assertTrue(math.isclose(res.avg_tat, 13.0))
        self.assertEqual(
            res.gantt_blocks,
            [
                GanttBlock("P1", 0, 1),
                GanttBlock("P2", 1, 5),
                GanttBlock("P4", 5, 10),
                GanttBlock("P1", 10, 17),
                GanttBlock("P3", 17, 26),
            ],
        )

    def test_priority_non_preemptive(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=4, priority=2),
            Process("P2", arrival_time=1, burst_time=3, priority=1),
            Process("P3", arrival_time=2, burst_time=1, priority=3),
        ]
        res = run_simulation(procs, AlgorithmType.PRIORITY_NP)
        m = _by_pid(res)

        self.assertEqual((m["P1"].completion_time, m["P1"].waiting_time, m["P1"].response_time), (4, 0, 0))
        self.assertEqual((m["P2"].completion_time, m["P2"].waiting_time, m["P2"].response_time), (7, 3, 3))
        self.assertEqual((m["P3"].completion_time, m["P3"].waiting_time, m["P3"].response_time), (8, 5, 5))
        self.assertEqual(
            res.gantt_blocks,
            [GanttBlock("P1", 0, 4), GanttBlock("P2", 4, 7), GanttBlock("P3", 7, 8)],
        )

    def test_priority_preemptive(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=4, priority=2),
            Process("P2", arrival_time=1, burst_time=3, priority=1),
            Process("P3", arrival_time=2, burst_time=1, priority=3),
        ]
        res = run_simulation(procs, AlgorithmType.PRIORITY_P)
        m = _by_pid(res)

        self.assertEqual((m["P1"].completion_time, m["P1"].turnaround_time, m["P1"].waiting_time, m["P1"].response_time), (7, 7, 3, 0))
        self.assertEqual((m["P2"].completion_time, m["P2"].turnaround_time, m["P2"].waiting_time, m["P2"].response_time), (4, 3, 0, 0))
        self.assertEqual((m["P3"].completion_time, m["P3"].turnaround_time, m["P3"].waiting_time, m["P3"].response_time), (8, 6, 5, 5))
        self.assertEqual(
            res.gantt_blocks,
            [
                GanttBlock("P1", 0, 1),
                GanttBlock("P2", 1, 4),
                GanttBlock("P1", 4, 7),
                GanttBlock("P3", 7, 8),
            ],
        )

    def test_round_robin_quantum_2(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=5, priority=2),
            Process("P2", arrival_time=1, burst_time=4, priority=1),
            Process("P3", arrival_time=2, burst_time=2, priority=3),
            Process("P4", arrival_time=4, burst_time=6, priority=2),
        ]
        res = run_simulation(procs, AlgorithmType.ROUND_ROBIN, time_quantum=2)
        m = _by_pid(res)

        self.assertEqual((m["P1"].completion_time, m["P1"].turnaround_time, m["P1"].waiting_time, m["P1"].response_time), (13, 13, 8, 0))
        self.assertEqual((m["P2"].completion_time, m["P2"].turnaround_time, m["P2"].waiting_time, m["P2"].response_time), (12, 11, 7, 1))
        self.assertEqual((m["P3"].completion_time, m["P3"].turnaround_time, m["P3"].waiting_time, m["P3"].response_time), (6, 4, 2, 2))
        self.assertEqual((m["P4"].completion_time, m["P4"].turnaround_time, m["P4"].waiting_time, m["P4"].response_time), (17, 13, 7, 4))

        self.assertTrue(math.isclose(res.avg_ct, 12.0))
        self.assertTrue(math.isclose(res.avg_tat, 10.25))
        self.assertTrue(math.isclose(res.avg_wt, 6.0))
        self.assertTrue(math.isclose(res.avg_rt, 1.75))
        self.assertTrue(math.isclose(res.cpu_utilization, 100.0))
        self.assertEqual(
            res.gantt_blocks,
            [
                GanttBlock("P1", 0, 2),
                GanttBlock("P2", 2, 4),
                GanttBlock("P3", 4, 6),
                GanttBlock("P1", 6, 8),
                GanttBlock("P4", 8, 10),
                GanttBlock("P2", 10, 12),
                GanttBlock("P1", 12, 13),
                GanttBlock("P4", 13, 17),
            ],
        )

    def test_idle_gaps_across_all_algorithms(self) -> None:
        procs = [
            Process("P1", arrival_time=2, burst_time=3, priority=2),
            Process("P2", arrival_time=8, burst_time=2, priority=1),
        ]
        results = compare_all(procs, time_quantum=2)
        for algo in ALL_ALGORITHMS:
            res = results[algo]
            self.assertEqual(res.total_time, 10)
            self.assertEqual(res.busy_ticks, 5)
            self.assertTrue(math.isclose(res.cpu_utilization, 50.0))
            self.assertEqual(
                res.gantt_blocks,
                [
                    GanttBlock(None, 0, 2),
                    GanttBlock("P1", 2, 5),
                    GanttBlock(None, 5, 8),
                    GanttBlock("P2", 8, 10),
                ],
            )
            m = _by_pid(res)
            self.assertEqual((m["P1"].completion_time, m["P1"].waiting_time, m["P1"].response_time), (5, 0, 0))
            self.assertEqual((m["P2"].completion_time, m["P2"].waiting_time, m["P2"].response_time), (10, 0, 0))

    def test_tie_breaking_natural_pid_and_arrival(self) -> None:
        procs = [
            Process("P10", arrival_time=0, burst_time=2, priority=1),
            Process("P2", arrival_time=0, burst_time=2, priority=1),
            Process("P1", arrival_time=1, burst_time=2, priority=1),
        ]
        for algo in ALL_ALGORITHMS:
            res = run_simulation(procs, algo, time_quantum=2)
            # Both P2 and P10 arrive at t=0 with identical burst & priority -> P2 must precede P10
            self.assertEqual(res.gantt_blocks[0].pid, "P2")
            self.assertEqual(res.gantt_blocks[1].pid, "P10")

    def test_tick_snapshots_consistency(self) -> None:
        procs = [
            Process("P1", arrival_time=1, burst_time=2, priority=1),
            Process("P2", arrival_time=1, burst_time=1, priority=2),
        ]
        res = run_simulation(procs, AlgorithmType.FCFS)
        self.assertEqual(len(res.snapshots), 4)

        # Tick 1: [0, 1) is IDLE, no arrivals yet, avg metrics None except cpu_util=0.0
        s0 = res.snapshots[0]
        self.assertEqual(s0.time, 1)
        self.assertIsNone(s0.running_pid)
        self.assertEqual(s0.arrived_now, [])
        self.assertIsNone(s0.avg_ct)
        self.assertIsNone(s0.avg_rt)
        self.assertTrue(math.isclose(s0.cpu_utilization, 0.0))

        # Tick 2: [1, 2) P1 and P2 arrive, P1 runs (remaining 1), P2 waits in ready queue
        s1 = res.snapshots[1]
        self.assertEqual(s1.time, 2)
        self.assertEqual(s1.running_pid, "P1")
        self.assertEqual(s1.running_remaining, 1)
        self.assertEqual(s1.arrived_now, ["P1", "P2"])
        self.assertEqual(s1.ready_queue, ["P2"])
        self.assertIsNone(s1.avg_ct)
        self.assertTrue(math.isclose(s1.avg_rt, 0.0))
        self.assertTrue(math.isclose(s1.cpu_utilization, 50.0))

        # Final tick matches SimulationResult summary
        last = res.snapshots[-1]
        self.assertEqual(last.time, res.total_time)
        self.assertTrue(math.isclose(last.avg_ct, res.avg_ct))
        self.assertTrue(math.isclose(last.avg_tat, res.avg_tat))
        self.assertTrue(math.isclose(last.avg_wt, res.avg_wt))
        self.assertTrue(math.isclose(last.avg_rt, res.avg_rt))
        self.assertTrue(math.isclose(last.cpu_utilization, res.cpu_utilization))

    def test_compare_all_does_not_mutate_inputs(self) -> None:
        procs = [
            Process("P1", arrival_time=0, burst_time=5, priority=2),
            Process("P2", arrival_time=2, burst_time=3, priority=1),
        ]
        snapshot_before = [(p.pid, p.arrival_time, p.burst_time, p.priority) for p in procs]
        results = compare_all(procs, time_quantum=2)
        self.assertEqual(len(results), 6)
        snapshot_after = [(p.pid, p.arrival_time, p.burst_time, p.priority) for p in procs]
        self.assertEqual(snapshot_before, snapshot_after)


if __name__ == "__main__":
    unittest.main()
