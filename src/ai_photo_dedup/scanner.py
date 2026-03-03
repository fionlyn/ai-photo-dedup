"""File scanner — discovers and loads photo metadata."""

from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

from ai_photo_dedup.models import PhotoInfo

logger = logging.getLogger(__name__)

# Supported image extensions
IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".tif",
    ".webp", ".heic", ".heif", ".raw", ".cr2", ".nef", ".arw",
    ".dng", ".orf", ".rw2", ".sr2", ".pef",
}


def scan_directory(
    directory: str | Path,
    recursive: bool = True,
    min_size: int = 0,
    exclude_dirs: list[str] | None = None,
    workers: int | None = None,
) -> list[PhotoInfo]:
    """Scan a directory for image files and load metadata.

    Args:
        directory: Path to scan.
        recursive: Whether to scan subdirectories.
        min_size: Minimum file size in bytes.
        exclude_dirs: Directory names to skip.
        workers: Number of parallel workers for metadata loading.

    Returns:
        List of PhotoInfo objects with metadata populated.
    """
    directory = Path(directory).expanduser().resolve()
    exclude_dirs = set(exclude_dirs or [])
    exclude_dirs.update({".git", "__pycache__", "node_modules", ".Trash"})

    if not directory.is_dir():
        raise FileNotFoundError(f"Directory not found: {directory}")

    logger.info(f"Scanning {directory} (recursive={recursive})...")

    # Discover image files
    image_paths: list[Path] = []

    if recursive:
        for root, dirs, files in os.walk(directory):
            # Filter excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith(".")]
            for f in files:
                fp = Path(root) / f
                if fp.suffix.lower() in IMAGE_EXTENSIONS and fp.stat().st_size >= min_size:
                    image_paths.append(fp)
    else:
        for fp in directory.iterdir():
            if fp.is_file() and fp.suffix.lower() in IMAGE_EXTENSIONS:
                if fp.stat().st_size >= min_size:
                    image_paths.append(fp)

    logger.info(f"Found {len(image_paths)} image files.")

    # Load metadata in parallel
    workers = workers or min(os.cpu_count() or 4, 8)
    photos: list[PhotoInfo] = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(_load_photo_info, p): p for p in image_paths}
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                photos.append(result)

    logger.info(f"Loaded metadata for {len(photos)} photos.")
    return photos


def _load_photo_info(path: Path) -> PhotoInfo | None:
    """Load metadata for a single image file."""
    try:
        stat = path.stat()
        info = PhotoInfo(path=path, file_size=stat.st_size)

        with Image.open(path) as img:
            info.width, info.height = img.size
            # Extract EXIF if available
            exif_data = {}
            if hasattr(img, "_getexif") and img._getexif():
                raw_exif = img._getexif()
                if raw_exif:
                    for k, v in raw_exif.items():
                        if isinstance(v, (str, int, float)):
                            exif_data[k] = v
            info.exif = exif_data

        # Compute quality score
        info.quality_score = _compute_quality_score(info)
        return info

    except Exception as e:
        logger.debug(f"Skipping {path}: {e}")
        return None


def _compute_quality_score(info: PhotoInfo) -> float:
    """Compute a quality score for ranking which photo to keep.

    Higher is better. Considers resolution, file size, and EXIF completeness.
    """
    score = 0.0

    # Resolution (normalized, max ~50MP)
    resolution = info.width * info.height
    score += min(resolution / 50_000_000, 1.0) * 40

    # File size (normalized, max ~50MB)
    score += min(info.file_size / 50_000_000, 1.0) * 30

    # EXIF completeness
    exif_score = min(len(info.exif) / 20, 1.0) * 15
    score += exif_score

    # Prefer common "original" indicators
    name = info.path.name.lower()
    if "original" in name or "raw" in info.path.suffix.lower():
        score += 10
    elif "copy" in name or "edited" in name:
        score -= 5

    # Prefer larger dimensions (not just resolution, but aspect ratio sanity)
    if info.width > 0 and info.height > 0:
        ratio = max(info.width, info.height) / min(info.width, info.height)
        if ratio < 3:  # reasonable aspect ratio
            score += 5

    return score
