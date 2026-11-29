"""Reusable compact KPI metric card widget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class KpiCard(QFrame):
    """Displays a single telemetry metric with title, monospace value, and optional badge."""

    def __init__(
        self,
        title: str,
        unit: str = "",
        subtext: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("KpiCard")
        self._unit = unit

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(6)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(6)

        self._title_label = QLabel(title.upper())
        self._title_label.setObjectName("KpiTitle")
        header_row.addWidget(self._title_label)
        header_row.addStretch()

        self._badge_label = QLabel("")
        self._badge_label.setObjectName("GreenPill")
        self._badge_label.hide()
        header_row.addWidget(self._badge_label)
        root.addLayout(header_row)

        value_row = QHBoxLayout()
        value_row.setContentsMargins(0, 0, 0, 0)
        value_row.setSpacing(5)

        self._value_label = QLabel("—")
        self._value_label.setObjectName("KpiValue")
        value_row.addWidget(self._value_label, alignment=Qt.AlignmentFlag.AlignBaseline)

        self._unit_label = QLabel(unit)
        self._unit_label.setObjectName("KpiUnit")
        self._unit_label.setVisible(bool(unit))
        value_row.addWidget(self._unit_label, alignment=Qt.AlignmentFlag.AlignBaseline)
        value_row.addStretch()
        root.addLayout(value_row)

        self._subtext_label = QLabel(subtext)
        self._subtext_label.setObjectName("KpiSubtext")
        self._subtext_label.setVisible(bool(subtext))
        root.addWidget(self._subtext_label)

    def set_value(
        self,
        value: float | None,
        decimals: int = 2,
        subtext: str | None = None,
        badge: str | None = None,
    ) -> None:
        """Update the displayed metric value (`None` renders as `—`)."""
        if value is None:
            self._value_label.setText("—")
            self._unit_label.setVisible(False)
        else:
            self._value_label.setText(f"{value:.{decimals}f}")
            self._unit_label.setVisible(bool(self._unit))

        if subtext is not None:
            self._subtext_label.setText(subtext)
            self._subtext_label.setVisible(bool(subtext))

        if badge is not None:
            self._badge_label.setText(badge)
            self._badge_label.setVisible(bool(badge))
