
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]
CHROMA_PATH = BASE_DIR / "database" / "chroma_db"


# Load embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# lazey load the model to avoid unnecessary loading during pipeline execution
model = None

def get_model():
    global model
    if model is None:
        print(f"Loading embedding model: {MODEL_NAME}")
        model = SentenceTransformer(MODEL_NAME)
        print("Model loaded successfully.")
    return model

# Connect to ChromaDB
client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_collection(
    name="healthcare_chunks"
)

def clean_query(query):
    query = query.strip()
    query = " ".join(query.split())
    return query

def search_chunks(question, top_k=3):
    """Retrieve the most relevant chunks for a question."""
    embedding_model = get_model()
    # Convert question into embedding
    question_embedding = embedding_model.encode(
        clean_query(question),
        normalize_embeddings=True
    ).tolist()

    # Search in ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(top_k, collection.count())
    )

    retrieved_chunks = []

    for i in range(len(results["ids"][0])):

        chunk = {
            "text": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        }

        retrieved_chunks.append(chunk)

    return retrieved_chunks


def main():

    question = input("Enter your question: ")

    results = search_chunks(question, top_k=3)

    print("\nRetrieved Results:\n")

    for i, result in enumerate(results, start=1):

        print(f"\nResult {i}")
        print(f"Disease: {result['metadata']['disease']}")
        print(f"Section: {result['metadata']['section']}")
        print(f"Distance: {result['distance']:.4f}")
        print(f"Text: {result['text']}")


if __name__ == "__main__":
    main()
# uv run python .\src\vector\vector_search.py