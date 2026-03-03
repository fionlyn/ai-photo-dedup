"""Core PhotoDedup class — the main API entry point."""

from __future__ import annotations

import logging
import time
from pathlib import Path

from send2trash import send2trash

from ai_photo_dedup.engines import BaseEngine, CLIPEngine, HashEngine, HybridEngine
from ai_photo_dedup.grouper import group_duplicates
from ai_photo_dedup.models import DuplicateGroup, ScanResult
from ai_photo_dedup.scanner import scan_directory

logger = logging.getLogger(__name__)


class PhotoDedup:
    """Main API for AI Photo Dedup.

    Usage:
        dedup = PhotoDedup(engine="hybrid", threshold=0.92)
        result = dedup.scan("/path/to/photos")
        dedup.clean(result.groups)
    """

    def __init__(
        self,
        engine: str | BaseEngine = "hash",
        threshold: float = 0.95,
        recursive: bool = True,
        min_size: int = 0,
        exclude_dirs: list[str] | None = None,
        workers: int | None = None,
        **engine_kwargs,
    ):
        if isinstance(engine, str):
            self.engine = self._create_engine(engine, **engine_kwargs)
        else:
            self.engine = engine

        self.threshold = threshold
        self.recursive = recursive
        self.min_size = min_size
        self.exclude_dirs = exclude_dirs
        self.workers = workers

    @staticmethod
    def _create_engine(name: str, **kwargs) -> BaseEngine:
        engines = {
            "hash": HashEngine,
            "clip": CLIPEngine,
            "hybrid": HybridEngine,
        }
        if name not in engines:
            raise ValueError(f"Unknown engine '{name}'. Choose from: {list(engines.keys())}")
        return engines[name](**kwargs)

    def scan(
        self,
        directory: str | Path,
        progress_callback=None,
    ) -> ScanResult:
        """Scan a directory and find duplicate groups.

        Args:
            directory: Path to scan for photos.
            progress_callback: Optional callback(current, total) for progress updates.

        Returns:
            ScanResult with groups, stats, and timing.
        """
        start = time.time()

        # Step 1: Discover and load photos
        photos = scan_directory(
            directory,
            recursive=self.recursive,
            min_size=self.min_size,
            exclude_dirs=self.exclude_dirs,
            workers=self.workers,
        )

        if len(photos) < 2:
            return ScanResult(
                groups=[],
                total_scanned=len(photos),
                total_duplicates=0,
                total_wasted_bytes=0,
                scan_time_seconds=time.time() - start,
                engine=self.engine.name,
            )

        # Step 2: Compute fingerprints
        logger.info(f"Computing fingerprints with {self.engine.name} engine...")
        self.engine.batch_fingerprint(photos)

        # Step 3: Group duplicates
        groups = group_duplicates(
            photos,
            engine=self.engine,
            threshold=self.threshold,
            progress_callback=progress_callback,
        )

        elapsed = time.time() - start
        total_dups = sum(len(g) - 1 for g in groups)
        total_wasted = sum(g.wasted_bytes for g in groups)

        return ScanResult(
            groups=groups,
            total_scanned=len(photos),
            total_duplicates=total_dups,
            total_wasted_bytes=total_wasted,
            scan_time_seconds=elapsed,
            engine=self.engine.name,
        )

    @staticmethod
    def clean(groups: list[DuplicateGroup], dry_run: bool = False) -> list[Path]:
        """Move duplicate photos to trash.

        Args:
            groups: Duplicate groups from scan().
            dry_run: If True, only return what would be removed.

        Returns:
            List of paths that were (or would be) trashed.
        """
        removed: list[Path] = []

        for group in groups:
            for dup in group.duplicates:
                removed.append(dup.path)
                if not dry_run:
                    try:
                        send2trash(str(dup.path))
                        logger.info(f"Trashed: {dup.path}")
                    except Exception as e:
                        logger.error(f"Failed to trash {dup.path}: {e}")

        return removed

    def export_report(self, result: ScanResult, output: str | Path, fmt: str = "json") -> None:
        """Export scan results to a file.

        Args:
            result: ScanResult from scan().
            output: Output file path.
            fmt: Format — "json" or "csv".
        """
        import json
        import csv

        output = Path(output)

        if fmt == "json":
            data = {
                "summary": {
                    "total_scanned": result.total_scanned,
                    "total_duplicates": result.total_duplicates,
                    "wasted_space": result.human_wasted,
                    "scan_time": f"{result.scan_time_seconds:.1f}s",
                    "engine": result.engine,
                },
                "groups": [
                    {
                        "best": str(g.best.path),
                        "duplicates": [
                            {
                                "path": str(d.path),
                                "similarity": round(d.similarity, 3),
                                "size": d.human_size,
                            }
                            for d in g.duplicates
                        ],
                    }
                    for g in result.groups
                ],
            }
            output.write_text(json.dumps(data, indent=2, ensure_ascii=False))

        elif fmt == "csv":
            with output.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["group_id", "status", "path", "similarity", "size", "resolution"])
                for i, g in enumerate(result.groups):
                    writer.writerow([
                        i, "keep", str(g.best.path), 1.0,
                        g.best.human_size, f"{g.best.width}x{g.best.height}"
                    ])
                    for d in g.duplicates:
                        writer.writerow([
                            i, "duplicate", str(d.path), round(d.similarity, 3),
                            d.human_size, f"{d.width}x{d.height}"
                        ])

        logger.info(f"Report exported to {output}")
