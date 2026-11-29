"""Main application window with global header, 3-step indicator, and QStackedWidget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.algorithms import AlgorithmType
from src.core.engine import run_simulation
from src.core.models import Process, SimulationResult

from .execution_page import ExecutionPage
from .results_page import ResultsPage
from .setup_page import SetupPage


class MainWindow(QMainWindow):
    """Top-level window orchestrating Setup -> Execution -> Results workflow."""

    PAGE_SETUP = 0
    PAGE_EXECUTION = 1
    PAGE_RESULTS = 2

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CPU Scheduling Algorithm Simulator")
        self.resize(1280, 800)
        self.setMinimumSize(1024, 680)

        self._last_processes: list[Process] = []
        self._last_algorithm: AlgorithmType = AlgorithmType.ROUND_ROBIN
        self._last_quantum: int = 2
        self._last_result: SimulationResult | None = None

        self._build_ui()
        self._set_active_page(self.PAGE_SETUP)

    def _build_ui(self) -> None:
        root_widget = QWidget()
        root_widget.setObjectName("RootCanvas")
        self.setCentralWidget(root_widget)

        root_layout = QVBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- Global Header Bar ---
        header = QFrame()
        header.setObjectName("HeaderBar")
        header.setFixedHeight(54)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 8, 20, 8)
        header_layout.setSpacing(10)

        # Left: Brand mark + Title
        icon_badge = QLabel("CPU")
        icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_badge.setFixedSize(34, 28)
        icon_badge.setStyleSheet(
            "background-color: #0E5224; color: #FFFFFF; border-radius: 6px; "
            "font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;"
        )
        title_lbl = QLabel("CPU Scheduler")
        title_lbl.setObjectName("AppTitle")
        ver_badge = QLabel("Simulator")
        ver_badge.setObjectName("VersionBadge")

        header_layout.addWidget(icon_badge)
        header_layout.addWidget(title_lbl)
        header_layout.addWidget(ver_badge)
        header_layout.addStretch()

        # Right: 3-Step Progress Indicator
        self._step_labels: list[QLabel] = []
        steps = ("1. Setup", "2. Execution", "3. Results")
        for idx, text in enumerate(steps):
            if idx > 0:
                sep = QLabel("·")
                sep.setObjectName("StepSeparator")
                header_layout.addWidget(sep)
            lbl = QLabel(text)
            lbl.setObjectName("StepBadgeInactive")
            self._step_labels.append(lbl)
            header_layout.addWidget(lbl)

        root_layout.addWidget(header)

        # --- Stacked Page Area ---
        self._stack = QStackedWidget()
        self._setup_page = SetupPage()
        self._execution_page = ExecutionPage()
        self._results_page = ResultsPage()

        self._stack.addWidget(self._setup_page)
        self._stack.addWidget(self._execution_page)
        self._stack.addWidget(self._results_page)
        root_layout.addWidget(self._stack, 1)

        # --- Subtle Bottom Status Strip ---
        footer = QFrame()
        footer.setObjectName("StatusFooter")
        footer.setFixedHeight(28)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 4, 20, 4)
        self._footer_status = QLabel("Status: Ready — Configure processes and choose an algorithm.")
        self._footer_status.setObjectName("MonoMuted")
        arch_lbl = QLabel("Single Core vCPU · Decoupled Tick Engine")
        arch_lbl.setObjectName("MonoMuted")
        footer_layout.addWidget(self._footer_status)
        footer_layout.addStretch()
        footer_layout.addWidget(arch_lbl)
        root_layout.addWidget(footer)

        # --- Signal Wiring ---
        self._setup_page.execute_requested.connect(self._start_new_simulation)
        self._execution_page.simulation_finished.connect(self._on_simulation_finished)
        self._results_page.back_to_setup_requested.connect(self._on_back_to_setup)
        self._results_page.replay_requested.connect(self._on_replay_requested)
        self._results_page.simulate_algorithm_requested.connect(self._on_compare_algorithm_selected)

    def _set_active_page(self, page_index: int) -> None:
        self._stack.setCurrentIndex(page_index)
        for idx, lbl in enumerate(self._step_labels):
            if idx < page_index:
                lbl.setObjectName("StepBadgeDone")
            elif idx == page_index:
                lbl.setObjectName("StepBadgeActive")
            else:
                lbl.setObjectName("StepBadgeInactive")
            lbl.style().unpolish(lbl)
            lbl.style().polish(lbl)

    def _start_new_simulation(
        self,
        processes: list[Process],
        algorithm: AlgorithmType,
        time_quantum: int,
    ) -> None:
        self._last_processes = list(processes)
        self._last_algorithm = algorithm
        self._last_quantum = time_quantum

        result = run_simulation(processes, algorithm, time_quantum=time_quantum)
        self._last_result = result

        self._footer_status.setText(
            f"Status: Simulating {result.algorithm} ({len(processes)} processes, {result.total_time} ticks)"
        )
        self._set_active_page(self.PAGE_EXECUTION)
        self._execution_page.start_simulation(result)

    def _on_simulation_finished(self, result: SimulationResult) -> None:
        self._last_result = result
        self._footer_status.setText(
            f"Status: Completed {result.algorithm} — Avg TAT {result.avg_tat:.2f}, Avg WT {result.avg_wt:.2f}"
        )
        self._results_page.set_results(
            self._last_processes,
            result,
            default_quantum=self._last_quantum,
        )
        self._set_active_page(self.PAGE_RESULTS)

    def _on_back_to_setup(self) -> None:
        self._execution_page.stop_timers()
        self._footer_status.setText("Status: Ready — Configure processes and choose an algorithm.")
        self._set_active_page(self.PAGE_SETUP)

    def _on_replay_requested(self) -> None:
        if self._last_result is not None:
            self._footer_status.setText(f"Status: Replaying {self._last_result.algorithm}...")
            self._set_active_page(self.PAGE_EXECUTION)
            self._execution_page.start_simulation(self._last_result)

    def _on_compare_algorithm_selected(self, algorithm: AlgorithmType, quantum: int) -> None:
        if self._last_processes:
            self._start_new_simulation(self._last_processes, algorithm, quantum)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._execution_page.stop_timers()
        super().closeEvent(event)
