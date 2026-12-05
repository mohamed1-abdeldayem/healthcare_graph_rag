import os

from google import genai

from healthcare_graph_rag.schemas import DiseaseExtraction
import json
from pathlib import Path
import time
from dotenv import load_dotenv

load_dotenv()

input_path = Path("data/processed/extraction_documents.json")

with open(input_path, "r", encoding="utf-8") as file:
    documents = json.load(file)

print("Total documents:", len(documents))
print("First document:")
print(json.dumps(documents[0], ensure_ascii=False, indent=2))

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

output_path = Path("data/processed/extracted_entities.json")

with open(output_path, "r", encoding="utf-8") as file:
    results = json.load(file)

completed = {
    (item["disease"], item["section"])
    for item in results
}

remaining_documents = [
    document
    for document in documents
    if (document["disease"], document["section"]) not in completed
]

print("Completed documents:", len(completed))
print("Remaining documents:", len(remaining_documents))


for index, document in enumerate(remaining_documents, start=1):

    print(
        f"Processing {index}/{len(documents)}: "
        f"{document['disease']} - {document['section']}"
    )

    prompt = f"""
    You are a medical information extraction system.

    Extract medical entities from the source document.

    Disease: {document['disease']}
    Section: {document['section']}

    Source document:
    {document['content']}

    Rules:
    1. Extract only information explicitly stated in the document.
    2. Every entity must include exact supporting evidence copied from the document.
    3. Do not use external medical knowledge.
    4. If a category has no information, return an empty list.
    5. Symptoms must be actual signs or symptoms experienced by the patient.
    6. Risk factors must be factors explicitly associated with increased disease risk.
    7. Complications must be medical conditions explicitly described as complications.
    8. Tests must be diagnostic or screening tests.
    9. Treatments must be medications, procedures, or management methods explicitly mentioned.
    10. Do not classify disease attacks or flare-ups as symptoms unless explicitly identified as symptoms.
    11. Do not duplicate the same entity within a category.
    12. Preserve the medical meaning of the source.
    14. Evidence must be a complete, exact sentence or phrase copied directly from the source document.
    15. Never use an entity name alone as evidence unless it is an exact, meaningful phrase from the source.
    16. Do not extract emergency instructions, such as calling emergency services, as treatments.
    17. Do not paraphrase, shorten, or rewrite evidence.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": DiseaseExtraction,
            },
        )

        result = DiseaseExtraction.model_validate_json(response.text)

        result.disease = document["disease"]
        result.source_name = document["source_name"]
        result.source_url = document["source_url"]

        result_data = result.model_dump()
        result_data["section"] = document["section"]

        results.append(result_data)

        output_path = Path("data/processed/extracted_entities.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(results, file, ensure_ascii=False, indent=4)

        print("Extraction successful")

    except Exception as error:
        print("Extraction failed:", error)

    time.sleep(5)


output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(results, file, ensure_ascii=False, indent=4)


print("\nExtraction completed.")
print("Successful documents:", len(results))
print("Output saved to:", output_path)


with open(output_path, "r", encoding="utf-8") as file:
    results = json.load(file)


completed = {
    (item["disease"], item.get("section"))
    for item in results
}

failed_documents = [
    document
    for document in documents
    if (document["disease"], document["section"]) not in completed
]

print("Completed documents:", len(completed))
print("Remaining documents:", len(failed_documents))

for document in failed_documents:
    print(
        document["disease"],
        "-",
        document["section"]
    )