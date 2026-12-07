from src.Query_Router.QueryRoute import route_query

from src.graph.graph_retrieval import (
    retrieve_disease_info,
    find_shared_diseases,
    compare_diseases
)

from src.hybrid.hybrid_retrieval import hybrid_retrieve

from src.Vector.vector_search import search_chunks



def dispatch_query(question):

    # Step 1: Classify the question
    route = route_query(question)

    print("\n========== Query Routing ==========")
    print(route.model_dump_json(indent=4))

    # Step 2: Select retrieval function

    if route.intent == "disease_info":

        if not route.disease_name or not route.relation:
            return {"error": "Missing disease name or relation"}

        results = retrieve_disease_info(
            route.disease_name,
            route.relation
        )

    elif route.intent == "shared_diseases":

        if not route.disease_name:
            return {"error": "Missing disease name"}

        results = find_shared_diseases(
            route.disease_name
        )

    elif route.intent == "disease_comparison":

        if not route.disease_name or not route.second_disease_name:
            return {"error": "Missing disease names"}

        results = compare_diseases(
            route.disease_name,
            route.second_disease_name
        )

    elif route.intent == "semantic_search":

        results = search_chunks(
            question,
            top_k=3
        )

    elif route.intent == "hybrid_search":

        # No disease name is fine: hybrid_retrieve skips the graph
        # and still returns vector results.
        results = hybrid_retrieve(question, route)

    elif route.intent == "unknown":

        return {
            "intent": "unknown",
            "message": "Sorry, I can only answer healthcare-related questions."
        }

    else:
        return {
            "error": f"Unsupported intent: {route.intent}"
        }

    # Step 3: Return retrieved results

    return {
        "intent": route.intent,
        "retrieval_type": route.retrieval_type,
        "relation": route.relation,
        "results": results
    }



if __name__ == "__main__":

    question = input("\nEnter your question: ")

    results = dispatch_query(question)

    print("\n========== Retrieved Results ==========")

    for item in results.get("results", []):
        print("\n------------------------------")
        for key, value in item.items():
            print(f"{key}: {value}")

    if "message" in results:
        print(results["message"])

    if "error" in results:
        print(results["error"])
