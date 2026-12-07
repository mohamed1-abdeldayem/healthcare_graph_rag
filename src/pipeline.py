"""Single entry point: question -> routing -> retrieval -> answer.

Used by the Streamlit UI (app.py) and the terminal runner, so both
behave exactly the same.
"""

import time

from src.generation.answer_generator import generate_answer
from src.generation.context_builder import build_context
from src.Query_Router.dispatcher import dispatch_query
from src.Vector.vector_search import search_chunks

# Graph-only routes return no source URLs, so we add a few document
# excerpts for the diseases involved. This gives the model text evidence
# and gives the user real source links.
GRAPH_ONLY_INTENTS = {"disease_comparison", "shared_diseases"}
CHUNKS_PER_DISEASE = 2
MAX_DISEASES = 2

# Temporary failures worth retrying (busy model, rate limit, dropped connection)
TRANSIENT = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED",
             "SSL", "EOF", "timed out", "Connection reset")


def _with_retry(fn, *args, attempts=5, delay=3):
    """Call fn, retrying temporary failures: waits 3s, 6s, 9s, 12s."""
    for attempt in range(attempts):
        try:
            return fn(*args)
        except Exception as exc:
            retryable = any(marker in str(exc) for marker in TRANSIENT)
            if attempt == attempts - 1 or not retryable:
                raise
            wait = delay * (attempt + 1)
            print(f"Service busy, retrying in {wait}s...")
            time.sleep(wait)


def _disease_names(dispatched: dict) -> list:
    names = []
    for record in dispatched.get("results") or []:
        if not isinstance(record, dict):
            continue
        if "disease1" in record:  # comparison
            names += [record.get("disease1"), record.get("disease2")]
        elif "related_disease" in record:  # shared symptoms
            names.append(record.get("disease"))
    unique = []
    for name in names:
        if name and name not in unique:
            unique.append(name)
    return unique[:MAX_DISEASES]


def _supporting_chunks(disease: str) -> list:
    try:
        chunks = search_chunks(f"{disease} symptoms", top_k=8)
    except Exception as exc:
        print(f"Supporting search failed for '{disease}': {exc}")
        return []
    own = [c for c in chunks if (c.get("metadata") or {}).get("disease") == disease]
    return own[:CHUNKS_PER_DISEASE]


def _add_supporting_documents(dispatched: dict) -> tuple:
    """Returns (dispatch_result, was_enriched)."""
    if dispatched.get("intent") not in GRAPH_ONLY_INTENTS:
        return dispatched, False

    extra = []
    for disease in _disease_names(dispatched):
        extra += _supporting_chunks(disease)
    if not extra:
        return dispatched, False

    enriched = {**dispatched, "results": list(dispatched["results"]) + extra}
    return enriched, True


def answer_question(question: str) -> dict:
    """Never raises. Returns everything the UI or terminal needs."""
    try:
        dispatched = _with_retry(dispatch_query, question)
        dispatched, enriched = _add_supporting_documents(dispatched)

        result = generate_answer(question, dispatched)
        context = build_context(dispatched)["text"] if "results" in dispatched else ""

        return {
            "question": question,
            "result": result,  # answer, sources, insufficient_context, status
            "intent": dispatched.get("intent", "-"),
            "retrieval_type": dispatched.get("retrieval_type", "-"),
            "context": context,
            "enriched": enriched,
        }
    except Exception as exc:  # Neo4j down, Chroma missing, Gemini quota...
        return {
            "question": question,
            "result": {
                "answer": f"Could not run the pipeline: {exc}",
                "sources": [],
                "insufficient_context": True,
                "status": "error",
            },
            "intent": "-",
            "retrieval_type": "-",
            "context": "",
            "enriched": False,
        }


def main():
    question = input("\nEnter your question: ")
    out = answer_question(question)
    result = out["result"]

    print("\n========== Answer ==========")
    print(result["answer"])
    print("\nSources:")
    for source in result["sources"]:
        print(f"- {source['name']}: {source['url']}")
    if not result["sources"]:
        print("(none available)")


if __name__ == "__main__":
    main()
