"""Data models for ai-photo-dedup."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class PhotoInfo:
    """Information about a single photo file."""

    path: Path
    file_size: int = 0
    width: int = 0
    height: int = 0
    hash_value: str = ""
    embedding: Any = None  # numpy array when using CLIP
    quality_score: float = 0.0
    similarity: float = 0.0  # similarity to the group's best photo
    exif: dict = field(default_factory=dict)

    @property
    def resolution(self) -> int:
        return self.width * self.height

    @property
    def filename(self) -> str:
        return self.path.name

    @property
    def human_size(self) -> str:
        """Return human-readable file size."""
        size = self.file_size
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"

    def __repr__(self) -> str:
        return f"PhotoInfo({self.filename}, {self.human_size}, {self.width}x{self.height})"


@dataclass
class DuplicateGroup:
    """A group of similar/duplicate photos."""

    photos: list[PhotoInfo] = field(default_factory=list)
    _best: PhotoInfo | None = None

    @property
    def best(self) -> PhotoInfo:
        """Return the highest quality photo in the group."""
        if self._best:
            return self._best
        if not self.photos:
            raise ValueError("Empty group")
        return max(self.photos, key=lambda p: p.quality_score)

    @property
    def duplicates(self) -> list[PhotoInfo]:
        """Return all photos except the best one."""
        best = self.best
        return [p for p in self.photos if p is not best]

    @property
    def wasted_bytes(self) -> int:
        """Bytes that would be freed by removing duplicates."""
        return sum(p.file_size for p in self.duplicates)

    def __len__(self) -> int:
        return len(self.photos)

    def __repr__(self) -> str:
        return f"DuplicateGroup({len(self.photos)} photos, best={self.best.filename})"


@dataclass
class ScanResult:
    """Result of a dedup scan."""

    groups: list[DuplicateGroup]
    total_scanned: int
    total_duplicates: int
    total_wasted_bytes: int
    scan_time_seconds: float
    engine: str

    @property
    def human_wasted(self) -> str:
        size = self.total_wasted_bytes
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
