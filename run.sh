#!/bin/sh
cd "$(dirname "$0")"
export PYTHONPATH=.
exec python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
