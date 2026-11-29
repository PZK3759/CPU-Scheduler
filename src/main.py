"""Application entry point for the CPU Scheduling Algorithm Simulator."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

# Ensure project root is importable when invoked as `python src/main.py`.
if not getattr(sys, "frozen", False):
    _PROJECT_ROOT = Path(__file__).resolve().parents[1]
    if str(_PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(_PROJECT_ROOT))

from src.ui.main_window import MainWindow  # noqa: E402


def _resolve_stylesheet_path() -> Path | None:
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass is not None:
        base = Path(meipass)
        candidates.append(base / "src" / "styles" / "theme.qss")
        candidates.append(base / "styles" / "theme.qss")
    candidates.append(Path(__file__).resolve().parent / "styles" / "theme.qss")

    for path in candidates:
        if path.is_file():
            return path
    return None


def _load_stylesheet(app: QApplication) -> None:
    qss_path = _resolve_stylesheet_path()
    if qss_path is not None:
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("CPU Scheduling Algorithm Simulator")
    app.setOrganizationName("OS Lab")
    _load_stylesheet(app)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
