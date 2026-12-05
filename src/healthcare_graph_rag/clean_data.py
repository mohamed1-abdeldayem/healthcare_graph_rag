
import json
from pathlib import Path
from bs4 import BeautifulSoup


input_path = Path("data/processed/health_topics.json")

with open(input_path, "r", encoding="utf-8") as file:
    data = json.load(file)


target_diseases = [
    "Diabetes Type 2",
    "High Blood Pressure",
    "Asthma",
    "Coronary Artery Disease",
    "Chronic Kidney Disease",
    "Pneumonia",
    "Hypothyroidism",
    "COPD",
    "Heart Failure",
    "Stroke",
]


selected_data = [
    item for item in data
    if item.get("language") == "English"
    and item.get("title") in target_diseases
]



def extract_sections(html):
    soup = BeautifulSoup(html, "html.parser")

    sections = []
    current_section = {
        "heading": "Introduction",
        "content": []
    }

    elements = soup.find_all(
        ["h1", "h2", "h3", "h4", "p", "ul", "ol"]
    )

    for element in elements:

        if element.name in ["h1", "h2", "h3", "h4"]:

            if current_section["content"]:
                sections.append(current_section)

            current_section = {
                "heading": element.get_text(" ", strip=True),
                "content": []
            }

        elif element.name in ["p", "ul", "ol"]:

            # Skip paragraphs that contain a list
            if element.name == "p" and element.find(["ul", "ol"]):
                continue

            if element.name == "p":
                text = element.get_text(" ", strip=True)

                if text:
                    current_section["content"].append(text)

            else:
                for li in element.find_all("li", recursive=False):
                    text = li.get_text(" ", strip=True)

                    if text:
                        current_section["content"].append(text)

    if current_section["content"]:
        sections.append(current_section)

    return sections


for item in selected_data:
    item["sections"] = extract_sections(
        item.get("summary", "")
    )


output_path = Path("data/processed/selected_diseases.json")
output_path.parent.mkdir(parents=True, exist_ok=True)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(
        selected_data,
        file,
        ensure_ascii=False,
        indent=4
    )


print("Selected diseases:", len(selected_data))
print("Sections extracted successfully.")
print("Saved to:", output_path)
