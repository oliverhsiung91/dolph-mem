#!/usr/bin/env python3
"""ChromaDB-backed observation storage with semantic search.

Stores structured observations in a local ChromaDB instance.
Uses all-MiniLM-L6-v2 embedding model (runs fully locally, no API key needed).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

# Default model: all-MiniLM-L6-v2 (English-focused, works partially for Chinese)
# For better Chinese support, install sentence-transformers and switch to
# paraphrase-multilingual-MiniLM-L12-v2 (see docs)
_embedding_fn = DefaultEmbeddingFunction()

# Observation types (must match memory_maintain.py)
OBS_TYPES: dict[str, str] = {
    "feature":   "\U0001f7e3",
    "bugfix":    "\U0001f534",
    "discovery": "\U0001f535",
    "decision":  "\u2696\ufe0f",
    "change":    "\u2705",
    "refactor":  "\U0001f504",
}


@dataclass
class Observation:
    id: int
    type: str
    title: str
    session_id: str
    timestamp: str
    narrative: str = ""
    facts: list[str] | None = None
    concepts: list[str] | None = None
    files_read: list[str] | None = None
    files_modified: list[str] | None = None


class ObsStore:
    """ChromaDB-backed observation store with semantic search."""

    def __init__(self, db_path: Path):
        self._db_path = db_path
        self._client = chromadb.PersistentClient(path=str(db_path))
        self._collection = self._client.get_or_create_collection(
            "observations",
            embedding_function=_embedding_fn,
        )

    # ── CRUD ──────────────────────────────────────────────────────────────

    def add(self, obs: Observation) -> int:
        """Add an observation to the store. Returns the observation ID."""
        doc_id = str(obs.id)
        searchable = self._build_searchable_text(obs)
        metadata = self._obs_to_metadata(obs)

        self._collection.upsert(
            ids=[doc_id],
            documents=[searchable],
            metadatas=[metadata],
        )
        return obs.id

    def get(self, ids: list[int]) -> list[Observation]:
        """Get observations by IDs."""
        if not ids:
            return []
        str_ids = [str(i) for i in ids]
        try:
            result = self._collection.get(ids=str_ids, include=["documents", "metadatas"])
        except Exception:
            return []
        return self._results_to_observations(result)

    def get_all(self, limit: int = 1000) -> list[Observation]:
        """Get all observations, sorted by timestamp desc."""
        try:
            result = self._collection.get(
                include=["documents", "metadatas"],
                limit=limit,
            )
        except Exception:
            return []
        observations = self._results_to_observations(result)
        observations.sort(key=lambda o: (o.timestamp, o.id), reverse=True)
        return observations

    def search(
        self,
        query: str,
        limit: int = 20,
        obs_type: str | None = None,
        date_start: str | None = None,
        date_end: str | None = None,
    ) -> list[dict]:
        """Hybrid search: semantic first, keyword fallback if no results.
        Returns list of dicts with id, type, title, distance, time, tokens."""
        # Step 1: Semantic search
        results = self._semantic_search(query, limit, obs_type, date_start, date_end)
        if results:
            return results

        # Step 2: Keyword fallback when semantic returns nothing
        return self._keyword_search(query, limit, obs_type, date_start, date_end)

    def _semantic_search(self, query: str, limit: int, obs_type: str | None,
                         date_start: str | None, date_end: str | None) -> list[dict]:
        """ChromaDB vector similarity search."""
        if self.count() == 0:
            return []
        where_filter = self._build_where_filter(obs_type, date_start, date_end)
        kwargs: dict = {
            "query_texts": [query],
            "n_results": min(limit, self.count()),
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            kwargs["where"] = where_filter

        try:
            result = self._collection.query(**kwargs)
        except Exception:
            return []

        if not result["ids"] or not result["ids"][0]:
            return []

        entries = []
        for i, doc_id in enumerate(result["ids"][0]):
            meta = result["metadatas"][0][i] if result["metadatas"] else {}
            doc = result["documents"][0][i] if result["documents"] else ""
            dist = result["distances"][0][i] if result["distances"] else 0.0
            emoji = OBS_TYPES.get(meta.get("type", ""), "?")
            entries.append({
                "id": int(doc_id),
                "type": emoji,
                "type_name": meta.get("type", ""),
                "title": meta.get("title", ""),
                "time": meta.get("timestamp", "")[:16] if meta.get("timestamp") else "",
                "distance": round(dist, 4),
                "tokens": max(1, len(doc) // 4),
            })
        return entries

    def _keyword_search(self, query: str, limit: int, obs_type: str | None,
                        date_start: str | None, date_end: str | None) -> list[dict]:
        """Fallback keyword search when semantic search returns nothing."""
        all_obs = self.get_all()
        query_lower = query.lower()
        matched = []
        for o in all_obs:
            if obs_type and o.type != obs_type:
                continue
            if date_start and o.timestamp < date_start:
                continue
            if date_end and o.timestamp > date_end:
                continue
            searchable = f"{o.title} {o.narrative} {' '.join(o.facts or [])} {' '.join(o.concepts or [])}"
            if query_lower in searchable.lower():
                emoji = OBS_TYPES.get(o.type, "?")
                all_text = f"{o.title} {o.narrative}"
                matched.append({
                    "id": o.id,
                    "type": emoji,
                    "type_name": o.type,
                    "title": o.title,
                    "time": o.timestamp[:16] if o.timestamp else "",
                    "distance": -1,  # keyword match, not semantic
                    "tokens": max(1, len(all_text) // 4),
                })
        return matched[:limit]

    def timeline(
        self,
        anchor_id: int,
        depth_before: int = 3,
        depth_after: int = 3,
    ) -> dict:
        """Get observations surrounding an anchor ID."""
        all_obs = self.get_all()
        anchor_idx = None
        for i, o in enumerate(all_obs):
            if o.id == anchor_id:
                anchor_idx = i
                break

        if anchor_idx is None:
            return {"anchor_id": anchor_id, "error": "Observation not found", "results": []}

        start = max(0, anchor_idx - depth_before)
        end = min(len(all_obs), anchor_idx + depth_after + 1)
        window = all_obs[start:end]

        results = []
        for o in window:
            emoji = OBS_TYPES.get(o.type, "?")
            summary = o.narrative[:200] + ("..." if len(o.narrative) > 200 else "") if o.narrative else ""
            results.append({
                "id": o.id,
                "type": emoji,
                "type_name": o.type,
                "title": o.title,
                "time": o.timestamp[:16] if o.timestamp else "",
                "summary": summary,
                "facts_count": len(o.facts or []),
                "files_count": len((o.files_read or []) + (o.files_modified or [])),
            })
        return {
            "anchor_id": anchor_id,
            "anchor_title": all_obs[anchor_idx].title if anchor_idx < len(all_obs) else "",
            "window_size": len(window),
            "results": results,
        }

    def delete(self, ids: list[int]) -> int:
        """Delete observations by IDs. Returns count deleted."""
        if not ids:
            return 0
        str_ids = [str(i) for i in ids]
        try:
            self._collection.delete(ids=str_ids)
            return len(str_ids)
        except Exception:
            return 0

    def count(self) -> int:
        """Return total observation count."""
        try:
            return self._collection.count()
        except Exception:
            return 0

    def next_id(self) -> int:
        """Get the next available observation ID using a file-based counter.
        More efficient than scanning all observations."""
        counter_path = self._db_path / ".next_id"
        try:
            current = int(counter_path.read_text().strip()) if counter_path.exists() else 0
        except (ValueError, OSError):
            current = 0
        next_val = current + 1
        try:
            counter_path.parent.mkdir(parents=True, exist_ok=True)
            counter_path.write_text(str(next_val))
        except OSError:
            pass
        return next_val

    # ── Internal helpers ──────────────────────────────────────────────────

    def _build_searchable_text(self, obs: Observation) -> str:
        """Build the text that gets embedded for search."""
        parts = [obs.title]
        if obs.narrative:
            parts.append(obs.narrative)
        if obs.facts:
            parts.extend(obs.facts)
        if obs.concepts:
            parts.extend(obs.concepts)
        return "\n".join(parts)

    def _obs_to_metadata(self, obs: Observation) -> dict:
        """Convert Observation to chromadb-compatible metadata dict.
        ChromaDB metadata values must be str, int, float, or bool."""
        return {
            "type": obs.type,
            "title": obs.title[:500],
            "narrative": (obs.narrative or "")[:2000],  # store directly, avoid str.replace reconstruction
            "session_id": obs.session_id or "",
            "timestamp": obs.timestamp or "",
            "facts": " | ".join(obs.facts or []),
            "concepts": " | ".join(obs.concepts or []),
            "files_read": ", ".join(obs.files_read or []),
            "files_modified": ", ".join(obs.files_modified or []),
        }

    def _results_to_observations(self, result: dict) -> list[Observation]:
        """Convert chromadb get/query results back to Observation objects."""
        observations = []
        ids = result.get("ids", [])
        metas = result.get("metadatas", [{}] * len(ids)) or [{}] * len(ids)

        for i, doc_id in enumerate(ids):
            meta = metas[i] if i < len(metas) else {}
            title = meta.get("title", "")
            narrative = meta.get("narrative", "")  # read directly from metadata

            # Parse pipe-separated fields back to lists
            facts_str = meta.get("facts", "")
            concepts_str = meta.get("concepts", "")
            files_read_str = meta.get("files_read", "")
            files_modified_str = meta.get("files_modified", "")

            observations.append(Observation(
                id=int(doc_id),
                type=meta.get("type", "change"),
                title=title,
                session_id=meta.get("session_id", ""),
                timestamp=meta.get("timestamp", ""),
                narrative=narrative,
                facts=[f.strip() for f in facts_str.split(" | ") if f.strip()] if facts_str else None,
                concepts=[c.strip() for c in concepts_str.split(" | ") if c.strip()] if concepts_str else None,
                files_read=[f.strip() for f in files_read_str.split(",") if f.strip()] if files_read_str else None,
                files_modified=[f.strip() for f in files_modified_str.split(",") if f.strip()] if files_modified_str else None,
            ))
        return observations

    def _build_where_filter(
        self,
        obs_type: str | None,
        date_start: str | None,
        date_end: str | None,
    ) -> dict | None:
        """Build chromadb where filter from search parameters."""
        conditions = []
        if obs_type:
            conditions.append({"type": obs_type})
        if date_start:
            conditions.append({"timestamp": {"$gte": date_start}})
        if date_end:
            conditions.append({"timestamp": {"$lte": date_end}})
        if not conditions:
            return None
        if len(conditions) == 1:
            return conditions[0]
        return {"$and": conditions}
