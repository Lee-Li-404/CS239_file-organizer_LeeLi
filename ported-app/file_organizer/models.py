"""Model adapter — re-exports the shared OpenAI-compatible client."""

from __future__ import annotations

from .common.models import OpenAIModel, RequestPacer

__all__ = ["OpenAIModel", "RequestPacer"]
