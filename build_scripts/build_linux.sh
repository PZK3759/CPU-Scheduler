#!/usr/bin/env bash
set -euo pipefail

# Resolve project root regardless of where the script is invoked from
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

# Prefer project .venv Python if present and no venv is currently active
if [[ -z "${VIRTUAL_ENV:-}" && -x "${PROJECT_ROOT}/.venv/bin/python" ]]; then
    PYTHON_BIN="${PROJECT_ROOT}/.venv/bin/python"
else
    PYTHON_BIN="python3"
fi

echo "==> Using Python: $(${PYTHON_BIN} --version)"

if ! "${PYTHON_BIN}" -m PyInstaller --version >/dev/null 2>&1; then
    echo "==> PyInstaller not found. Installing pyinstaller..."
    "${PYTHON_BIN}" -m pip install pyinstaller
fi

echo "==> Building Linux executable with PyInstaller..."
"${PYTHON_BIN}" -m PyInstaller \
    --noconfirm \
    --clean \
    --windowed \
    --onefile \
    --name "CPU-Scheduler-Simulator" \
    --paths "${PROJECT_ROOT}" \
    --add-data "${PROJECT_ROOT}/src/styles/theme.qss:src/styles" \
    --workpath "build/linux" \
    --specpath "build/linux" \
    --distpath "dist/linux" \
    "${PROJECT_ROOT}/src/main.py"

echo "==> Build complete: ${PROJECT_ROOT}/dist/linux/CPU-Scheduler-Simulator"
