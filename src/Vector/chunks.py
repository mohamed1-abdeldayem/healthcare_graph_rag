
import json
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "processed" / "selected_diseases.json"
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "disease_chunks.json"


def load_diseases(file_path):
    """Load diseases from a JSON file."""

    with open(file_path, "r", encoding="utf-8") as file:
        diseases = json.load(file)

    return diseases


def create_chunks(diseases):
    """Convert disease sections into text chunks with metadata."""

    chunks = []

    for disease in diseases:

        disease_name = disease.get("title", "Unknown")
        disease_url = disease.get("url", "")
        language = disease.get("language", "Unknown")

        sections = disease.get("sections", [])

        for section in sections:

            heading = section.get("heading", "General Information")
            contents = section.get("content", [])

            # Combine section content into one text
            section_text = " ".join(contents).strip()

            if not section_text:
                continue

            chunk_text = (
                f"Disease: {disease_name}\n"
                f"Section: {heading}\n"
                f"{section_text}"
            )

            chunk = {
                "text": chunk_text,
                "metadata": {
                    "disease": disease_name,
                    "section": heading,
                    "url": disease_url,
                    "language": language
                }
            }

            chunks.append(chunk)

    return chunks


def save_chunks(chunks, file_path):
    """Save chunks into a JSON file."""

    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=4)


def main():

    diseases = load_diseases(INPUT_FILE)

    chunks = create_chunks(diseases)

    save_chunks(chunks, OUTPUT_FILE)

    print(f"Number of diseases: {len(diseases)}")
    print(f"Number of chunks: {len(chunks)}")
    print(f"Chunks saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

# uv run python src/vector/chunks.py