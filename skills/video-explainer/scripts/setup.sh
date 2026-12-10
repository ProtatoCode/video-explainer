#!/usr/bin/env bash
set -euo pipefail

# VideoExplainer v2 idempotent environment bootstrapper
# Usage:
#   bash setup.sh [--no-kokoro] [--force-npm]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STARTER_PKG="$SKILL_DIR/templates/remotion-starter/package.json"

CACHE_ROOT="${VIDEO_EXPLAINER_CACHE:-$HOME/.cache/video-explainer}"
VENV_DIR="$CACHE_ROOT/venv"
RUNTIME_DIR="$CACHE_ROOT/remotion-runtime"
KOKORO_DIR="$CACHE_ROOT/kokoro"

WITH_KOKORO=true
FORCE_NPM=false

for arg in "$@"; do
  case "$arg" in
    --no-kokoro) WITH_KOKORO=false ;;
    --with-kokoro) WITH_KOKORO=true ;;
    --force-npm) FORCE_NPM=true ;;
    -h|--help)
      echo "Usage: setup.sh [--no-kokoro] [--force-npm]"
      exit 0
      ;;
  esac
done

mkdir -p "$CACHE_ROOT" "$RUNTIME_DIR" "$KOKORO_DIR"

echo "==> [1/5] Checking ffmpeg and espeak-ng..."
NEED_FFMPEG=false
NEED_ESPEAK=false
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  NEED_FFMPEG=true
fi
if [ "$WITH_KOKORO" = true ] && ! command -v espeak-ng >/dev/null 2>&1 && ! command -v espeak >/dev/null 2>&1; then
  NEED_ESPEAK=true
fi

if [ "$NEED_FFMPEG" = true ] || [ "$NEED_ESPEAK" = true ]; then
  if command -v apt-get >/dev/null 2>&1; then
    echo "Installing system audio packages via apt-get..."
    sudo apt-get update -qq
    PKGS=()
    [ "$NEED_FFMPEG" = true ] && PKGS+=(ffmpeg)
    [ "$NEED_ESPEAK" = true ] && PKGS+=(espeak-ng)
    sudo apt-get install -y -qq "${PKGS[@]}"
  elif command -v brew >/dev/null 2>&1; then
    [ "$NEED_FFMPEG" = true ] && brew install ffmpeg
    [ "$NEED_ESPEAK" = true ] && brew install espeak-ng
  else
    echo "ERROR: ffmpeg and espeak-ng are required and no supported package manager (apt-get/brew) was found." >&2
    exit 1
  fi
fi

echo "==> [2/5] Setting up Python venv at $VENV_DIR..."
if [ ! -x "$VENV_DIR/bin/python" ]; then
  python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip -q
"$VENV_DIR/bin/pip" install -q "edge-tts>=7.0.0" "numpy>=1.26.0" "pillow>=10.0.0"

if [ "$WITH_KOKORO" = true ]; then
  echo "Installing Kokoro-82M + faster-whisper alignment stack..."
  "$VENV_DIR/bin/pip" install -q "kokoro-onnx>=0.6.1" "soundfile>=0.12.1" "faster-whisper>=1.1.0"
fi

echo "==> [3/5] Caching Kokoro-82M weights at $KOKORO_DIR..."
if [ "$WITH_KOKORO" = true ]; then
  BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
  if [ ! -s "$KOKORO_DIR/kokoro-v1.0.onnx" ]; then
    echo "Downloading kokoro-v1.0.onnx (~310MB)..."
    curl -fL --progress-bar "$BASE_URL/kokoro-v1.0.onnx" -o "$KOKORO_DIR/kokoro-v1.0.onnx.tmp"
    mv "$KOKORO_DIR/kokoro-v1.0.onnx.tmp" "$KOKORO_DIR/kokoro-v1.0.onnx"
  else
    echo "kokoro-v1.0.onnx already cached."
  fi
  if [ ! -s "$KOKORO_DIR/voices-v1.0.bin" ]; then
    echo "Downloading voices-v1.0.bin (~26MB)..."
    curl -fL --progress-bar "$BASE_URL/voices-v1.0.bin" -o "$KOKORO_DIR/voices-v1.0.bin.tmp"
    mv "$KOKORO_DIR/voices-v1.0.bin.tmp" "$KOKORO_DIR/voices-v1.0.bin"
  else
    echo "voices-v1.0.bin already cached."
  fi
fi

echo "==> [4/5] Caching Remotion runtime dependencies at $RUNTIME_DIR..."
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

echo "==> [5/5] Detecting headless Chrome / Chromium..."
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
KOKORO_OK="false"
[ -s "$KOKORO_DIR/kokoro-v1.0.onnx" ] && [ -s "$KOKORO_DIR/voices-v1.0.bin" ] && KOKORO_OK="true"

echo ""
echo "=== VideoExplainer Setup Summary ==="
cat <<EOF
{
  "ffmpeg": "$FFMPEG_VER",
  "node": "$NODE_VER",
  "python_venv": "$VENV_DIR/bin/python ($PY_VER)",
  "kokoro_weights_cached": $KOKORO_OK,
  "remotion_runtime": "$RUNTIME_DIR (remotion $REMOTION_VER)",
  "chrome_executable": "${CHROME_BIN:-none (Remotion headless-shell)}"
}
EOF
