"""Vercel Python Serverless Function entrypoint exposing FastAPI app."""

from backend.main import app

__all__ = ["app"]
