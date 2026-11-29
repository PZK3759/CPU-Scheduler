"""Page 3: Simulation results breakdown and all-algorithm comparison."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


class _HighlightCellDelegate(QStyledItemDelegate):
    """Ensures custom item BackgroundRole fills render cleanly over QSS table styles."""

    def paint(self, painter, option: QStyleOptionViewItem, index) -> None:  # noqa: D401
        bg = index.data(Qt.ItemDataRole.BackgroundRole)
        if isinstance(bg, QBrush) and bg.style() != Qt.BrushStyle.NoBrush:
            painter.save()
            painter.fillRect(option.rect, bg)
            painter.restore()
        super().paint(painter, option, index)

from src.core.algorithms import ALL_ALGORITHMS, AlgorithmType
from src.core.engine import compare_all
from src.core.models import Process, SimulationResult
from src.ui.widgets import GanttWidget, KpiCard


class ResultsPage(QWidget):
    """Results screen with 'Selected Run' and 'Compare All Algorithms' tabs."""

    back_to_setup_requested = Signal()
    replay_requested = Signal()
    simulate_algorithm_requested = Signal(object, int)  # (AlgorithmType, time_quantum)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._processes: list[Process] = []
        self._selected_result: SimulationResult | None = None
        self._comparison_results: dict[AlgorithmType, SimulationResult] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # Header summary row
        head_row = QHBoxLayout()
        head_row.setSpacing(10)
        title = QLabel("Simulation Summary & Performance Metrics")
        title.setObjectName("SectionTitle")
        self._status_pill = QLabel("Completed")
        self._status_pill.setObjectName("GreenPill")
        head_row.addWidget(title)
        head_row.addWidget(self._status_pill)
        head_row.addStretch()
        root.addLayout(head_row)

        # Tabs
        self._tabs = QTabWidget()
        self._tabs.addTab(self._build_selected_tab(), "Selected Run")
        self._tabs.addTab(self._build_compare_tab(), "Compare All Algorithms")
        root.addWidget(self._tabs, 1)

        # Footer Navigation Buttons
        footer = QHBoxLayout()
        footer.addStretch()

        self._back_btn = QPushButton("← Back to Setup")
        self._back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._back_btn.clicked.connect(self.back_to_setup_requested.emit)

        self._replay_btn = QPushButton("↻  Replay Simulation")
        self._replay_btn.setObjectName("PrimaryButton")
        self._replay_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._replay_btn.clicked.connect(self.replay_requested.emit)

        footer.addWidget(self._back_btn)
        footer.addWidget(self._replay_btn)
        root.addLayout(footer)

    def _build_selected_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        # 5 Final KPI Cards
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self._kpi_ct = KpiCard("Avg CT", unit="ticks")
        self._kpi_tat = KpiCard("Avg TAT", unit="ticks")
        self._kpi_wt = KpiCard("Avg WT", unit="ticks")
        self._kpi_rt = KpiCard("Avg RT", unit="ticks")
        self._kpi_util = KpiCard("CPU Utilization", unit="%")
        for card in (self._kpi_ct, self._kpi_tat, self._kpi_wt, self._kpi_rt, self._kpi_util):
            kpi_row.addWidget(card, 1)
        layout.addLayout(kpi_row)

        # Final Gantt Chart
        self._gantt = GanttWidget("Final Execution Gantt Timeline")
        layout.addWidget(self._gantt)

        # Process Breakdown Table Card
        tbl_card = QFrame()
        tbl_card.setObjectName("SubtleCard")
        tbl_layout = QVBoxLayout(tbl_card)
        tbl_layout.setContentsMargins(14, 12, 14, 12)
        tbl_layout.setSpacing(8)

        tbl_head = QHBoxLayout()
        tbl_title = QLabel("Process Completion Metrics")
        tbl_title.setObjectName("SectionTitle")
        self._proc_summary_lbl = QLabel("0 Processes Processed")
        self._proc_summary_lbl.setObjectName("MonoMuted")
        tbl_head.addWidget(tbl_title)
        tbl_head.addStretch()
        tbl_head.addWidget(self._proc_summary_lbl)
        tbl_layout.addLayout(tbl_head)

        self._breakdown_table = QTableWidget(0, 8)
        self._breakdown_table.setItemDelegate(_HighlightCellDelegate(self._breakdown_table))
        self._breakdown_table.setAlternatingRowColors(True)
        self._breakdown_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._breakdown_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._breakdown_table.verticalHeader().setVisible(False)
        self._breakdown_table.setShowGrid(False)
        self._breakdown_table.setHorizontalHeaderLabels([
            "PID",
            "AT",
            "BT",
            "Priority",
            "CT",
            "TAT",
            "WT",
            "RT",
        ])
        header = self._breakdown_table.horizontalHeader()
        for col in range(8):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)

        tbl_layout.addWidget(self._breakdown_table, 1)
        layout.addWidget(tbl_card, 1)

        return tab

    def _build_compare_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Controls bar with live Round Robin Quantum QSpinBox
        top_bar = QFrame()
        top_bar.setObjectName("SubtleCard")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(14, 10, 14, 10)
        top_layout.setSpacing(12)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        cmp_title = QLabel("Algorithm Benchmark Comparison")
        cmp_title.setObjectName("SectionTitle")
        cmp_sub = QLabel(
            "Lowest Avg TAT and Avg WT are highlighted in green. Double-click any row to simulate it."
        )
        cmp_sub.setObjectName("SectionSubtitle")
        info_col.addWidget(cmp_title)
        info_col.addWidget(cmp_sub)
        top_layout.addLayout(info_col)
        top_layout.addStretch()

        q_lbl = QLabel("Round Robin Quantum:")
        q_lbl.setObjectName("FieldLabel")
        self._compare_quantum_spin = QSpinBox()
        self._compare_quantum_spin.setRange(1, 999)
        self._compare_quantum_spin.setValue(2)
        self._compare_quantum_spin.setMinimumWidth(90)
        self._compare_quantum_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._compare_quantum_spin.valueChanged.connect(self._on_compare_quantum_changed)

        top_layout.addWidget(q_lbl)
        top_layout.addWidget(self._compare_quantum_spin)
        layout.addWidget(top_bar)

        # Side-by-side comparison table
        self._compare_table = QTableWidget(0, 6)
        self._compare_table.setItemDelegate(_HighlightCellDelegate(self._compare_table))
        self._compare_table.setAlternatingRowColors(True)
        self._compare_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._compare_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._compare_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._compare_table.verticalHeader().setVisible(False)
        self._compare_table.setShowGrid(False)
        self._compare_table.setHorizontalHeaderLabels([
            "Algorithm",
            "Avg CT",
            "Avg TAT",
            "Avg WT",
            "Avg RT",
            "CPU Util %",
        ])
        cmp_header = self._compare_table.horizontalHeader()
        cmp_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 6):
            cmp_header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
            self._compare_table.setColumnWidth(col, 130)

        self._compare_table.cellDoubleClicked.connect(self._on_compare_row_double_clicked)
        layout.addWidget(self._compare_table, 1)

        return tab

    def set_results(
        self,
        processes: list[Process],
        selected_result: SimulationResult,
        default_quantum: int = 2,
    ) -> None:
        """Populate both tabs with the executed simulation and all-algorithm benchmark."""
        self._processes = list(processes)
        self._selected_result = selected_result

        algo_str = selected_result.algorithm
        if selected_result.time_quantum is not None:
            algo_str = f"{algo_str} (Q={selected_result.time_quantum})"
        self._status_pill.setText(f"{algo_str} · Completed at t = {selected_result.total_time} ticks")

        self._populate_selected_tab(selected_result)

        # Sync comparison RR quantum without triggering double recalculation
        q_val = selected_result.time_quantum if selected_result.time_quantum is not None else default_quantum
        self._compare_quantum_spin.blockSignals(True)
        self._compare_quantum_spin.setValue(max(1, q_val))
        self._compare_quantum_spin.blockSignals(False)

        self._recalculate_comparison()
        self._tabs.setCurrentIndex(0)

    def _populate_selected_tab(self, result: SimulationResult) -> None:
        self._kpi_ct.set_value(result.avg_ct, subtext=f"{len(result.process_results)} processes")
        self._kpi_tat.set_value(result.avg_tat, subtext="CT - AT")
        self._kpi_wt.set_value(result.avg_wt, subtext="TAT - BT")
        self._kpi_rt.set_value(result.avg_rt, subtext="1st dispatch - AT")
        self._kpi_util.set_value(
            result.cpu_utilization,
            decimals=1,
            subtext=f"{result.busy_ticks}/{result.total_time} ticks busy",
        )

        ordered_pids = [p.pid for p in result.process_results]
        self._gantt.set_state(
            blocks=result.gantt_blocks,
            current_time=None,
            total_horizon=result.total_time,
            ordered_pids=ordered_pids,
        )

        procs = result.process_results
        self._proc_summary_lbl.setText(f"{len(procs)} Processes Processed · Total {result.total_time} ticks")

        self._breakdown_table.setRowCount(len(procs) + 1)
        for row, pr in enumerate(procs):
            self._breakdown_table.setRowHeight(row, 34)
            values = [
                pr.pid,
                str(pr.arrival_time),
                str(pr.burst_time),
                str(pr.priority),
                str(pr.completion_time),
                str(pr.turnaround_time),
                str(pr.waiting_time),
                str(pr.response_time),
            ]
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 0:
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self._breakdown_table.setItem(row, col, item)

        # Summary Average Row
        avg_row = len(procs)
        self._breakdown_table.setRowHeight(avg_row, 36)
        avg_at = sum(p.arrival_time for p in procs) / len(procs)
        avg_bt = sum(p.burst_time for p in procs) / len(procs)
        avg_values = [
            "Average",
            f"{avg_at:.2f}",
            f"{avg_bt:.2f}",
            "—",
            f"{result.avg_ct:.2f}",
            f"{result.avg_tat:.2f}",
            f"{result.avg_wt:.2f}",
            f"{result.avg_rt:.2f}",
        ]
        bg = QBrush(QColor("#E3F1E8"))
        fg = QBrush(QColor("#0E5224"))
        bold_font = QFont()
        bold_font.setBold(True)
        for col, text in enumerate(avg_values):
            item = QTableWidgetItem(text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setBackground(bg)
            item.setForeground(fg)
            item.setFont(bold_font)
            self._breakdown_table.setItem(avg_row, col, item)

    def _on_compare_quantum_changed(self) -> None:
        if self._processes:
            self._recalculate_comparison()

    def _recalculate_comparison(self) -> None:
        if not self._processes:
            return

        quantum = self._compare_quantum_spin.value()
        self._comparison_results = compare_all(self._processes, time_quantum=quantum)

        ordered_algos = list(ALL_ALGORITHMS)
        min_tat = min(self._comparison_results[a].avg_tat for a in ordered_algos)
        min_wt = min(self._comparison_results[a].avg_wt for a in ordered_algos)

        highlight_bg = QBrush(QColor("#E3F1E8"))
        highlight_fg = QBrush(QColor("#0E5224"))

        self._compare_table.setRowCount(len(ordered_algos))
        for row, algo in enumerate(ordered_algos):
            self._compare_table.setRowHeight(row, 40)
            res = self._comparison_results[algo]
            algo_display = res.algorithm
            if algo == AlgorithmType.ROUND_ROBIN:
                algo_display = f"{res.algorithm} (Q={quantum})"

            cells = [
                algo_display,
                f"{res.avg_ct:.2f}",
                f"{res.avg_tat:.2f}",
                f"{res.avg_wt:.2f}",
                f"{res.avg_rt:.2f}",
                f"{res.cpu_utilization:.1f}%",
            ]

            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, algo)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                else:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                # Highlight lowest Avg TAT (col 2) and lowest Avg WT (col 3)
                is_best_tat = col == 2 and abs(res.avg_tat - min_tat) < 1e-9
                is_best_wt = col == 3 and abs(res.avg_wt - min_wt) < 1e-9
                if is_best_tat or is_best_wt:
                    item.setBackground(highlight_bg)
                    item.setForeground(highlight_fg)
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)

                self._compare_table.setItem(row, col, item)

    def _on_compare_row_double_clicked(self, row: int, _col: int) -> None:
        item = self._compare_table.item(row, 0)
        if item is None:
            return
        data = item.data(Qt.ItemDataRole.UserRole)
        if data is None:
            return
        algo = data if isinstance(data, AlgorithmType) else AlgorithmType(str(data))
        self.simulate_algorithm_requested.emit(algo, self._compare_quantum_spin.value())
