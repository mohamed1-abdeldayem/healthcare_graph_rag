"""Reciprocal Rank Fusion (RRF).

Each source gives a ranked list. An item's score is the sum of
1 / (k + rank) over every list it appears in, so items ranked high
(or found by several sources) rise to the top. Only ranks are used,
which lets us fuse graph results (no distance) with vector results.
"""

from typing import Any, Callable, Iterable


def reciprocal_rank_fusion(
    ranked_lists: Iterable[list],
    key: Callable[[Any], Any],
    k: int = 60,
    top_k: int | None = None,
) -> list:
    """
    ranked_lists: lists of items, each ordered best-first.
    key: function returning an identity for an item (equal keys = duplicates).
    k: smoothing constant (60 is the usual default).
    top_k: keep only the best N items (None = keep all).
    """
    scores: dict = {}
    items: dict = {}

    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            item_key = key(item)
            scores[item_key] = scores.get(item_key, 0.0) + 1.0 / (k + rank)
            items.setdefault(item_key, item)

    ordered = sorted(scores, key=scores.get, reverse=True)  # stable on ties
    fused = [items[item_key] for item_key in ordered]
    return fused[:top_k] if top_k is not None else fused
