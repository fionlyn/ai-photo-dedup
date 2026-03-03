"""Tests for the hash engine."""

import tempfile
from pathlib import Path

import pytest
from PIL import Image

from ai_photo_dedup.engines.hash_engine import HashEngine
from ai_photo_dedup.models import PhotoInfo


@pytest.fixture
def sample_images(tmp_path):
    """Create sample test images."""
    images = {}

    # Original image (red square)
    img1 = Image.new("RGB", (200, 200), color=(255, 0, 0))
    p1 = tmp_path / "original.jpg"
    img1.save(p1, quality=95)
    images["original"] = p1

    # Near-duplicate (slightly different shade)
    img2 = Image.new("RGB", (200, 200), color=(254, 1, 1))
    p2 = tmp_path / "near_dup.jpg"
    img2.save(p2, quality=90)
    images["near_dup"] = p2

    # Resized copy
    img3 = img1.resize((100, 100))
    p3 = tmp_path / "resized.jpg"
    img3.save(p3, quality=85)
    images["resized"] = p3

    # Completely different image (blue square)
    img4 = Image.new("RGB", (200, 200), color=(0, 0, 255))
    p4 = tmp_path / "different.jpg"
    img4.save(p4, quality=95)
    images["different"] = p4

    return images


def _make_photo(path):
    img = Image.open(path)
    return PhotoInfo(
        path=path,
        file_size=path.stat().st_size,
        width=img.width,
        height=img.height,
    )


def test_hash_engine_fingerprint(sample_images):
    engine = HashEngine(hash_size=8)
    photo = _make_photo(sample_images["original"])
    engine.compute_fingerprint(photo)
    assert photo.hash_value != ""
    assert "|" in photo.hash_value  # multiple hash algorithms


def test_hash_engine_identical_similarity(sample_images):
    engine = HashEngine(hash_size=8)
    p1 = _make_photo(sample_images["original"])
    p2 = _make_photo(sample_images["original"])
    engine.compute_fingerprint(p1)
    engine.compute_fingerprint(p2)
    sim = engine.similarity(p1, p2)
    assert sim == 1.0


def test_hash_engine_near_duplicate(sample_images):
    engine = HashEngine(hash_size=8)
    p1 = _make_photo(sample_images["original"])
    p2 = _make_photo(sample_images["near_dup"])
    engine.compute_fingerprint(p1)
    engine.compute_fingerprint(p2)
    sim = engine.similarity(p1, p2)
    assert sim > 0.8  # should be very similar


def test_hash_engine_different(sample_images):
    engine = HashEngine(hash_size=8)
    p1 = _make_photo(sample_images["original"])
    p2 = _make_photo(sample_images["different"])
    engine.compute_fingerprint(p1)
    engine.compute_fingerprint(p2)
    sim = engine.similarity(p1, p2)
    assert sim < 0.9  # should be quite different
