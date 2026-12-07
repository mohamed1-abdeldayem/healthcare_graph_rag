
import chromadb
from pathlib import Path
import json

from sentence_transformers import SentenceTransformer


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "processed" / "disease_chunks.json"
CHROMA_PATH = BASE_DIR / "database" / "chroma_db"


# Load embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

model = SentenceTransformer(MODEL_NAME)


# Initialize ChromaDB
client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name="healthcare_chunks",
    metadata={"hnsw:space": "cosine"}
)


def load_chunks(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def store_embeddings(chunks):

    if not chunks:
        print("No chunks found.")
        return

    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True
    ).tolist()

    ids = [
        f"chunk_{i}"
        for i in range(len(chunks))
    ]

    metadatas = [
        chunk["metadata"]
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    print(f"Stored chunks: {collection.count()}")


def main():

    chunks = load_chunks(INPUT_FILE)

    store_embeddings(chunks)


if __name__ == "__main__":
    main()
