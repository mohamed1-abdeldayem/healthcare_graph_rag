
import json
from pathlib import Path


input_path = Path("data/processed/selected_diseases.json")
output_path = Path("data/processed/extraction_documents.json")


with open(input_path, "r", encoding="utf-8") as file:
    diseases = json.load(file)


documents = []

for disease in diseases:
    for section in disease.get("sections", []):

        content = "\n".join(section.get("content", []))
        lines = content.split("\n")

        unique_lines = list(dict.fromkeys(
            line.strip()
            for line in lines
            if line.strip()
        ))

        content = "\n".join(unique_lines)

        if not content.strip():
            continue

        document = {
            "disease": disease["title"],
            "section": section["heading"],
            "content": content,
            "source_name": "MedlinePlus",
            "source_url": disease["url"]
        }

        documents.append(document)


output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(documents, file, ensure_ascii=False, indent=4)


print("Total diseases:", len(diseases))
print("Total documents:", len(documents))
print("Output saved to:", output_path)


for document in documents:
    lines = document["content"].split("\n")

    unique_lines = list(dict.fromkeys(
        line.strip()
        for line in lines
        if line.strip()
    ))

    if len(unique_lines) != len([line for line in lines if line.strip()]):
        print(
            "Duplicates found:",
            document["disease"],
            "|",
            document["section"]
        )