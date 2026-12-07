"""
Main Pipeline:
Question -> Routing -> Retrieval -> Context Building -> Answer Generation

Used by the Streamlit UI (app.py) and terminal runner.
Both use the same pipeline.
"""

import time
import logging

from src.generation.answer_generator import generate_answer
from src.generation.context_builder import build_context
from src.Query_Router.dispatcher import dispatch_query


# =========================
# Logging Configuration
# =========================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


# =========================
# Retry Configuration
# =========================

TRANSIENT = (
    "503",
    "UNAVAILABLE",
    "429",
    "RESOURCE_EXHAUSTED",
    "SSL",
    "EOF",
    "timed out",
    "Connection reset"
)


def _with_retry(fn, *args, attempts=5, delay=3):
    """
    Retry temporary failures.

    Waits:
    3, 6, 9, 12 seconds between attempts.
    """

    for attempt in range(attempts):

        try:
            logger.info(
                "Executing %s | Attempt %s/%s",
                fn.__name__,
                attempt + 1,
                attempts
            )

            return fn(*args)

        except Exception as exc:

            retryable = any(
                marker.lower() in str(exc).lower()
                for marker in TRANSIENT
            )

            if not retryable or attempt == attempts - 1:

                logger.exception(
                    "%s failed. Retryable=%s",
                    fn.__name__,
                    retryable
                )

                raise

            wait = delay * (attempt + 1)

            logger.warning(
                "%s failed temporarily: %s | Retrying in %s seconds",
                fn.__name__,
                exc,
                wait
            )

            time.sleep(wait)


# =========================
# Main Pipeline
# =========================

def answer_question(question: str) -> dict:
    """
    Run the complete RAG pipeline.

    Returns:
        question
        result
        intent
        retrieval_type
        context
    """

    start_time = time.time()

    logger.info("=" * 60)
    logger.info("New question received")
    logger.info("Question: %s", question)

    try:

        # 1. Query Routing + Retrieval
        logger.info("Step 1: Starting query routing and retrieval")

        dispatched = _with_retry(
            dispatch_query,
            question
        )

        intent = dispatched.get("intent", "-")
        retrieval_type = dispatched.get("retrieval_type", "-")
        results = dispatched.get("results") or []

        logger.info(
            "Retrieval completed | Intent=%s | Type=%s | Results=%s",
            intent,
            retrieval_type,
            len(results)
        )

        # 2. Context Building
        logger.info("Step 2: Building context")

        context_data = build_context(dispatched) if "results" in dispatched else {}
        context = context_data.get("text", "")

        logger.info(
            "Context building completed | Context length=%s characters",
            len(context)
        )

        # 3. Answer Generation
        logger.info("Step 3: Generating answer")

        result = generate_answer(
            question,
            dispatched
        )

        logger.info("Answer generation completed")

        # 4. Final Result
        elapsed_time = round(time.time() - start_time, 2)

        logger.info(
            "Pipeline completed successfully | Duration=%s seconds",
            elapsed_time
        )

        logger.info("=" * 60)

        return {
            "question": question,
            "result": result,
            "intent": intent,
            "retrieval_type": retrieval_type,
            "context": context,
        }

    except Exception as exc:

        elapsed_time = round(time.time() - start_time, 2)

        logger.exception(
            "Pipeline failed | Duration=%s seconds | Error=%s",
            elapsed_time,
            exc
        )

        logger.info("=" * 60)

        return {
            "question": question,
            "result": {
                "answer": "Sorry, something went wrong while processing your question.",
                "sources": [],
                "insufficient_context": True,
                "status": "error",
            },
            "intent": "-",
            "retrieval_type": "-",
            "context": "",
        }


# =========================
# Terminal Runner
# =========================

def main():

    question = input("\nEnter your question: ").strip()

    if not question:
        logger.warning("Empty question received")
        print("Please enter a valid question.")
        return

    out = answer_question(question)
    result = out["result"]

    print("\n========== Answer ==========")
    print(result["answer"])

    print("\n========== Sources ==========")

    for source in result.get("sources", []):

        print(
            f"- {source.get('name', 'Unknown source')}: "
            f"{source.get('url', 'No URL')}"
        )

    if not result.get("sources"):
        print("(No sources available)")

    print("\n========== Pipeline Info ==========")
    print(f"Intent: {out['intent']}")
    print(f"Retrieval Type: {out['retrieval_type']}")
    print(f"Status: {result.get('status', 'unknown')}")


if __name__ == "__main__":
    main()
