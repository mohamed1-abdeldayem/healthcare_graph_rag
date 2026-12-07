import os
import time

from dotenv import load_dotenv
from google import genai

from src.generation.context_builder import build_context

load_dotenv()

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")  # confirm in Google AI Studio
NO_ANSWER_MARKER = "INSUFFICIENT_CONTEXT"

# Temporary failures worth retrying (busy model, rate limit, dropped connection)
RETRY_MARKERS = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED",
                 "SSL", "EOF", "timed out", "Connection reset")
MAX_ATTEMPTS = 4

INSUFFICIENT_MESSAGE = (
    "I don't have enough information in the retrieved medical sources "
    "to answer this question reliably."
)

PROMPT = """You are a healthcare information assistant.
Answer the user's question using ONLY the medical context below.

Rules:
1. Use only the provided context. Do not add outside medical facts.
2. If the context cannot answer the question, reply with exactly: {marker}
3. Explain in simple language; keep important medical terms.
4. "Recorded only for X" means only that the knowledge graph has no such record
   for the other disease. Never claim the other disease does not have it.
5. Do not diagnose the user or recommend treatment for them.
6. Do not write URLs or a sources list; sources are added separately.
7. Do not add definitions, examples or explanations that are not in the context.
8. In comparison contexts, similar wordings are already grouped into one sign.
   Present each group as a single item and do not split it again.
9. When documents are provided, use their wording to say whether an item is a
   usual symptom, appears only in severe cases, or is a warning sign. Mention
   this briefly instead of listing it as a usual symptom.
10. Keep comparison answers short, and do not add cautions, notes or facts
    that are not in the context.
User question:
{question}

Medical context:
{context}
"""

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def _call_gemini(prompt: str):
    """Call Gemini, retrying temporary failures with growing waits (2s, 4s, 8s)."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            return _get_client().models.generate_content(
                model=MODEL_NAME, contents=prompt
            )
        except Exception as exc:
            retryable = any(marker in str(exc) for marker in RETRY_MARKERS)
            if not retryable or attempt == MAX_ATTEMPTS - 1:
                raise
            wait = 2 ** (attempt + 1)
            print(f"Gemini is busy, retrying in {wait}s...")
            time.sleep(wait)


def _response(answer, sources=None, insufficient=False, status="ok"):
    return {
        "answer": answer,
        "sources": sources or [],
        "insufficient_context": insufficient,
        "status": status,  # ok | insufficient | out_of_scope | error
    }


def generate_answer(question: str, dispatch_result: dict) -> dict:
    # Cases the dispatcher already decided
    if dispatch_result.get("intent") == "unknown":
        return _response(dispatch_result.get("message", ""),
                         insufficient=True, status="out_of_scope")
    if "error" in dispatch_result:
        return _response(dispatch_result["error"], insufficient=True, status="error")

    ctx = build_context(dispatch_result)
    print("\n========== DEBUG CONTEXT ==========")
    print(ctx["text"])

    print("\n========== DEBUG SOURCES ==========")
    print(ctx["sources"])

    print("\n========== HAS EVIDENCE ==========")
    print(ctx["has_evidence"])
    if not ctx["has_evidence"]:
        return _response(dispatch_result.get("message", ""), insufficient=True, status="insufficient")

    prompt = PROMPT.format(marker=NO_ANSWER_MARKER, question=question, context=ctx["text"])
    try:
        response = _call_gemini(prompt)
        print("\n========== GEMINI RAW RESPONSE ==========")
        print(repr(response.text))
    except Exception as exc:  # still failing after retries, or a non-temporary error
        print(f"Gemini call failed: {exc}")
        return _response(dispatch_result.get("message", ""), insufficient=True, status="error")

    answer = (response.text or "").strip()
    if not answer or NO_ANSWER_MARKER in answer:
        return _response(
        dispatch_result.get("message", ""),
        sources=ctx["sources"],
        insufficient=True,
        status="insufficient"
      )

    return _response(answer, sources=ctx["sources"])


def main():
    from src.pipeline import answer_question

    question = input("\nEnter your question: ")
    result = answer_question(question)["result"]
    print("\n========== Answer ==========")
    print(result["answer"])
    print("\nSources:")
    for s in result["sources"]:
        print(f"- {s['name']}: {s['url']}")
    if not result["sources"]:
        print("(none available)")


if __name__ == "__main__":
    main()