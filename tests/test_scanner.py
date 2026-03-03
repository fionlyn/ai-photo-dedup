"""Tests for the file scanner."""

from pathlib import Path

import pytest
from PIL import Image

from ai_photo_dedup.scanner import scan_directory


@pytest.fixture
def photo_dir(tmp_path):
    """Create a directory with test images."""
    # Create some images
    for name, color in [("a.jpg", "red"), ("b.png", "blue"), ("c.jpg", "green")]:
        img = Image.new("RGB", (100, 100), color=color)
        img.save(tmp_path / name)

    # Create a subdirectory with more images
    subdir = tmp_path / "sub"
    subdir.mkdir()
    img = Image.new("RGB", (50, 50), color="yellow")
    img.save(subdir / "d.jpg")

    # Create a non-image file
    (tmp_path / "notes.txt").write_text("not an image")

    return tmp_path


def test_scan_finds_images(photo_dir):
    photos = scan_directory(photo_dir, recursive=True)
    assert len(photos) == 4


def test_scan_non_recursive(photo_dir):
    photos = scan_directory(photo_dir, recursive=False)
    assert len(photos) == 3  # excludes subdir


def test_scan_loads_metadata(photo_dir):
    photos = scan_directory(photo_dir, recursive=False)
    for p in photos:
        assert p.width > 0
        assert p.height > 0
        assert p.file_size > 0
        assert p.quality_score > 0


def test_scan_empty_dir(tmp_path):
    photos = scan_directory(tmp_path)
    assert len(photos) == 0


def test_scan_nonexistent_dir():
    with pytest.raises(FileNotFoundError):
        scan_directory("/nonexistent/path/abc123")
