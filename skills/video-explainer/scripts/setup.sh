#!/usr/bin/env bash
set -euo pipefail

# VideoExplainer idempotent environment bootstrapper
# Usage:
#   bash setup.sh [--with-kokoro] [--force-npm]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STARTER_PKG="$SKILL_DIR/templates/remotion-starter/package.json"

CACHE_ROOT="${VIDEO_EXPLAINER_CACHE:-$HOME/.cache/video-explainer}"
VENV_DIR="$CACHE_ROOT/venv"
RUNTIME_DIR="$CACHE_ROOT/remotion-runtime"

WITH_KOKORO=false
FORCE_NPM=false

for arg in "$@"; do
  case "$arg" in
    --with-kokoro) WITH_KOKORO=true ;;
    --force-npm) FORCE_NPM=true ;;
    -h|--help)
      echo "Usage: setup.sh [--with-kokoro] [--force-npm]"
      exit 0
      ;;
  esac
done

mkdir -p "$CACHE_ROOT" "$RUNTIME_DIR"

echo "==> [1/4] Checking ffmpeg..."
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "Installing ffmpeg via apt-get..."
    sudo apt-get update -qq
    sudo apt-get install -y -qq ffmpeg
  elif command -v brew >/dev/null 2>&1; then
    brew install ffmpeg
  else
    echo "ERROR: ffmpeg is required and no supported package manager (apt-get/brew) was found." >&2
    exit 1
  fi
fi

echo "==> [2/4] Setting up Python venv at $VENV_DIR..."
if [ ! -x "$VENV_DIR/bin/python" ]; then
  python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip -q
"$VENV_DIR/bin/pip" install -q "edge-tts>=7.0.0" "numpy>=1.26.0" "pillow>=10.0.0"

if [ "$WITH_KOKORO" = true ]; then
  echo "Installing optional offline TTS packages (kokoro-onnx, soundfile)..."
  "$VENV_DIR/bin/pip" install -q kokoro-onnx soundfile
fi

echo "==> [3/4] Caching Remotion runtime dependencies at $RUNTIME_DIR..."
if [ ! -f "$STARTER_PKG" ]; then
  echo "ERROR: Starter package.json not found at $STARTER_PKG" >&2
  exit 1
fi

NEED_NPM_INSTALL=false
if [ "$FORCE_NPM" = true ] || [ ! -d "$RUNTIME_DIR/node_modules/remotion" ]; then
  NEED_NPM_INSTALL=true
elif ! cmp -s "$STARTER_PKG" "$RUNTIME_DIR/package.json" 2>/dev/null; then
  NEED_NPM_INSTALL=true
fi

cp "$STARTER_PKG" "$RUNTIME_DIR/package.json"
if [ "$NEED_NPM_INSTALL" = true ]; then
  (
    cd "$RUNTIME_DIR"
    npm install --no-audit --no-fund
    ./node_modules/.bin/remotion browser ensure
  )
else
  echo "Remotion runtime cache already up to date."
fi

echo "==> [4/4] Detecting headless Chrome / Chromium..."
CHROME_BIN=""
for candidate in /usr/bin/google-chrome /usr/bin/chromium /usr/bin/chromium-browser /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome; do
  if [ -x "$candidate" ]; then
    CHROME_BIN="$candidate"
    break
  fi
done
if [ -z "$CHROME_BIN" ]; then
  CHROME_BIN="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
fi

FFMPEG_VER="$(ffmpeg -version | head -n 1)"
NODE_VER="$(node -v)"
PY_VER="$("$VENV_DIR/bin/python" --version)"
REMOTION_VER="$(node -e "console.log(require('$RUNTIME_DIR/node_modules/remotion/package.json').version)")"

echo ""
echo "=== VideoExplainer Setup Summary ==="
cat <<EOF
{
  "ffmpeg": "$FFMPEG_VER",
  "node": "$NODE_VER",
  "python_venv": "$VENV_DIR/bin/python ($PY_VER)",
  "remotion_runtime": "$RUNTIME_DIR (remotion $REMOTION_VER)",
  "chrome_executable": "${CHROME_BIN:-none (Remotion will download headless-shell on first render)}"
}
EOF
