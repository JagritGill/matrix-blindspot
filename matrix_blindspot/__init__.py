"""Audit two-axis coverage of declared observations without running jobs."""

from .model import ManifestError, audit

__all__ = ["ManifestError", "audit"]
