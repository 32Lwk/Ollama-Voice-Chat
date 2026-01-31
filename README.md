# Ollama Voice Chat

Ollama を使ったリアルタイム音声チャットツール。Web アプリとして動作します。

## Phase 2 機能

- **プロファイリング**: `/api/profiler/stats` で STT/LLM/TTS の処理時間を確認
- **Rust STT**（オプション）: `rust/whisper-stt` をビルドすると高速 STT を使用

## 必要な環境

- Python 3.9+
- Ollama（ローカルで起動済み）
- ffmpeg
- マイク・スピーカー

## セットアップ

### 1. 依存関係のインストール

```bash
cd "ollama chat"
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
```

### 2. Ollama の準備

```bash
ollama serve   # 別ターミナルで
ollama pull llama3.2
```

### 3. Piper 音声モデルのダウンロード

日本語の場合:

```bash
mkdir -p models/ja_JP
# https://huggingface.co/rhasspy/piper-voices からモデルをダウンロード
# 例: ja_JP-medium.onnx と ja_JP-medium.onnx.json を models/ja_JP/ に配置
```

### 4. 環境変数（オプション）

`.env` または環境変数で設定可能: `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `END_PHRASES`, `SILENCE_DURATION_MS`, `CORS_ORIGINS`

### 5. 起動

```bash
cd "ollama chat"
PYTHONPATH=. uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

ブラウザで http://localhost:8000 を開き、「スタート」を押してマイク許可を行ってください。

## 低スペック PC 向け推奨設定

### Ollama モデル

- **量子化**: `Q4_K_M` 等の軽量量子化版を推奨
- **メモリ目安**:
  - 4GB RAM: 7B 以下（例: `llama3.2:3b`, `phi3:mini`）
  - 8GB RAM: 13B 以下（例: `llama3.2`）
  - 16GB+: 大きなモデルも可能

```bash
ollama pull llama3.2:3b   # 軽量
ollama pull phi3:mini     # 4GB 向け
```

### faster-whisper

`backend/config.py` で `WHISPER_MODEL` を変更:

- `tiny`: 最速・低精度
- `base`: バランス
- `small`: 精度重視
- `medium` / `large`: 高精度・重い

## ブラウザ対応

- **Chrome / Edge / Firefox**: フル機能（Web VAD、ストリーミング）
- **Safari**: Web VAD が非対応の可能性あり。その場合は「押して話す」モードを使用

## Rust STT（オプション・高速化）

```bash
cd rust/whisper-stt
cargo build --release
# モデルを ~/.cache/whisper/ に配置するか、引数で指定
# 例: ./target/release/whisper-stt /path/to/ggml-base.bin < audio.pcm
```

ビルド後、Python は自動的に Rust バイナリを検出して使用します。

## Docker

```bash
docker-compose up --build
# ホストのOllamaに接続: OLLAMA_BASE_URL=http://host.docker.internal:11434
```

## プロジェクト構造

```
ollama chat/
├── backend/
│   ├── main.py          # FastAPI エントリ
│   ├── config.py        # 設定
│   ├── services/        # STT, LLM, TTS, VAD, Memory
│   └── websocket/       # WebSocket ハンドラ
├── frontend/            # 静的ファイル
├── schemas/             # JSON Schema
├── models/              # Piper 音声モデル
├── rust/
│   └── whisper-stt/     # Rust STT（オプション）
└── README.md
```

## ライセンス

MIT
