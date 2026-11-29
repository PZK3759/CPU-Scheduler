"""Custom QPainter Gantt chart widget inside a QScrollArea."""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.core.models import GanttBlock

from .palette import IDLE_STYLE, color_for_pid


class _GanttCanvas(QWidget):
    """Low-level QPainter canvas drawing Gantt blocks, IDLE hatching, and axis ticks."""

    LEFT_PAD = 18
    RIGHT_PAD = 24
    TOP_PAD = 22
    TRACK_HEIGHT = 48
    AXIS_HEIGHT = 26
    BOTTOM_PAD = 8
    MIN_PX_PER_TICK = 42

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._blocks: list[GanttBlock] = []
        self._current_time: int | None = None
        self._total_horizon: int = 1
        self._ordered_pids: list[str] = []
        self._viewport_width: int = 640

        self.setMinimumHeight(self.TOP_PAD + self.TRACK_HEIGHT + self.AXIS_HEIGHT + self.BOTTOM_PAD)

    def set_viewport_width(self, width: int) -> None:
        self._viewport_width = max(320, width)
        self._update_canvas_size()
        self.update()

    def set_data(
        self,
        blocks: list[GanttBlock],
        current_time: int | None = None,
        total_horizon: int | None = None,
        ordered_pids: list[str] | None = None,
    ) -> None:
        self._blocks = list(blocks)
        self._current_time = current_time
        self._ordered_pids = list(ordered_pids) if ordered_pids else []
        max_block_end = self._blocks[-1].end if self._blocks else 0
        horizon = max(max_block_end, current_time or 0, total_horizon or 0, 1)
        self._total_horizon = horizon
        self._update_canvas_size()
        self.update()

    def _px_per_tick(self) -> float:
        usable = max(200, self._viewport_width - self.LEFT_PAD - self.RIGHT_PAD)
        scaled = usable / max(1, self._total_horizon)
        return max(float(self.MIN_PX_PER_TICK), scaled)

    def _update_canvas_size(self) -> None:
        px = self._px_per_tick()
        total_w = int(self.LEFT_PAD + self._total_horizon * px + self.RIGHT_PAD)
        total_w = max(total_w, self._viewport_width)
        total_h = self.TOP_PAD + self.TRACK_HEIGHT + self.AXIS_HEIGHT + self.BOTTOM_PAD
        self.setFixedSize(QSize(total_w, total_h))

    def current_tick_x(self) -> int:
        if self._current_time is None:
            return self.LEFT_PAD
        return int(self.LEFT_PAD + self._current_time * self._px_per_tick())

    def paintEvent(self, event) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        px = self._px_per_tick()
        track_x = self.LEFT_PAD
        track_y = self.TOP_PAD
        track_w = self._total_horizon * px
        track_rect = QRectF(track_x, track_y, track_w, self.TRACK_HEIGHT)

        # Inset track container
        painter.setPen(QPen(QColor("#D5DFD8"), 1))
        painter.setBrush(QBrush(QColor("#EEF3F0")))
        painter.drawRoundedRect(track_rect, 4, 4)

        mono_font = QFont("JetBrains Mono", 9)
        mono_font.setStyleHint(QFont.StyleHint.Monospace)
        bold_font = QFont("Inter", 10, QFont.Weight.Bold)
        sub_font = QFont("JetBrains Mono", 8)
        sub_font.setStyleHint(QFont.StyleHint.Monospace)

        # Draw each Gantt block
        for block in self._blocks:
            bx = track_x + block.start * px
            bw = block.duration * px
            rect = QRectF(bx, track_y, bw, self.TRACK_HEIGHT)

            if block.is_idle:
                painter.setPen(QPen(QColor(IDLE_STYLE["border"]), 1))
                painter.setBrush(QBrush(QColor(IDLE_STYLE["fill"])))
                painter.drawRect(rect)

                # Subtle diagonal hatching for IDLE blocks
                painter.save()
                painter.setClipRect(rect)
                painter.setPen(QPen(QColor("#D2DBD5"), 1))
                step = 8
                start_x = int(bx - self.TRACK_HEIGHT)
                end_x = int(bx + bw + self.TRACK_HEIGHT)
                for line_x in range(start_x, end_x, step):
                    painter.drawLine(
                        line_x,
                        int(track_y + self.TRACK_HEIGHT),
                        line_x + self.TRACK_HEIGHT,
                        int(track_y),
                    )
                painter.restore()

                if bw >= 26:
                    painter.setPen(QColor(IDLE_STYLE["text"]))
                    painter.setFont(sub_font)
                    label = f"IDLE\n{block.duration}t" if bw >= 42 else "IDLE"
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
            else:
                assert block.pid is not None
                proc_color = color_for_pid(block.pid, self._ordered_pids)
                fill_color = QColor(proc_color.hex_code)

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(fill_color))
                painter.drawRect(rect)

                # Crisp vertical separator at right boundary
                painter.setPen(QPen(QColor(255, 255, 255, 90), 1))
                painter.drawLine(
                    int(bx + bw),
                    int(track_y + 1),
                    int(bx + bw),
                    int(track_y + self.TRACK_HEIGHT - 1),
                )

                # Centered process label + duration
                painter.setPen(QColor("#FFFFFF"))
                if bw >= 38:
                    painter.setFont(bold_font)
                    pid_rect = QRectF(bx + 2, track_y + 5, bw - 4, 20)
                    painter.drawText(pid_rect, Qt.AlignmentFlag.AlignCenter, block.pid)

                    painter.setFont(sub_font)
                    painter.setPen(QColor(255, 255, 255, 215))
                    dur_rect = QRectF(bx + 2, track_y + 24, bw - 4, 18)
                    painter.drawText(dur_rect, Qt.AlignmentFlag.AlignCenter, f"{block.duration}t")
                elif bw >= 18:
                    painter.setFont(sub_font)
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, block.pid)

        # Re-stroke outer track border cleanly
        painter.setPen(QPen(QColor("#D5DFD8"), 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(track_rect, 4, 4)

        # Transition tick markers + monospace timestamps
        tick_points: set[int] = {0}
        for block in self._blocks:
            tick_points.add(block.start)
            tick_points.add(block.end)
        if self._current_time is not None:
            tick_points.add(self._current_time)

        painter.setFont(mono_font)
        fm = QFontMetrics(mono_font)
        axis_y = track_y + self.TRACK_HEIGHT + 5
        last_label_right = -1000

        for tick in sorted(tick_points):
            tx = int(track_x + tick * px)
            is_active_tick = self._current_time is not None and tick == self._current_time

            painter.setPen(QPen(QColor("#0E5224" if is_active_tick else "#C5D1C8"), 1))
            painter.drawLine(tx, track_y + self.TRACK_HEIGHT, tx, track_y + self.TRACK_HEIGHT + 4)

            text = str(tick)
            tw = fm.horizontalAdvance(text) + 8
            th = fm.height() + 2
            label_x = tx - tw // 2

            if is_active_tick or label_x >= last_label_right + 4:
                if is_active_tick:
                    pill = QRect(label_x - 2, axis_y - 1, tw + 4, th + 2)
                    painter.setPen(QPen(QColor("#A9D3B6"), 1))
                    painter.setBrush(QBrush(QColor("#E3F1E8")))
                    painter.drawRoundedRect(pill, 4, 4)
                    painter.setPen(QColor("#0E5224"))
                else:
                    painter.setPen(QColor("#57685D"))

                painter.drawText(
                    QRect(label_x, axis_y, tw, th),
                    Qt.AlignmentFlag.AlignCenter,
                    text,
                )
                last_label_right = label_x + tw

        # Live execution cursor at current_time
        if self._current_time is not None:
            cx = int(track_x + self._current_time * px)
            painter.setPen(QPen(QColor("#0E5224"), 2))
            painter.drawLine(cx, track_y - 4, cx, track_y + self.TRACK_HEIGHT + 2)

            badge_text = f"t={self._current_time}"
            bw_badge = fm.horizontalAdvance(badge_text) + 12
            bh_badge = 16
            bx_badge = max(2, min(cx - bw_badge // 2, self.width() - bw_badge - 2))
            badge_rect = QRect(bx_badge, 2, bw_badge, bh_badge)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("#0E5224")))
            painter.drawRoundedRect(badge_rect, 3, 3)
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, badge_text)

        painter.end()


class GanttWidget(QFrame):
    """Scrollable Gantt chart card with header, color legend, and custom QPainter track."""

    def __init__(self, title: str = "Execution Timeline (Gantt Chart)", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(10)

        self._title_label = QLabel(title)
        self._title_label.setObjectName("SectionTitle")
        header.addWidget(self._title_label)

        self._range_pill = QLabel("Tick Range: [0 - 0]")
        self._range_pill.setObjectName("NeutralPill")
        self._range_pill.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        header.addWidget(self._range_pill)

        header.addStretch()

        self._legend_container = QWidget()
        self._legend_layout = QHBoxLayout(self._legend_container)
        self._legend_layout.setContentsMargins(0, 0, 0, 0)
        self._legend_layout.setSpacing(10)
        header.addWidget(self._legend_container)

        root.addLayout(header)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(False)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFixedHeight(112)

        self._canvas = _GanttCanvas()
        self._scroll.setWidget(self._canvas)
        root.addWidget(self._scroll)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._canvas.set_viewport_width(self._scroll.viewport().width())

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._canvas.set_viewport_width(self._scroll.viewport().width())

    def set_state(
        self,
        blocks: list[GanttBlock],
        current_time: int | None = None,
        total_horizon: int | None = None,
        ordered_pids: list[str] | None = None,
        has_idle: bool = False,
    ) -> None:
        """Update Gantt blocks, legend swatches, and scroll position."""
        self._canvas.set_viewport_width(self._scroll.viewport().width())
        self._canvas.set_data(
            blocks=blocks,
            current_time=current_time,
            total_horizon=total_horizon,
            ordered_pids=ordered_pids,
        )
        end_tick = blocks[-1].end if blocks else 0
        display_end = max(end_tick, current_time or 0)
        self._range_pill.setText(f"Tick Range: [0 - {display_end}]")

        pids = list(ordered_pids) if ordered_pids else []
        show_idle = has_idle or any(b.is_idle for b in blocks)
        self._rebuild_legend(pids, show_idle)

        if current_time is not None:
            cx = self._canvas.current_tick_x()
            self._scroll.ensureVisible(cx, 20, 80, 20)

    def clear(self) -> None:
        self.set_state([], current_time=None, total_horizon=1, ordered_pids=[])

    def _rebuild_legend(self, pids: list[str], show_idle: bool) -> None:
        while self._legend_layout.count():
            item = self._legend_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        for pid in pids:
            c = color_for_pid(pid, pids)
            self._legend_layout.addWidget(self._make_swatch(pid, c.hex_code))

        if show_idle:
            self._legend_layout.addWidget(self._make_swatch("Idle", IDLE_STYLE["fill"], IDLE_STYLE["border"]))

    @staticmethod
    def _make_swatch(label_text: str, fill_hex: str, border_hex: str | None = None) -> QWidget:
        wrapper = QWidget()
        layout = QHBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        dot = QFrame()
        dot.setFixedSize(10, 10)
        border = border_hex or fill_hex
        dot.setStyleSheet(
            f"background-color: {fill_hex}; border: 1px solid {border}; border-radius: 2px;"
        )
        layout.addWidget(dot)

        lbl = QLabel(label_text)
        lbl.setObjectName("MonoMuted")
        layout.addWidget(lbl)
        return wrapper
