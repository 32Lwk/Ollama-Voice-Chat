#!/bin/sh
# Download Piper Japanese model from https://huggingface.co/rhasspy/piper-voices
# Usage: ./scripts/download_piper_model.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL_DIR="$ROOT/models/ja_JP"
mkdir -p "$MODEL_DIR"
cd "$MODEL_DIR"

# Check voices.json for exact paths: https://huggingface.co/rhasspy/piper-voices/blob/main/voices.json
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main"
# Japanese path may vary - try common structure
curl -f -L -o ja_JP-medium.onnx "$BASE/ja/ja_JP/medium/ja_JP-medium.onnx" 2>/dev/null || \
curl -f -L -o ja_JP-medium.onnx "$BASE/ja_JP/medium/ja_JP-medium.onnx" 2>/dev/null || \
echo "Manual: Download from https://huggingface.co/rhasspy/piper-voices and place .onnx and .onnx.json in $MODEL_DIR"
curl -f -L -o ja_JP-medium.onnx.json "$BASE/ja/ja_JP/medium/ja_JP-medium.onnx.json" 2>/dev/null || true

echo "Models in $MODEL_DIR"
