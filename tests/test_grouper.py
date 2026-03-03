"""Tests for the grouping algorithm."""

from pathlib import Path

from ai_photo_dedup.engines.base import BaseEngine
from ai_photo_dedup.grouper import UnionFind, group_duplicates
from ai_photo_dedup.models import PhotoInfo


class MockEngine(BaseEngine):
    """Mock engine that uses a predefined similarity matrix."""

    name = "mock"

    def __init__(self, similarities: dict[tuple[int, int], float]):
        self.similarities = similarities
        self._photos_map = {}

    def compute_fingerprint(self, photo: PhotoInfo) -> None:
        photo.hash_value = str(id(photo))

    def similarity(self, a: PhotoInfo, b: PhotoInfo) -> float:
        key = (id(a), id(b))
        rev_key = (id(b), id(a))
        return self.similarities.get(key, self.similarities.get(rev_key, 0.0))


def test_union_find():
    uf = UnionFind(5)
    uf.union(0, 1)
    uf.union(2, 3)
    uf.union(1, 3)

    assert uf.find(0) == uf.find(1) == uf.find(2) == uf.find(3)
    assert uf.find(4) != uf.find(0)


def test_group_duplicates_basic():
    photos = [
        PhotoInfo(path=Path(f"photo_{i}.jpg"), quality_score=i * 10)
        for i in range(4)
    ]

    # Make (0,1) and (2,3) similar
    sims = {
        (id(photos[0]), id(photos[1])): 0.98,
        (id(photos[2]), id(photos[3])): 0.96,
    }
    engine = MockEngine(sims)

    groups = group_duplicates(photos, engine, threshold=0.95)
    assert len(groups) == 2


def test_group_duplicates_transitive():
    photos = [
        PhotoInfo(path=Path(f"photo_{i}.jpg"), quality_score=i * 10)
        for i in range(3)
    ]

    # A~B and B~C => {A, B, C}
    sims = {
        (id(photos[0]), id(photos[1])): 0.97,
        (id(photos[1]), id(photos[2])): 0.96,
    }
    engine = MockEngine(sims)

    groups = group_duplicates(photos, engine, threshold=0.95)
    assert len(groups) == 1
    assert len(groups[0].photos) == 3


def test_group_duplicates_no_matches():
    photos = [
        PhotoInfo(path=Path(f"photo_{i}.jpg"), quality_score=i * 10)
        for i in range(3)
    ]
    engine = MockEngine({})  # no similarities
    groups = group_duplicates(photos, engine, threshold=0.95)
    assert len(groups) == 0
