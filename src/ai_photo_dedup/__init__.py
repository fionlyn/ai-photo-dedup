"""AI Photo Dedup — AI-Powered Duplicate & Similar Photo Cleaner."""

__version__ = "0.3.0"

from ai_photo_dedup.core import PhotoDedup
from ai_photo_dedup.models import DuplicateGroup, PhotoInfo

__all__ = ["PhotoDedup", "DuplicateGroup", "PhotoInfo"]
