"""Tests for data models."""

from pathlib import Path

from ai_photo_dedup.models import DuplicateGroup, PhotoInfo


def test_photo_info_basics():
    p = PhotoInfo(path=Path("/tmp/test.jpg"), file_size=1024, width=800, height=600)
    assert p.resolution == 480000
    assert p.filename == "test.jpg"
    assert "KB" in p.human_size or "B" in p.human_size


def test_photo_info_human_size():
    assert "B" in PhotoInfo(path=Path("x.jpg"), file_size=500).human_size
    assert "KB" in PhotoInfo(path=Path("x.jpg"), file_size=2048).human_size
    assert "MB" in PhotoInfo(path=Path("x.jpg"), file_size=5_000_000).human_size


def test_duplicate_group_best():
    p1 = PhotoInfo(path=Path("a.jpg"), quality_score=10)
    p2 = PhotoInfo(path=Path("b.jpg"), quality_score=50)
    p3 = PhotoInfo(path=Path("c.jpg"), quality_score=30)

    group = DuplicateGroup(photos=[p1, p2, p3])
    assert group.best is p2
    assert len(group.duplicates) == 2
    assert p2 not in group.duplicates


def test_duplicate_group_wasted_bytes():
    p1 = PhotoInfo(path=Path("a.jpg"), file_size=1000, quality_score=50)
    p2 = PhotoInfo(path=Path("b.jpg"), file_size=800, quality_score=10)
    p3 = PhotoInfo(path=Path("c.jpg"), file_size=600, quality_score=5)

    group = DuplicateGroup(photos=[p1, p2, p3])
    assert group.wasted_bytes == 1400  # 800 + 600
