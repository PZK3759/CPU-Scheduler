# CPU Scheduling Algorithm Simulator

A desktop application built with **Python 3.10+** and **PySide6** for simulating, visualizing, and benchmarking classic OS CPU scheduling algorithms tick-by-tick.

---

## Features

- **6 Scheduling Algorithms** (with deterministic tie-breaking: earlier Arrival Time first, then lower PID):
  1. **FCFS** (First-Come, First-Served — Non-Preemptive)
  2. **SJF** (Shortest Job First — Non-Preemptive)
  3. **SRTF** (Shortest Remaining Time First — Preemptive)
  4. **Priority (Non-Preemptive)** — lower numeric value = higher priority
  5. **Priority (Preemptive)** — lower numeric value = higher priority
  6. **Round Robin (Preemptive)** — configurable Time Quantum (`Q >= 1`)
- **Strict Engine/UI Decoupling**:
  - `src/core/` pre-computes the entire tick-by-tick simulation (`TickSnapshot` at every tick `t = 1..total_time`, merged `GanttBlock`s including `IDLE` intervals, per-process metrics, and running averages) with zero Qt dependencies.
  - `src/ui/` drives playback cleanly with a `QTimer` over pre-computed snapshots.
- **3-Step Guided Desktop Workflow**:
  1. **Setup**: Select algorithm, configure Time Quantum (Round Robin) or Priority values, manage processes (`+ Add Process`, `Load Sample`, `Clear`, per-row `Delete`), and validate inputs.
  2. **Real-Time Execution**: Step through ticks with `1x` / `1.5x` / `2x` playback speed, `Pause / Resume`, `Skip to Results`, live status cards (`Running on CPU`, `Ready Queue`, `Arrived`), an animated custom `QPainter` Gantt chart inside a `QScrollArea`, and 5 live KPI cards.
  3. **Results & Comparison**:
     - **Selected Run** tab: Final KPIs (`Avg CT`, `Avg TAT`, `Avg WT`, `Avg RT`, `CPU Utilization %`), completed Gantt timeline, and full per-process breakdown table (`PID, AT, BT, Priority, CT, TAT, WT, RT`).
     - **Compare All Algorithms** tab: Side-by-side comparison across all 6 algorithms with green highlights on the lowest `Avg TAT` and `Avg WT`, a live `Round Robin Quantum` spinbox that updates the RR row immediately, and double-click on any algorithm row to jump straight into simulating it.

---

## Project Structure

```text
CPU_Scheduler/
├── requirements.txt
├── README.md
├── build_scripts/
│   ├── build_linux.sh           # PyInstaller one-file executable builder for Linux
│   ├── build_macos.sh           # PyInstaller .app bundle builder for macOS
│   └── build_windows.bat        # PyInstaller one-file .exe builder for Windows
├── src/
│   ├── main.py                  # QApplication entry point, loads QSS theme
│   ├── core/
│   │   ├── __init__.py
│   │   ├── models.py            # Process, GanttBlock, TickSnapshot, ProcessResult, SimulationResult
│   │   ├── algorithms.py        # Algorithm definitions, flags, natural PID sort key
│   │   └── engine.py            # Tick-by-tick simulation runner + compare_all()
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── main_window.py       # QMainWindow, header + 3-step indicator, QStackedWidget
│   │   ├── setup_page.py        # Page 1: Algorithm config, process table, Execute CTA
│   │   ├── execution_page.py    # Page 2: QTimer playback, live status, animated Gantt, KPIs
│   │   ├── results_page.py      # Page 3: Selected Run & Compare All Algorithms tabs
│   │   └── widgets/
│   │       ├── __init__.py
│   │       ├── palette.py       # Process color spectrum matching DESIGN.md
│   │       ├── gantt_widget.py  # Custom QPainter Gantt chart inside QScrollArea
│   │       └── kpi_card.py      # Compact telemetry metric card
│   └── styles/
│       └── theme.qss            # Light workstation QSS theme (#0E5224 primary accent)
└── tests/
    └── test_algorithms.py       # Unit tests for all 6 algorithms, idle gaps, and tie-breaking
```

