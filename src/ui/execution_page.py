"""Page 2: Real-time QTimer-driven simulation playback."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.core.algorithms import ALGORITHM_LABELS, AlgorithmType
from src.core.models import SimulationResult, TickSnapshot
from src.ui.widgets import GanttWidget, KpiCard
from src.ui.widgets.palette import IDLE_STYLE, color_for_pid


SPEED_OPTIONS: tuple[tuple[str, int], ...] = (
    ("1x", 1000),
    ("1.5x", 667),
    ("2x", 500),
)

_PRIORITY_LABELS: frozenset[str] = frozenset({
    ALGORITHM_LABELS[AlgorithmType.PRIORITY_NP],
    ALGORITHM_LABELS[AlgorithmType.PRIORITY_P],
})

_QUEUE_ORDER_SUBTITLE: dict[str, str] = {
    ALGORITHM_LABELS[AlgorithmType.FCFS]: "READY QUEUE (FIFO ORDER)",
    ALGORITHM_LABELS[AlgorithmType.ROUND_ROBIN]: "READY QUEUE (FIFO ORDER)",
    ALGORITHM_LABELS[AlgorithmType.SJF]: "READY QUEUE (SJF ORDER)",
    ALGORITHM_LABELS[AlgorithmType.SRTF]: "READY QUEUE (SRTF ORDER)",
    ALGORITHM_LABELS[AlgorithmType.PRIORITY_NP]: "READY QUEUE (PRIORITY ORDER)",
    ALGORITHM_LABELS[AlgorithmType.PRIORITY_P]: "READY QUEUE (PRIORITY ORDER)",
}


@dataclass(frozen=True, slots=True)
class _LogEvent:
    snapshot_index: int
    message: str
    tag: str


@dataclass(frozen=True, slots=True)
class _TickMeta:
    remaining_by_pid: dict[str, int]
    alloc_start: int
    context_switches: int
    events: list[_LogEvent]


class _FlowLayout(QLayout):
    """Compact wrapping layout so process chips never clip horizontally."""

    def __init__(self, parent: QWidget | None = None, h_spacing: int = 6, v_spacing: int = 6) -> None:
        super().__init__(parent)
        self._items: list = []
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing

    def addItem(self, item) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self) -> Qt.Orientation:  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        left, top, right, bottom = self.getContentsMargins()
        effective = rect.adjusted(left, top, -right, -bottom)
        x = effective.x()
        y = effective.y()
        line_height = 0

        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + self._h_spacing
            if next_x - self._h_spacing > effective.right() and line_height > 0:
                x = effective.x()
                y += line_height + self._v_spacing
                next_x = x + hint.width() + self._h_spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())

        return y + line_height - rect.y() + bottom


class ExecutionPage(QWidget):
    """Real-time tick-by-tick simulation playback screen."""

    simulation_finished = Signal(object)  # emits SimulationResult

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._result: SimulationResult | None = None
        self._ordered_pids: list[str] = []
        self._burst_by_pid: dict[str, int] = {}
        self._arrival_by_pid: dict[str, int] = {}
        self._priority_by_pid: dict[str, int] = {}
        self._show_priority = False
        self._tick_meta: list[_TickMeta] = []
        self._tick_index = 0
        self._is_paused = False
        self._interval_ms = 1000

        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._advance_tick)

        self._finish_timer = QTimer(self)
        self._finish_timer.setSingleShot(True)
        self._finish_timer.timeout.connect(self._emit_finished)

        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(14)

        # --- Top Playback Control Bar ---
        ctrl_bar = QFrame()
        ctrl_bar.setObjectName("ControlBar")
        ctrl_layout = QHBoxLayout(ctrl_bar)
        ctrl_layout.setContentsMargins(14, 10, 14, 10)
        ctrl_layout.setSpacing(10)

        self._algo_badge = QLabel("Round Robin · Q=2")
        self._algo_badge.setObjectName("GreenPill")
        ctrl_layout.addWidget(self._algo_badge)

        self._clock_label = QLabel("Clock: t = 00 ticks")
        self._clock_label.setObjectName("ClockReadout")
        ctrl_layout.addWidget(self._clock_label)

        self._state_badge = QLabel("STATE: RUNNING")
        self._state_badge.setObjectName("NeutralPill")
        ctrl_layout.addWidget(self._state_badge)

        ctrl_layout.addStretch()

        # Segmented Speed Buttons (1x / 1.5x / 2x)
        seg_track = QFrame()
        seg_track.setObjectName("SegmentedTrack")
        seg_layout = QHBoxLayout(seg_track)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)

        self._speed_group = QButtonGroup(self)
        self._speed_group.setExclusive(True)
        for idx, (label, ms) in enumerate(SPEED_OPTIONS):
            btn = QPushButton(label)
            btn.setObjectName("SegmentButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if idx == 0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _checked=False, interval=ms: self._set_speed(interval))
            self._speed_group.addButton(btn)
            seg_layout.addWidget(btn)
        ctrl_layout.addWidget(seg_track)

        self._pause_btn = QPushButton("Pause")
        self._pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pause_btn.setMinimumWidth(88)
        self._pause_btn.clicked.connect(self._toggle_pause)
        ctrl_layout.addWidget(self._pause_btn)

        self._step_btn = QPushButton("Step (+1)")
        self._step_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._step_btn.setToolTip("Advance simulation by 1 tick")
        self._step_btn.clicked.connect(self._step_once)
        ctrl_layout.addWidget(self._step_btn)

        self._skip_btn = QPushButton("Skip to Results ▸▸")
        self._skip_btn.setObjectName("PrimaryButton")
        self._skip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._skip_btn.clicked.connect(self._skip_to_results)
        ctrl_layout.addWidget(self._skip_btn)

        root.addWidget(ctrl_bar)

        # --- Middle Tier: 3 Live Status Cards ---
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)

        # Card 1: Currently Running on CPU
        cpu_card = QFrame()
        cpu_card.setObjectName("Card")
        cpu_card.setFixedHeight(184)
        cpu_layout = QVBoxLayout(cpu_card)
        cpu_layout.setContentsMargins(16, 12, 16, 12)
        cpu_layout.setSpacing(8)

        cpu_head = QHBoxLayout()
        cpu_title = QLabel("CURRENTLY RUNNING ON CPU")
        cpu_title.setObjectName("KpiTitle")
        self._cpu_core_pill = QLabel("Core #0")
        self._cpu_core_pill.setObjectName("GreenPill")
        cpu_head.addWidget(cpu_title)
        cpu_head.addStretch()
        cpu_head.addWidget(self._cpu_core_pill)
        cpu_layout.addLayout(cpu_head)

        cpu_body = QHBoxLayout()
        cpu_body.setSpacing(14)
        self._running_badge = QLabel("IDLE")
        self._running_badge.setFixedSize(64, 58)
        self._running_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cpu_body.addWidget(self._running_badge)

        cpu_info_col = QVBoxLayout()
        cpu_info_col.setSpacing(5)

        row_rem = QHBoxLayout()
        row_rem.setSpacing(6)
        lbl_rem_key = QLabel("Remaining Burst:")
        lbl_rem_key.setObjectName("MonoMuted")
        self._running_rem_val = QLabel("—")
        self._running_rem_val.setObjectName("MonoText")
        self._running_rem_val.setStyleSheet("font-weight: 700;")
        row_rem.addWidget(lbl_rem_key)
        row_rem.addStretch()
        row_rem.addWidget(self._running_rem_val)
        cpu_info_col.addLayout(row_rem)

        row_sub = QHBoxLayout()
        row_sub.setSpacing(6)
        self._running_sub_key = QLabel("Slice Execution:")
        self._running_sub_key.setObjectName("MonoMuted")
        self._running_sub_val = QLabel("—")
        self._running_sub_val.setObjectName("MonoText")
        self._running_sub_val.setStyleSheet("font-weight: 600;")
        row_sub.addWidget(self._running_sub_key)
        row_sub.addStretch()
        row_sub.addWidget(self._running_sub_val)
        cpu_info_col.addLayout(row_sub)

        self._cpu_progress = QProgressBar()
        self._cpu_progress.setTextVisible(False)
        self._cpu_progress.setFixedHeight(6)
        self._cpu_progress.setRange(0, 100)
        self._cpu_progress.setValue(0)
        self._cpu_progress.setStyleSheet(
            "QProgressBar { background-color: #E4EAE6; border: none; border-radius: 3px; }"
            "QProgressBar::chunk { background-color: #0E5224; border-radius: 3px; }"
        )
        cpu_info_col.addWidget(self._cpu_progress)

        cpu_body.addLayout(cpu_info_col, 1)
        cpu_layout.addLayout(cpu_body)
        cpu_layout.addStretch()

        cpu_footer = QHBoxLayout()
        self._cpu_alloc_lbl = QLabel("Allocated: —")
        self._cpu_alloc_lbl.setObjectName("MonoMuted")
        self._cpu_right_lbl = QLabel("")
        self._cpu_right_lbl.setObjectName("MonoMuted")
        cpu_footer.addWidget(self._cpu_alloc_lbl)
        cpu_footer.addStretch()
        cpu_footer.addWidget(self._cpu_right_lbl)
        cpu_layout.addLayout(cpu_footer)
        cards_row.addWidget(cpu_card, 1)

        # Card 2: Ready Queue
        rq_card = QFrame()
        rq_card.setObjectName("Card")
        rq_card.setFixedHeight(184)
        rq_layout = QVBoxLayout(rq_card)
        rq_layout.setContentsMargins(16, 12, 16, 12)
        rq_layout.setSpacing(8)

        rq_head = QHBoxLayout()
        self._rq_title_lbl = QLabel("READY QUEUE (FIFO ORDER)")
        self._rq_title_lbl.setObjectName("KpiTitle")
        self._rq_count_label = QLabel("0 threads pending")
        self._rq_count_label.setObjectName("MonoMuted")
        rq_head.addWidget(self._rq_title_lbl)
        rq_head.addStretch()
        rq_head.addWidget(self._rq_count_label)
        rq_layout.addLayout(rq_head)

        rq_scroll = QScrollArea()
        rq_scroll.setWidgetResizable(True)
        rq_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        rq_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._rq_chips_host = QWidget()
        self._rq_chips_layout = _FlowLayout(self._rq_chips_host, h_spacing=6, v_spacing=6)
        self._rq_chips_layout.setContentsMargins(0, 2, 0, 2)
        rq_scroll.setWidget(self._rq_chips_host)
        rq_layout.addWidget(rq_scroll, 1)

        rq_footer = QHBoxLayout()
        self._rq_next_lbl = QLabel("Next In: —")
        self._rq_next_lbl.setObjectName("MonoMuted")
        self._rq_avg_wait_lbl = QLabel("Avg Wait: 0.0t")
        self._rq_avg_wait_lbl.setObjectName("MonoMuted")
        rq_footer.addWidget(self._rq_next_lbl)
        rq_footer.addStretch()
        rq_footer.addWidget(self._rq_avg_wait_lbl)
        rq_layout.addLayout(rq_footer)
        cards_row.addWidget(rq_card, 1)

        # Card 3: Event Dispatcher Log
        log_card = QFrame()
        log_card.setObjectName("Card")
        log_card.setFixedHeight(184)
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 12, 16, 12)
        log_layout.setSpacing(8)

        log_head = QHBoxLayout()
        log_title = QLabel("EVENT DISPATCHER LOG")
        log_title.setObjectName("KpiTitle")
        self._log_live_pill = QLabel("Live Feed")
        self._log_live_pill.setObjectName("GreenPill")
        log_head.addWidget(log_title)
        log_head.addStretch()
        log_head.addWidget(self._log_live_pill)
        log_layout.addLayout(log_head)

        self._log_scroll = QScrollArea()
        self._log_scroll.setWidgetResizable(True)
        self._log_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._log_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._log_host = QWidget()
        self._log_rows_layout = QVBoxLayout(self._log_host)
        self._log_rows_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self._log_rows_layout.setContentsMargins(0, 0, 0, 0)
        self._log_rows_layout.setSpacing(3)
        self._log_rows_layout.addStretch()
        self._log_scroll.setWidget(self._log_host)
        log_layout.addWidget(self._log_scroll, 1)

        log_footer = QHBoxLayout()
        self._log_ctx_lbl = QLabel("Total Context Switches: 0")
        self._log_ctx_lbl.setObjectName("MonoMuted")
        self._log_events_lbl = QLabel("Events: 0")
        self._log_events_lbl.setObjectName("MonoMuted")
        log_footer.addWidget(self._log_ctx_lbl)
        log_footer.addStretch()
        log_footer.addWidget(self._log_events_lbl)
        log_layout.addLayout(log_footer)
        cards_row.addWidget(log_card, 1)

        root.addLayout(cards_row)

        # --- Animated Gantt Timeline ---
        self._gantt = GanttWidget("Execution Timeline (Live Gantt Trace)")
        root.addWidget(self._gantt)

        # --- Bottom Row: 5 Live KPI Cards ---
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self._kpi_ct = KpiCard("Avg CT", unit="ticks", subtext="Completed processes")
        self._kpi_tat = KpiCard("Avg TAT", unit="ticks", subtext="CT - AT")
        self._kpi_wt = KpiCard("Avg WT", unit="ticks", subtext="TAT - BT")
        self._kpi_rt = KpiCard("Avg RT", unit="ticks", subtext="First start - AT")
        self._kpi_util = KpiCard("CPU Utilization", unit="%", subtext="Busy / elapsed")

        for card in (self._kpi_ct, self._kpi_tat, self._kpi_wt, self._kpi_rt, self._kpi_util):
            kpi_row.addWidget(card, 1)

        root.addLayout(kpi_row)
        root.addStretch()

    def start_simulation(self, result: SimulationResult) -> None:
        """Load a pre-computed SimulationResult and begin QTimer tick playback."""
        self.stop_timers()
        self._result = result
        self._ordered_pids = [p.pid for p in result.process_results]
        self._burst_by_pid = {p.pid: p.burst_time for p in result.process_results}
        self._arrival_by_pid = {p.pid: p.arrival_time for p in result.process_results}
        self._priority_by_pid = {p.pid: p.priority for p in result.process_results}
        self._show_priority = result.algorithm in _PRIORITY_LABELS
        self._tick_meta = self._build_tick_metadata(result)
        self._tick_index = 0
        self._is_paused = False
        self._pause_btn.setText("Pause")
        self._pause_btn.setEnabled(True)
        self._step_btn.setEnabled(len(result.snapshots) > 1)

        algo_text = result.algorithm
        if result.time_quantum is not None:
            algo_text = f"{algo_text} · Q={result.time_quantum}"
        self._algo_badge.setText(algo_text)
        self._state_badge.setText("STATE: RUNNING")
        self._rq_title_lbl.setText(_QUEUE_ORDER_SUBTITLE.get(result.algorithm, "READY QUEUE"))

        self._gantt.clear()
        if result.snapshots:
            self._render_snapshot(0)
            if len(result.snapshots) == 1:
                self._on_playback_reached_end()
            else:
                self._tick_index = 1
                self._tick_timer.start(self._interval_ms)

    def _build_tick_metadata(self, result: SimulationResult) -> list[_TickMeta]:
        rem = {p.pid: p.burst_time for p in result.process_results}
        cumulative_events: list[_LogEvent] = []
        meta_list: list[_TickMeta] = []
        context_switches = 0
        prev_snap: TickSnapshot | None = None

        for idx, snap in enumerate(result.snapshots):
            t_start = snap.time - 1
            tick_events: list[_LogEvent] = []

            # 1. Arrivals at start of tick [t_start, snap.time)
            for pid in snap.arrived_now:
                prio_txt = f" (Pri:{self._priority_by_pid[pid]})" if self._show_priority else ""
                tick_events.append(
                    _LogEvent(idx, f"t={t_start}: {pid}{prio_txt} arrived in ready queue", "arrival")
                )

            # 2. Preemption or quantum expiry at t_start
            if (
                prev_snap is not None
                and prev_snap.running_pid is not None
                and prev_snap.running_remaining > 0
                and snap.running_pid != prev_snap.running_pid
            ):
                if result.time_quantum is not None:
                    tick_events.append(
                        _LogEvent(
                            idx,
                            f"t={t_start}: {prev_snap.running_pid} quantum expired → yielded",
                            "preempt",
                        )
                    )
                else:
                    by_txt = f" → {snap.running_pid}" if snap.running_pid else ""
                    tick_events.append(
                        _LogEvent(
                            idx,
                            f"t={t_start}: {prev_snap.running_pid} preempted{by_txt}",
                            "preempt",
                        )
                    )
                context_switches += 1

            # 3. CPU allocation / idle entry at t_start
            if snap.running_pid is not None and (
                prev_snap is None
                or snap.running_pid != prev_snap.running_pid
                or prev_snap.running_remaining == 0
            ):
                if (
                    prev_snap is not None
                    and prev_snap.running_pid is not None
                    and prev_snap.running_remaining == 0
                    and snap.running_pid != prev_snap.running_pid
                ):
                    context_switches += 1

                if result.time_quantum is not None:
                    msg = f"t={t_start}: {snap.running_pid} allocated CPU (Q={result.time_quantum})"
                elif self._show_priority:
                    prio = self._priority_by_pid[snap.running_pid]
                    msg = f"t={t_start}: {snap.running_pid} (Pri:{prio}) allocated CPU"
                else:
                    msg = f"t={t_start}: {snap.running_pid} allocated CPU"
                tick_events.append(_LogEvent(idx, msg, "ACTIVE"))
            elif snap.running_pid is None and (prev_snap is None or prev_snap.running_pid is not None):
                tick_events.append(_LogEvent(idx, f"t={t_start}: CPU idle — no ready threads", "idle"))

            # 4. Decrement remaining burst for this tick & record completion at snap.time
            if snap.running_pid is not None:
                rem[snap.running_pid] = snap.running_remaining
                if snap.running_remaining == 0:
                    tick_events.append(
                        _LogEvent(idx, f"t={snap.time}: {snap.running_pid} completed execution", "done")
                    )

            cumulative_events.extend(tick_events)
            alloc_start = snap.gantt_blocks[-1].start if snap.gantt_blocks else t_start
            meta_list.append(
                _TickMeta(
                    remaining_by_pid=dict(rem),
                    alloc_start=alloc_start,
                    context_switches=context_switches,
                    events=list(cumulative_events),
                )
            )
            prev_snap = snap

        return meta_list

    def stop_timers(self) -> None:
        self._tick_timer.stop()
        self._finish_timer.stop()

    def _set_speed(self, interval_ms: int) -> None:
        self._interval_ms = interval_ms
        if self._tick_timer.isActive():
            self._tick_timer.setInterval(interval_ms)

    def _toggle_pause(self) -> None:
        if self._result is None:
            return
        if self._is_paused:
            self._is_paused = False
            self._pause_btn.setText("Pause")
            self._state_badge.setText("STATE: RUNNING")
            if self._tick_index < len(self._result.snapshots):
                self._tick_timer.start(self._interval_ms)
        else:
            self._is_paused = True
            self._pause_btn.setText("Resume")
            self._state_badge.setText("STATE: PAUSED")
            self._tick_timer.stop()

    def _step_once(self) -> None:
        """Advance playback by exactly one tick snapshot."""
        if self._result is None:
            return
        was_running = self._tick_timer.isActive()
        self._advance_tick()
        if was_running and self._tick_index < len(self._result.snapshots):
            self._tick_timer.start(self._interval_ms)

    def _advance_tick(self) -> None:
        if self._result is None:
            self._tick_timer.stop()
            return

        if self._tick_index >= len(self._result.snapshots):
            self._on_playback_reached_end()
            return

        self._render_snapshot(self._tick_index)
        self._tick_index += 1

        if self._tick_index >= len(self._result.snapshots):
            self._on_playback_reached_end()

    def _on_playback_reached_end(self) -> None:
        self._tick_timer.stop()
        self._pause_btn.setEnabled(False)
        self._step_btn.setEnabled(False)
        self._state_badge.setText("STATE: COMPLETED")
        self._finish_timer.start(600)

    def _skip_to_results(self) -> None:
        self.stop_timers()
        if self._result is not None:
            if self._result.snapshots:
                self._render_snapshot(len(self._result.snapshots) - 1)
            self.simulation_finished.emit(self._result)

    def _emit_finished(self) -> None:
        if self._result is not None:
            self.simulation_finished.emit(self._result)

    def _render_snapshot(self, index: int) -> None:
        assert self._result is not None
        snap = self._result.snapshots[index]
        meta = self._tick_meta[index]
        total_procs = len(self._result.process_results)
        done_count = len(snap.completed_pids)

        self._clock_label.setText(f"Clock: t = {snap.time:02d} ticks")

        # Card 1: Currently Running on CPU
        if snap.running_pid is None:
            self._running_badge.setText("IDLE")
            self._running_badge.setStyleSheet(
                f"background-color: {IDLE_STYLE['fill']}; color: {IDLE_STYLE['text']}; "
                f"border: 1px solid {IDLE_STYLE['border']}; border-radius: 8px; "
                f"font-family: 'JetBrains Mono', monospace; font-size: 14px; font-weight: 700;"
            )
            self._running_rem_val.setText("—")
            self._running_sub_key.setText("Status:")
            self._running_sub_val.setText("Waiting for arrival")
            self._cpu_progress.setValue(0)
            self._cpu_alloc_lbl.setText(f"Idle since: t={meta.alloc_start}")
            self._cpu_right_lbl.setText("Core Load: 0%")
        else:
            c = color_for_pid(snap.running_pid, self._ordered_pids)
            total_bt = self._burst_by_pid.get(snap.running_pid, snap.running_remaining)
            done_bt = total_bt - snap.running_remaining
            slice_elapsed = snap.time - meta.alloc_start

            self._running_badge.setText(f"{snap.running_pid}\nThread")
            self._running_badge.setStyleSheet(
                f"background-color: {c.hex_code}; color: #FFFFFF; border-radius: 8px; "
                f"font-family: 'JetBrains Mono', monospace; font-size: 13px; font-weight: 700;"
            )
            self._running_rem_val.setText(f"{snap.running_remaining} / {total_bt} ticks")

            if self._result.time_quantum is not None:
                q = self._result.time_quantum
                self._running_sub_key.setText("Slice Execution:")
                self._running_sub_val.setText(f"{slice_elapsed} / {q} ticks (Q={q})")
                self._cpu_right_lbl.setText(f"Quantum Expires: t={meta.alloc_start + q}")
            elif self._show_priority:
                prio = self._priority_by_pid[snap.running_pid]
                self._running_sub_key.setText("Priority:")
                self._running_sub_val.setText(f"{prio} (Min=High)")
                self._cpu_right_lbl.setText(f"Slice Run: {slice_elapsed}t")
            else:
                self._running_sub_key.setText("Slice Run:")
                self._running_sub_val.setText(f"{slice_elapsed} ticks")
                self._cpu_right_lbl.setText(f"Est. Done: t={snap.time + snap.running_remaining}")

            pct = int(round((done_bt / max(1, total_bt)) * 100))
            self._cpu_progress.setValue(pct)
            self._cpu_alloc_lbl.setText(f"Allocated: t={meta.alloc_start}")

        # Card 2: Ready Queue
        q_count = len(snap.ready_queue)
        self._rq_count_label.setText(f"{q_count} thread{'s' if q_count != 1 else ''} pending")
        self._populate_ready_queue(snap, meta)

        # Card 3: Event Dispatcher Log
        self._populate_event_log(index, meta)

        # Gantt Chart
        self._gantt.set_state(
            blocks=snap.gantt_blocks,
            current_time=snap.time,
            total_horizon=self._result.total_time,
            ordered_pids=self._ordered_pids,
        )

        # 5 Live KPI Cards
        self._kpi_ct.set_value(snap.avg_ct, subtext=f"{done_count}/{total_procs} completed")
        self._kpi_tat.set_value(snap.avg_tat)
        self._kpi_wt.set_value(snap.avg_wt)
        self._kpi_rt.set_value(snap.avg_rt)
        self._kpi_util.set_value(
            snap.cpu_utilization,
            decimals=1,
            subtext=f"{self._result.total_time}t total horizon",
        )

    def _populate_ready_queue(self, snap: TickSnapshot, meta: _TickMeta) -> None:
        while self._rq_chips_layout.count():
            item = self._rq_chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        queue = snap.ready_queue
        if not queue:
            lbl = QLabel("Ready queue empty")
            lbl.setObjectName("MonoMuted")
            self._rq_chips_layout.addWidget(lbl)
            self._rq_next_lbl.setText("Next In: —")
            self._rq_avg_wait_lbl.setText("Avg Wait: 0.0t")
            return

        total_wait = 0
        count = len(queue)
        for idx, pid in enumerate(queue):
            if idx > 0:
                arrow = QLabel("→")
                arrow.setObjectName("MonoMuted")
                self._rq_chips_layout.addWidget(arrow)

            if idx == 0:
                pos_tag = "HEAD"
            elif idx == count - 1:
                pos_tag = "TAIL"
            else:
                pos_tag = f"pos:{idx + 1}"

            rem = meta.remaining_by_pid.get(pid, self._burst_by_pid.get(pid, 0))
            executed = self._burst_by_pid.get(pid, rem) - rem
            wait_so_far = max(0, (snap.time - self._arrival_by_pid.get(pid, snap.time)) - executed)
            total_wait += wait_so_far

            c = color_for_pid(pid, self._ordered_pids)
            line1 = f"{pid}  {pos_tag}"
            if self._show_priority and pid in self._priority_by_pid:
                line2 = f"rem:{rem}t · Pri:{self._priority_by_pid[pid]}"
            else:
                line2 = f"rem: {rem}t"

            chip = QLabel(f"{line1}\n{line2}")
            chip.setStyleSheet(
                f"background-color: #E3F1E8; color: #0E5224; "
                f"border: 1px solid #BBDAC4; border-left: 3px solid {c.hex_code}; "
                f"border-radius: 5px; padding: 4px 8px; "
                f"font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;"
            )
            self._rq_chips_layout.addWidget(chip)

        self._rq_next_lbl.setText(f"Next In: {queue[0]}")
        self._rq_avg_wait_lbl.setText(f"Avg Wait: {total_wait / count:.1f}t")

    def _populate_event_log(self, current_idx: int, meta: _TickMeta) -> None:
        while self._log_rows_layout.count():
            item = self._log_rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        events = meta.events
        if not events:
            lbl = QLabel("No dispatcher events yet")
            lbl.setObjectName("MonoMuted")
            self._log_rows_layout.addWidget(lbl)
        else:
            # Show newest events first; all events from the current tick are highlighted.
            for ev in reversed(events):
                is_current = ev.snapshot_index == current_idx
                row_frame = QFrame()
                row_frame.setFixedHeight(22)
                row_layout = QHBoxLayout(row_frame)
                row_layout.setContentsMargins(8, 2, 8, 2)
                row_layout.setSpacing(8)

                msg_lbl = QLabel(ev.message)
                tag_lbl = QLabel(ev.tag)

                if is_current:
                    row_frame.setStyleSheet(
                        "background-color: #E3F1E8; border-radius: 4px;"
                    )
                    msg_lbl.setStyleSheet(
                        "font-family: 'JetBrains Mono', monospace; font-size: 11px; "
                        "font-weight: 700; color: #0E5224; background: transparent;"
                    )
                    tag_lbl.setStyleSheet(
                        "font-family: 'JetBrains Mono', monospace; font-size: 10px; "
                        "font-weight: 700; color: #0E5224; background: transparent;"
                    )
                else:
                    row_frame.setStyleSheet("background-color: transparent;")
                    msg_lbl.setStyleSheet(
                        "font-family: 'JetBrains Mono', monospace; font-size: 11px; "
                        "color: #404940; background: transparent;"
                    )
                    tag_lbl.setStyleSheet(
                        "font-family: 'JetBrains Mono', monospace; font-size: 10px; "
                        "color: #718077; background: transparent;"
                    )

                row_layout.addWidget(msg_lbl, 1)
                row_layout.addWidget(tag_lbl)
                self._log_rows_layout.addWidget(row_frame)

        self._log_rows_layout.addStretch()
        self._log_scroll.verticalScrollBar().setValue(0)
        self._log_ctx_lbl.setText(f"Total Context Switches: {meta.context_switches}")
        self._log_events_lbl.setText(f"Events: {len(events)}")
