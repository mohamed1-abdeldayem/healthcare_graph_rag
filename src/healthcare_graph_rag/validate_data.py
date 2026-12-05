import json
from pathlib import Path


input_path = Path("data/processed/extracted_entities.json")

with open(input_path, "r", encoding="utf-8") as file:
    data = json.load(file)


categories = [
    "symptoms",
    "risk_factors",
    "complications",
    "tests",
    "treatments",
]

total_entities = 0
invalid_entities = 0

for document in data:
    for category in categories:
        for entity in document[category]:
            total_entities += 1

            if not entity.get("name") or not entity.get("evidence"):
                invalid_entities += 1

                print(
                    "Invalid entity:",
                    document["disease"],
                    category,
                    entity,
                )


print("Total documents:", len(data))
print("Total entities:", total_entities)
print("Invalid entities:", invalid_entities)

documents_path = Path("data/processed/extraction_documents.json")

with open(documents_path, "r", encoding="utf-8") as file:
    source_documents = json.load(file)


source_lookup = {
    (doc["disease"], doc["section"]): doc["content"]
    for doc in source_documents
}

invalid_evidence = 0

for document in data:
    key = (document["disease"], document["section"])
    source_text = source_lookup.get(key, "")

    for category in categories:
        for entity in document[category]:
            if entity["evidence"] not in source_text:
                invalid_evidence += 1

                print(
                    "Evidence not found:",
                    document["disease"],
                    category,
                    entity["name"],
                )

print("Invalid evidence:", invalid_evidence)