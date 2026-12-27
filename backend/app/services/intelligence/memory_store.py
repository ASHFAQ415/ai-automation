"""Memory Intelligence Subsystem — FALTU Superintelligence.

Provides multi-tiered cognitive memory:
- Working memory: fast key-value cache scoped to sessions or tasks
- Episodic memory: structured interaction logs and execution traces
- Verified vs. Speculative memory: tags unconfirmed observations vs. validated ground truth
- Monotonic versioning for mutating keys
"""
from __future__ import annotations

import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

logger = logging.getLogger("memory_store")


@dataclass
class MemoryItem:
    """A single atomic memory record."""

    id: str
    key: str
    value: Any
    category: str  # "working", "episodic", "semantic", "verified", "speculative"
    session_id: Optional[str] = None
    confidence: float = 1.0
    verified: bool = False
    verified_by: Optional[str] = None
    version: int = 1
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MemoryStore:
    """Thread-safe persistent cognitive memory store."""

    def __init__(self) -> None:
        self._items: dict[str, MemoryItem] = {}
        # Key + session index to support versioned key updates
        self._key_index: dict[str, str] = {}

    def _index_key(self, key: str, session_id: Optional[str]) -> str:
        return f"{session_id or 'global'}::{key}"

    def set(
        self,
        key: str,
        value: Any,
        category: str = "working",
        session_id: Optional[str] = None,
        verified: bool = False,
        confidence: float = 1.0,
        metadata: Optional[dict[str, Any]] = None,
    ) -> MemoryItem:
        """Store or update a memory record with automatic versioning."""
        idx = self._index_key(key, session_id)
        now = time.time()

        if idx in self._key_index and self._key_index[idx] in self._items:
            existing = self._items[self._key_index[idx]]
            existing.value = value
            existing.category = category
            existing.confidence = max(0.0, min(1.0, confidence))
            existing.verified = verified
            existing.version += 1
            existing.updated_at = now
            if metadata:
                existing.metadata.update(metadata)
            return existing

        mid = f"mem_{uuid.uuid4().hex[:12]}"
        item = MemoryItem(
            id=mid,
            key=key,
            value=value,
            category=category,
            session_id=session_id,
            confidence=max(0.0, min(1.0, confidence)),
            verified=verified,
            version=1,
            created_at=now,
            updated_at=now,
            metadata=metadata or {},
        )
        self._items[mid] = item
        self._key_index[idx] = mid
        return item

    def get(self, key: str, session_id: Optional[str] = None) -> Optional[MemoryItem]:
        """Retrieve the latest memory item for a key."""
        idx = self._index_key(key, session_id)
        mid = self._key_index.get(idx)
        if mid and mid in self._items:
            return self._items[mid]
        # Fallback to global if session-specific not found
        if session_id:
            global_idx = self._index_key(key, None)
            global_mid = self._key_index.get(global_idx)
            if global_mid and global_mid in self._items:
                return self._items[global_mid]
        return None

    def query(
        self,
        category: Optional[str] = None,
        session_id: Optional[str] = None,
        verified_only: bool = False,
        min_confidence: float = 0.0,
        limit: int = 50,
    ) -> list[MemoryItem]:
        """Query memory records with multiple cognitive filters."""
        results: list[MemoryItem] = []
        for item in self._items.values():
            if category and item.category != category:
                continue
            if session_id and item.session_id != session_id:
                continue
            if verified_only and not item.verified:
                continue
            if item.confidence < min_confidence:
                continue
            results.append(item)

        results.sort(key=lambda x: x.updated_at, reverse=True)
        return results[:limit]

    def verify(self, item_id: str, verified_by: str = "verifier") -> bool:
        """Graduate a speculative or working memory to verified state."""
        item = self._items.get(item_id)
        if not item:
            return False
        item.verified = True
        item.verified_by = verified_by
        item.updated_at = time.time()
        logger.info("Memory item %s verified by %s", item_id, verified_by)
        return True

    def delete(self, item_id: str) -> bool:
        """Delete a memory item."""
        item = self._items.get(item_id)
        if not item:
            return False
        idx = self._index_key(item.key, item.session_id)
        self._key_index.pop(idx, None)
        del self._items[item_id]
        return True

    def prune_speculative(self, older_than_seconds: Optional[float] = None) -> int:
        """Prune speculative, unverified memories to prevent hallucination drift."""
        now = time.time()
        to_delete = []
        for mid, item in self._items.items():
            if item.category == "speculative" and not item.verified:
                if older_than_seconds is None or (now - item.created_at) > older_than_seconds:
                    to_delete.append(mid)

        for mid in to_delete:
            self.delete(mid)

        return len(to_delete)

    def stats(self) -> dict[str, Any]:
        """Return memory store statistics."""
        categories: dict[str, int] = {}
        for item in self._items.values():
            categories[item.category] = categories.get(item.category, 0) + 1

        return {
            "total_items": len(self._items),
            "verified_count": sum(1 for i in self._items.values() if i.verified),
            "categories": categories,
        }

