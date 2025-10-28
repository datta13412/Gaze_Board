#!/bin/zsh
set -euo pipefail

# Resolve repo root and enter it so script works from anywhere
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

PREFERRED_PYTHONS=(python3.11 python3.12 python3)
SELECTED_PY=""
for py in ${PREFERRED_PYTHONS[@]}; do
  if command -v "$py" >/dev/null 2>&1; then
    SELECTED_PY="$(command -v "$py")"
    break
  fi
done

if [ -z "$SELECTED_PY" ]; then
  echo "[GazeTrack] Python 3.11+ not found. Install via Homebrew: brew install python@3.11"
  exit 1
fi

echo "[GazeTrack] Using Python: $SELECTED_PY"

# Create virtual environment if missing
NEED_NEW_VENV=0
if [ ! -d ".venv" ]; then
  NEED_NEW_VENV=1
else
  if [ -f ".venv/bin/python" ]; then
    VENV_VER=$(.venv/bin/python -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    HOST_VER=$($SELECTED_PY -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    if [ "$VENV_VER" != "$HOST_VER" ]; then
      echo "[GazeTrack] Existing venv uses Python $VENV_VER, switching to $HOST_VER"
      NEED_NEW_VENV=1
    fi
  else
    NEED_NEW_VENV=1
  fi
fi

if [ $NEED_NEW_VENV -eq 1 ]; then
  echo "[GazeTrack] Creating virtual environment (.venv) with $SELECTED_PY"
  # Try to remove existing venv; if it fails (files in use), move it aside instead
  if [ -d ".venv" ]; then
    if ! rm -rf .venv 2>/dev/null; then
      BKP_DIR=".venv.backup.$(date +%s)"
      echo "[GazeTrack] Could not fully remove existing venv, moving to $BKP_DIR"
      mv .venv "$BKP_DIR" || true
    fi
  fi
  "$SELECTED_PY" -m venv .venv
fi

# Activate venv
source .venv/bin/activate

echo "[GazeTrack] Ensuring build prerequisites"
# Xcode Command Line Tools (non-fatal if already installed)
if command -v xcode-select >/dev/null 2>&1; then
  xcode-select -p >/dev/null 2>&1 || xcode-select --install || true
fi
# Ensure CMake via Homebrew if available
if command -v brew >/dev/null 2>&1; then
  brew list cmake >/dev/null 2>&1 || brew install cmake || true
fi

# macOS/Apple Silicon build flags helpful for native wheels
export MACOSX_DEPLOYMENT_TARGET=${MACOSX_DEPLOYMENT_TARGET:-11.0}
export CMAKE_OSX_ARCHITECTURES=${CMAKE_OSX_ARCHITECTURES:-arm64}
export CMAKE_ARGS="-DCMAKE_POLICY_VERSION_MINIMUM=3.5 ${CMAKE_ARGS:-}"

echo "[GazeTrack] Upgrading build tooling"
python -m pip install --upgrade pip wheel setuptools

echo "[GazeTrack] Installing dependencies from requirements.txt"
pip install -r requirements.txt

echo "[GazeTrack] Launching demo (example.py)"
python example.py



# Resolve repo root and enter it so script works from anywhere
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

PREFERRED_PYTHONS=(python3.11 python3.12 python3)
SELECTED_PY=""
for py in ${PREFERRED_PYTHONS[@]}; do
  if command -v "$py" >/dev/null 2>&1; then
    SELECTED_PY="$(command -v "$py")"
    break
  fi
done

if [ -z "$SELECTED_PY" ]; then
  echo "[GazeTrack] Python 3.11+ not found. Install via Homebrew: brew install python@3.11"
  exit 1
fi

echo "[GazeTrack] Using Python: $SELECTED_PY"

# Create virtual environment if missing
NEED_NEW_VENV=0
if [ ! -d ".venv" ]; then
  NEED_NEW_VENV=1
else
  if [ -f ".venv/bin/python" ]; then
    VENV_VER=$(.venv/bin/python -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    HOST_VER=$($SELECTED_PY -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    if [ "$VENV_VER" != "$HOST_VER" ]; then
      echo "[GazeTrack] Existing venv uses Python $VENV_VER, switching to $HOST_VER"
      NEED_NEW_VENV=1
    fi
  else
    NEED_NEW_VENV=1
  fi
fi

if [ $NEED_NEW_VENV -eq 1 ]; then
  echo "[GazeTrack] Creating virtual environment (.venv) with $SELECTED_PY"
  # Try to remove existing venv; if it fails (files in use), move it aside instead
  if [ -d ".venv" ]; then
    if ! rm -rf .venv 2>/dev/null; then
      BKP_DIR=".venv.backup.$(date +%s)"
      echo "[GazeTrack] Could not fully remove existing venv, moving to $BKP_DIR"
      mv .venv "$BKP_DIR" || true
    fi
  fi
  "$SELECTED_PY" -m venv .venv
fi

# Activate venv
source .venv/bin/activate

echo "[GazeTrack] Ensuring build prerequisites"
# Xcode Command Line Tools (non-fatal if already installed)
if command -v xcode-select >/dev/null 2>&1; then
  xcode-select -p >/dev/null 2>&1 || xcode-select --install || true
fi
# Ensure CMake via Homebrew if available
if command -v brew >/dev/null 2>&1; then
  brew list cmake >/dev/null 2>&1 || brew install cmake || true
fi

# macOS/Apple Silicon build flags helpful for native wheels
export MACOSX_DEPLOYMENT_TARGET=${MACOSX_DEPLOYMENT_TARGET:-11.0}
export CMAKE_OSX_ARCHITECTURES=${CMAKE_OSX_ARCHITECTURES:-arm64}
export CMAKE_ARGS="-DCMAKE_POLICY_VERSION_MINIMUM=3.5 ${CMAKE_ARGS:-}"

echo "[GazeTrack] Upgrading build tooling"
python -m pip install --upgrade pip wheel setuptools

echo "[GazeTrack] Installing dependencies from requirements.txt"
pip install -r requirements.txt

echo "[GazeTrack] Launching demo (example.py)"
python example.py



# Resolve repo root and enter it so script works from anywhere
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

PREFERRED_PYTHONS=(python3.11 python3.12 python3)
SELECTED_PY=""
for py in ${PREFERRED_PYTHONS[@]}; do
  if command -v "$py" >/dev/null 2>&1; then
    SELECTED_PY="$(command -v "$py")"
    break
  fi
done

if [ -z "$SELECTED_PY" ]; then
  echo "[GazeTrack] Python 3.11+ not found. Install via Homebrew: brew install python@3.11"
  exit 1
fi

echo "[GazeTrack] Using Python: $SELECTED_PY"

# Create virtual environment if missing
NEED_NEW_VENV=0
if [ ! -d ".venv" ]; then
  NEED_NEW_VENV=1
else
  if [ -f ".venv/bin/python" ]; then
    VENV_VER=$(.venv/bin/python -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    HOST_VER=$($SELECTED_PY -c 'import sys; print("%d.%d"%sys.version_info[:2])')
    if [ "$VENV_VER" != "$HOST_VER" ]; then
      echo "[GazeTrack] Existing venv uses Python $VENV_VER, switching to $HOST_VER"
      NEED_NEW_VENV=1
    fi
  else
    NEED_NEW_VENV=1
  fi
fi

if [ $NEED_NEW_VENV -eq 1 ]; then
  echo "[GazeTrack] Creating virtual environment (.venv) with $SELECTED_PY"
  # Try to remove existing venv; if it fails (files in use), move it aside instead
  if [ -d ".venv" ]; then
    if ! rm -rf .venv 2>/dev/null; then
      BKP_DIR=".venv.backup.$(date +%s)"
      echo "[GazeTrack] Could not fully remove existing venv, moving to $BKP_DIR"
      mv .venv "$BKP_DIR" || true
    fi
  fi
  "$SELECTED_PY" -m venv .venv
fi

# Activate venv
source .venv/bin/activate

echo "[GazeTrack] Ensuring build prerequisites"
# Xcode Command Line Tools (non-fatal if already installed)
if command -v xcode-select >/dev/null 2>&1; then
  xcode-select -p >/dev/null 2>&1 || xcode-select --install || true
fi
# Ensure CMake via Homebrew if available
if command -v brew >/dev/null 2>&1; then
  brew list cmake >/dev/null 2>&1 || brew install cmake || true
fi

# macOS/Apple Silicon build flags helpful for native wheels
export MACOSX_DEPLOYMENT_TARGET=${MACOSX_DEPLOYMENT_TARGET:-11.0}
export CMAKE_OSX_ARCHITECTURES=${CMAKE_OSX_ARCHITECTURES:-arm64}
export CMAKE_ARGS="-DCMAKE_POLICY_VERSION_MINIMUM=3.5 ${CMAKE_ARGS:-}"

echo "[GazeTrack] Upgrading build tooling"
python -m pip install --upgrade pip wheel setuptools

echo "[GazeTrack] Installing dependencies from requirements.txt"
pip install -r requirements.txt

echo "[GazeTrack] Launching demo (example.py)"
python example.py

