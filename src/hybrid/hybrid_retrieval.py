"""Hybrid retrieval: Neo4j graph + ChromaDB vectors, fused with RRF.

Run a quick manual test from the project root:
    uv run python -m src.hybrid.hybrid_retrieval
"""

from src.graph.graph_retrieval import DISEASE_INFO_QUERIES, retrieve_disease_info
from src.hybrid.rrf import reciprocal_rank_fusion
from src.Query_Router.QueryRoute import route_query
from src.Vector.vector_search import search_chunks


def _graph_ranked(disease_name: str | None, per_relation: int) -> list:
    """Graph records for every relation, interleaved so each relation is represented."""
    if not disease_name:
        return []

    per_relation_rows = []
    for relation in DISEASE_INFO_QUERIES:
        try:
            rows = retrieve_disease_info(disease_name, relation)[:per_relation]
        except Exception as exc:  # Neo4j down, bad name...
            print(f"Graph retrieval failed for '{relation}': {exc}")
            rows = []
        per_relation_rows.append([{**row, "relation": relation} for row in rows])

    # Round-robin: first item of every relation, then the second, and so on.
    ranked = []
    for i in range(per_relation):
        for rows in per_relation_rows:
            if i < len(rows):
                ranked.append(rows[i])
    return ranked


def _vector_ranked(question: str, vector_k: int) -> list:
    try:
        return search_chunks(question, top_k=vector_k)  # already best-first
    except Exception as exc:
        print(f"Vector retrieval failed: {exc}")
        return []


def _item_key(item: dict):
    """Identity used to remove duplicates."""
    if "text" in item:
        return ("chunk", " ".join(str(item["text"]).split()))
    return ("graph", item.get("disease"), item.get("relation"), item.get("information"))


def hybrid_retrieve(
    question: str,
    route=None,
    top_k: int = 12,
    vector_k: int = 5,
    per_relation: int = 5,
) -> list:
    """
    Returns one fused list mixing graph records and vector chunks.
    Graph records carry a "relation" field (symptoms, risk_factors, ...).
    If one source returns nothing, the other still works.
    """
    if route is None:
        route = route_query(question)

    graph_list = _graph_ranked(getattr(route, "disease_name", None), per_relation)
    vector_list = _vector_ranked(question, vector_k)

    return reciprocal_rank_fusion(
        [graph_list, vector_list],
        key=_item_key,
        top_k=top_k,
    )


def main():
    question = input("\nEnter your question: ")
    results = hybrid_retrieve(question)

    print(f"\n========== Hybrid Results ({len(results)}) ==========")
    for item in results:
        print("\n------------------------------")
        for key, value in item.items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
