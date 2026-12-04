"""Vercel Python Serverless Function entrypoint exposing the LexGuard FastAPI app."""

from pathlib import Path
import sys

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.main import app

__all__ = ["app"]
