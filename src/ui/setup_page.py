"""Page 1: Algorithm configuration and process input table."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.algorithms import (
    ALGORITHM_LABELS,
    ALL_ALGORITHMS,
    AlgorithmType,
    is_preemptive,
    uses_priority,
    uses_quantum,
)
from src.core.models import Process
from src.ui.widgets.palette import color_for_index


SAMPLE_PROCESSES: tuple[tuple[str, int, int, int], ...] = (
    ("P1", 0, 5, 2),
    ("P2", 1, 4, 1),
    ("P3", 2, 2, 3),
    ("P4", 4, 6, 2),
)


class SetupPage(QWidget):
    """Setup screen for choosing scheduling policy, parameters, and processes."""

    execute_requested = Signal(list, object, int)  # (list[Process], AlgorithmType, int)

    COL_PID = 0
    COL_AT = 1
    COL_BT = 2
    COL_PRIORITY = 3
    COL_COLOR = 4
    COL_ACTION = 5

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._next_pid_num = 1
        self._build_ui()
        self.load_sample()
        self._on_algorithm_changed()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(14)

        # --- Card 1: Algorithm & Parameters ---
        algo_card = QFrame()
        algo_card.setObjectName("Card")
        algo_layout = QVBoxLayout(algo_card)
        algo_layout.setContentsMargins(18, 14, 18, 16)
        algo_layout.setSpacing(12)

        algo_header = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel("Algorithm & Execution Parameters")
        title_lbl.setObjectName("SectionTitle")
        sub_lbl = QLabel("Select a CPU scheduling policy and configure parameters before running.")
        sub_lbl.setObjectName("SectionSubtitle")
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        algo_header.addLayout(title_col)
        algo_header.addStretch()

        self._mode_badge = QLabel("Non-Preemptive")
        self._mode_badge.setObjectName("NeutralPill")
        algo_header.addWidget(self._mode_badge)
        algo_layout.addLayout(algo_header)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(18)

        # Algorithm selector
        algo_col = QVBoxLayout()
        algo_col.setSpacing(5)
        algo_field_lbl = QLabel("Scheduling Algorithm")
        algo_field_lbl.setObjectName("FieldLabel")
        self._algo_combo = QComboBox()
        self._algo_combo.setMinimumWidth(260)
        for algo in ALL_ALGORITHMS:
            self._algo_combo.addItem(ALGORITHM_LABELS[algo], algo)
        self._algo_combo.currentIndexChanged.connect(self._on_algorithm_changed)
        algo_col.addWidget(algo_field_lbl)
        algo_col.addWidget(self._algo_combo)
        controls_row.addLayout(algo_col, 2)

        # Time Quantum stepper (only visible/enabled for Round Robin)
        self._quantum_container = QWidget()
        quantum_col = QVBoxLayout(self._quantum_container)
        quantum_col.setContentsMargins(0, 0, 0, 0)
        quantum_col.setSpacing(5)
        q_label_row = QHBoxLayout()
        q_lbl = QLabel("Time Quantum (q)")
        q_lbl.setObjectName("FieldLabel")
        q_unit = QLabel("ticks")
        q_unit.setObjectName("MonoMuted")
        q_label_row.addWidget(q_lbl)
        q_label_row.addStretch()
        q_label_row.addWidget(q_unit)

        self._quantum_spin = QSpinBox()
        self._quantum_spin.setRange(1, 999)
        self._quantum_spin.setValue(2)
        self._quantum_spin.setMinimumWidth(140)
        self._quantum_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        quantum_col.addLayout(q_label_row)
        quantum_col.addWidget(self._quantum_spin)
        controls_row.addWidget(self._quantum_container, 1)

        # Priority info hint
        self._priority_hint_box = QFrame()
        self._priority_hint_box.setObjectName("SubtleCard")
        hint_layout = QVBoxLayout(self._priority_hint_box)
        hint_layout.setContentsMargins(12, 8, 12, 8)
        hint_layout.setSpacing(2)
        hint_title = QLabel("Priority Rule")
        hint_title.setObjectName("FieldLabel")
        self._hint_desc = QLabel("Lower numeric value = Higher priority (e.g., 1 > 2).")
        self._hint_desc.setObjectName("MutedText")
        hint_layout.addWidget(hint_title)
        hint_layout.addWidget(self._hint_desc)
        controls_row.addWidget(self._priority_hint_box, 2)

        algo_layout.addLayout(controls_row)
        root.addWidget(algo_card)

        # --- Card 2: Process Table ---
        table_card = QFrame()
        table_card.setObjectName("Card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 14, 18, 14)
        table_layout.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        proc_title = QLabel("Process Control Table")
        proc_title.setObjectName("SectionTitle")
        self._count_pill = QLabel("0 Processes Configured")
        self._count_pill.setObjectName("GreenPill")
        toolbar.addWidget(proc_title)
        toolbar.addWidget(self._count_pill)
        toolbar.addStretch()

        self._add_btn = QPushButton("+ Add Process")
        self._add_btn.clicked.connect(self._on_add_clicked)
        self._sample_btn = QPushButton("Load Sample")
        self._sample_btn.clicked.connect(self.load_sample)
        self._clear_btn = QPushButton("Clear")
        self._clear_btn.setObjectName("DangerButton")
        self._clear_btn.clicked.connect(self.clear_processes)

        toolbar.addWidget(self._add_btn)
        toolbar.addWidget(self._sample_btn)
        toolbar.addWidget(self._clear_btn)
        table_layout.addLayout(toolbar)

        self._table = QTableWidget(0, 6)
        self._table.setAlternatingRowColors(True)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.setHorizontalHeaderLabels([
            "PID",
            "Arrival Time (AT)",
            "Burst Time (BT)",
            "Priority (Min=High)",
            "Color Tag",
            "Actions",
        ])

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(self.COL_PID, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_AT, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_BT, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_PRIORITY, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_COLOR, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(self.COL_ACTION, QHeaderView.ResizeMode.Fixed)
        self._table.setColumnWidth(self.COL_ACTION, 82)

        prio_header_item = self._table.horizontalHeaderItem(self.COL_PRIORITY)
        if prio_header_item is not None:
            prio_header_item.setToolTip("Lower value = Higher priority")

        table_layout.addWidget(self._table, 1)
        root.addWidget(table_card, 1)

        # Validation Banner (hidden unless validation fails)
        self._error_banner = QLabel("")
        self._error_banner.setObjectName("ErrorBanner")
        self._error_banner.hide()
        root.addWidget(self._error_banner)

        # --- Bottom Summary & Full-Width Execute CTA ---
        cta_card = QFrame()
        cta_card.setObjectName("Card")
        cta_layout = QVBoxLayout(cta_card)
        cta_layout.setContentsMargins(16, 12, 16, 14)
        cta_layout.setSpacing(10)

        summary_row = QHBoxLayout()
        self._summary_label = QLabel("Total Burst Time: 0 ticks | Ready to configure.")
        self._summary_label.setObjectName("MonoMuted")
        summary_row.addWidget(self._summary_label)
        summary_row.addStretch()
        shortcut_hint = QLabel("Shortcut: Ctrl+Enter")
        shortcut_hint.setObjectName("MonoMuted")
        summary_row.addWidget(shortcut_hint)
        cta_layout.addLayout(summary_row)

        self._execute_btn = QPushButton("▶  Execute Simulation")
        self._execute_btn.setObjectName("PrimaryButton")
        self._execute_btn.setMinimumHeight(42)
        self._execute_btn.clicked.connect(self._on_execute)
        cta_layout.addWidget(self._execute_btn)

        root.addWidget(cta_card)

        exec_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        exec_shortcut.activated.connect(self._on_execute)
        exec_shortcut_enter = QShortcut(QKeySequence("Ctrl+Enter"), self)
        exec_shortcut_enter.activated.connect(self._on_execute)

    def current_algorithm(self) -> AlgorithmType:
        data = self._algo_combo.currentData()
        if isinstance(data, AlgorithmType):
            return data
        return AlgorithmType(str(data))

    def current_quantum(self) -> int:
        return self._quantum_spin.value()

    def _on_algorithm_changed(self) -> None:
        algo = self.current_algorithm()
        preemptive = is_preemptive(algo)
        self._mode_badge.setText("Preemptive Mode" if preemptive else "Non-Preemptive Mode")
        self._mode_badge.setObjectName("GreenPill" if preemptive else "NeutralPill")
        self._mode_badge.style().unpolish(self._mode_badge)
        self._mode_badge.style().polish(self._mode_badge)

        show_q = uses_quantum(algo)
        self._quantum_container.setVisible(show_q)
        self._quantum_spin.setEnabled(show_q)

        prio_active = uses_priority(algo)
        self._priority_hint_box.setVisible(prio_active)
        self._update_priority_column_state(prio_active)
        self._update_summary()

    def _update_priority_column_state(self, enabled: bool) -> None:
        tooltip = (
            "Lower value = Higher priority"
            if enabled
            else "Priority is ignored for the selected algorithm (Lower value = Higher priority)"
        )
        for row in range(self._table.rowCount()):
            cell = self._table.cellWidget(row, self.COL_PRIORITY)
            if cell is None:
                continue
            spin = cell.findChild(QSpinBox)
            if spin is not None:
                spin.setEnabled(enabled)
                spin.setToolTip(tooltip)

    def _on_add_clicked(self) -> None:
        existing = self._existing_pids()
        while f"P{self._next_pid_num}" in existing:
            self._next_pid_num += 1
        pid = f"P{self._next_pid_num}"
        self._next_pid_num += 1
        last_at = 0
        if self._table.rowCount() > 0:
            last_at = self._row_spin_value(self._table.rowCount() - 1, self.COL_AT) + 1
        self._append_row(pid, last_at, 3, 1)
        self._error_banner.hide()

    def _existing_pids(self) -> set[str]:
        pids: set[str] = set()
        for row in range(self._table.rowCount()):
            pid_edit = self._row_pid_edit(row)
            if pid_edit is not None:
                pids.add(pid_edit.text().strip())
        return pids

    def _append_row(self, pid: str, at: int, bt: int, priority: int) -> None:
        row = self._table.rowCount()
        self._table.insertRow(row)
        self._table.setRowHeight(row, 44)

        # PID cell
        pid_edit = QLineEdit(pid)
        pid_edit.setObjectName("MonoInput")
        pid_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pid_edit.setMaxLength(16)
        pid_edit.textChanged.connect(self._update_summary)
        self._table.setCellWidget(row, self.COL_PID, self._wrap_cell(pid_edit))

        # Arrival Time cell (allow typing/clamping >= 0)
        at_spin = QSpinBox()
        at_spin.setRange(0, 9999)
        at_spin.setValue(at)
        at_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        at_spin.valueChanged.connect(self._update_summary)
        self._table.setCellWidget(row, self.COL_AT, self._wrap_cell(at_spin))

        # Burst Time cell (min 1)
        bt_spin = QSpinBox()
        bt_spin.setRange(1, 9999)
        bt_spin.setValue(bt)
        bt_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bt_spin.valueChanged.connect(self._update_summary)
        self._table.setCellWidget(row, self.COL_BT, self._wrap_cell(bt_spin))

        # Priority cell
        prio_spin = QSpinBox()
        prio_spin.setRange(1, 999)
        prio_spin.setValue(priority)
        prio_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prio_spin.setToolTip("Lower value = Higher priority")
        prio_spin.setEnabled(uses_priority(self.current_algorithm()))
        self._table.setCellWidget(row, self.COL_PRIORITY, self._wrap_cell(prio_spin))

        # Color Tag cell
        color_widget = self._make_color_tag(row)
        self._table.setCellWidget(row, self.COL_COLOR, color_widget)

        # Delete button cell
        del_btn = QPushButton("Delete")
        del_btn.setObjectName("RowDeleteButton")
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(lambda _checked=False, btn=del_btn: self._delete_row_by_button(btn))
        self._table.setCellWidget(row, self.COL_ACTION, self._wrap_cell(del_btn))

        self._update_summary()

    @staticmethod
    def _wrap_cell(widget: QWidget) -> QWidget:
        wrapper = QWidget()
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(0)
        layout.addWidget(widget)
        return wrapper

    @staticmethod
    def _make_color_tag(row_index: int) -> QWidget:
        c = color_for_index(row_index)
        wrapper = QWidget()
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(8)

        swatch = QFrame()
        swatch.setFixedSize(12, 12)
        swatch.setStyleSheet(
            f"background-color: {c.hex_code}; border-radius: 6px; border: none;"
        )
        name_lbl = QLabel(c.name)
        name_lbl.setObjectName("MonoMuted")
        layout.addWidget(swatch)
        layout.addWidget(name_lbl)
        layout.addStretch()
        return wrapper

    def _delete_row_by_button(self, button: QPushButton) -> None:
        for row in range(self._table.rowCount()):
            cell = self._table.cellWidget(row, self.COL_ACTION)
            if cell is not None and button in cell.findChildren(QPushButton):
                self._table.removeRow(row)
                break
        self._refresh_color_tags()
        self._update_summary()

    def _refresh_color_tags(self) -> None:
        for row in range(self._table.rowCount()):
            self._table.setCellWidget(row, self.COL_COLOR, self._make_color_tag(row))

    def load_sample(self) -> None:
        self.clear_processes(update=False)
        for pid, at, bt, prio in SAMPLE_PROCESSES:
            self._append_row(pid, at, bt, prio)
        self._next_pid_num = len(SAMPLE_PROCESSES) + 1
        self._error_banner.hide()
        self._update_summary()

    def clear_processes(self, update: bool = True) -> None:
        self._table.setRowCount(0)
        self._next_pid_num = 1
        self._error_banner.hide()
        if update:
            self._update_summary()

    def _row_pid_edit(self, row: int) -> QLineEdit | None:
        cell = self._table.cellWidget(row, self.COL_PID)
        return cell.findChild(QLineEdit) if cell is not None else None

    def _row_spin_value(self, row: int, col: int) -> int:
        cell = self._table.cellWidget(row, col)
        spin = cell.findChild(QSpinBox) if cell is not None else None
        return spin.value() if spin is not None else 0

    def _update_summary(self) -> None:
        count = self._table.rowCount()
        self._count_pill.setText(f"{count} Process{'es' if count != 1 else ''} Configured")
        total_bt = sum(self._row_spin_value(r, self.COL_BT) for r in range(count))
        algo_name = ALGORITHM_LABELS[self.current_algorithm()]
        if count == 0:
            self._summary_label.setText("No processes configured. Add at least 1 process or load a sample.")
        else:
            self._summary_label.setText(
                f"Policy: {algo_name} | Total Burst Time: {total_bt} ticks | {count} processes queued"
            )

    def collect_processes(self) -> tuple[list[Process] | None, str | None]:
        """Validate table rows and return Process instances or an error message."""
        count = self._table.rowCount()
        if count < 1:
            return None, "Please add at least 1 process before executing the simulation."

        processes: list[Process] = []
        seen_pids: set[str] = set()
        for row in range(count):
            pid_edit = self._row_pid_edit(row)
            pid = pid_edit.text().strip() if pid_edit is not None else ""
            if not pid:
                return None, f"Row {row + 1}: Process ID (PID) cannot be empty."
            if pid in seen_pids:
                return None, f"Duplicate PID '{pid}' found. Each process must have a unique PID."
            seen_pids.add(pid)

            at = self._row_spin_value(row, self.COL_AT)
            bt = self._row_spin_value(row, self.COL_BT)
            prio = self._row_spin_value(row, self.COL_PRIORITY)
            if at < 0:
                return None, f"Process {pid}: Arrival Time must be >= 0."
            if bt < 1:
                return None, f"Process {pid}: Burst Time must be >= 1."
            processes.append(Process(pid=pid, arrival_time=at, burst_time=bt, priority=prio))

        return processes, None

    def _on_execute(self) -> None:
        processes, error = self.collect_processes()
        if error is not None or processes is None:
            self._error_banner.setText(error or "Invalid process configuration.")
            self._error_banner.show()
            return

        self._error_banner.hide()
        self.execute_requested.emit(processes, self.current_algorithm(), self.current_quantum())