---

## Scheduling Metrics

For each process:
- **CT** (Completion Time): Tick when the process finishes execution.
- **TAT** (Turnaround Time): `CT - AT`
- **WT** (Waiting Time): `TAT - BT`
- **RT** (Response Time): `First Start Time - AT`
- **CPU Utilization %**: `(busy_ticks / total_time) * 100`

---

## Setup & Running in a Virtual Environment

### Prerequisites
- Python **3.10+** installed and available on your `PATH`.

### Linux

```bash
# 1. Navigate to the project root
cd CPU_Scheduler

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python src/main.py
```

### macOS

```bash
# 1. Navigate to the project root
cd CPU_Scheduler

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python src/main.py
```

### Windows (PowerShell)

```powershell
# 1. Navigate to the project root
cd CPU_Scheduler

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python src\main.py
```

*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, or use Command Prompt with `.\.venv\Scripts\activate.bat`.)*

---

## Running Unit Tests

With your virtual environment activated:

```bash
# Using pytest
pytest tests/test_algorithms.py -v

# Or using Python's built-in unittest runner
python -m unittest discover -s tests -v
```

---

## Building Standalone Executables (PyInstaller)

Pre-configured build scripts are located in `build_scripts/`. Each script automatically uses `.venv` if present (or falls back to the active Python environment), installs `pyinstaller` if it is not yet installed, bundles `src/styles/theme.qss`, and places intermediate files under `build/` and final executables under `dist/`.

> **Note:** PyInstaller builds for the host operating system you run it on (run the Linux script on Linux, the macOS script on macOS, and the Windows script on Windows).

### Linux

```bash
# Make sure your virtual environment is set up with requirements.txt installed
chmod +x build_scripts/build_linux.sh
./build_scripts/build_linux.sh
```

- **Output:** `dist/linux/CPU-Scheduler-Simulator`
- **Run it:**
  ```bash
  ./dist/linux/CPU-Scheduler-Simulator
  ```

### macOS

```bash
# Make sure your virtual environment is set up with requirements.txt installed
chmod +x build_scripts/build_macos.sh
./build_scripts/build_macos.sh
```

- **Output:** `dist/macos/CPU-Scheduler-Simulator.app`
- **Run it:** Double-click `dist/macos/CPU-Scheduler-Simulator.app` in Finder, or run:
  ```bash
  open dist/macos/CPU-Scheduler-Simulator.app
  ```
  *(If macOS Gatekeeper blocks an unsigned local build, right-click the `.app` and choose **Open**, or run `xattr -dr com.apple.quarantine dist/macos/CPU-Scheduler-Simulator.app`.)*

### Windows (Command Prompt or PowerShell)

```bat
REM Make sure your virtual environment is set up with requirements.txt installed
build_scripts\build_windows.bat
```

- **Optional bundle mode:** Pass `--onefile` (default) for a single `.exe` or `--onedir` for a folder bundle:
  ```bat
  build_scripts\build_windows.bat --onedir
  ```
- **Output:** `dist\windows\CPU-Scheduler-Simulator.exe` (or `dist\windows\CPU-Scheduler-Simulator\CPU-Scheduler-Simulator.exe` for `--onedir`)
- **Run it:** Double-click the `.exe` or run it from a terminal:
  ```bat
  .\dist\windows\CPU-Scheduler-Simulator.exe
  ```

### Automated Windows Builds (GitHub Actions)

The workflow in `.github/workflows/build-windows.yml` runs tests and builds the Windows executable automatically on `windows-latest`:

- **Automatic trigger:** Runs on every `push` to `main` (produces a single-file `--onefile` executable).
- **Manual trigger:** Open the **Actions** tab on GitHub → select **Build Windows Executable** → click **Run workflow**, choose the target branch, and toggle **Build as a single-file executable (`--onefile`)** (`true` for `--onefile`, `false` for `--onedir`).
- **Artifacts:** Download the built package from the workflow run's **Artifacts** section (`CPU-Scheduler-Simulator-windows-onefile` or `CPU-Scheduler-Simulator-windows-onedir`).


