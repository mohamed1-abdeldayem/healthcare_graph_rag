import json
from pathlib import Path

path = Path("data/processed/selected_diseases.json")

with open(path, "r", encoding="utf-8") as file:
    diseases = json.load(file)

print("Total diseases:", len(diseases))

for disease in diseases:
    sections = disease.get("sections", [])

    print(
        f"{disease['title']}: "
        f"{len(sections)} sections"
    )

    for section in sections:
        if not section["content"]:
            print("  WARNING: Empty section:", section["heading"])

import json
from pathlib import Path

path = Path("data/processed/selected_diseases.json")

with open(path, "r", encoding="utf-8") as file:
    diseases = json.load(file)

ckd = next(
    disease for disease in diseases
    if disease["title"] == "Chronic Kidney Disease"
)

for section in ckd["sections"]:
    print(f"\n## {section['heading']}")

    for content in section["content"]:
        print("-", content)

import requests
from bs4 import BeautifulSoup

url = ckd["url"]

response = requests.get(url)
soup = BeautifulSoup(response.text, "html.parser")

for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
    print(heading.name, ":", heading.get_text(" ", strip=True))

print("\nPossible content containers:")

for tag in soup.find_all(["main", "article", "div"]):
    headings = tag.find_all(["h1", "h2", "h3"], recursive=True)

    if len(headings) >= 3:
        print(
            tag.name,
            tag.get("id"),
            tag.get("class"),
            "Headings:",
            len(headings)
        )

main_content = soup.find("div", class_="main")

print("\nHeadings inside main:")

for heading in main_content.find_all(
    ["h1", "h2", "h3", "h4"]
):
    print(
        heading.name,
        ":",
        heading.get_text(" ", strip=True)
    )

for heading_text in ["Summary", "Start Here"]:
    heading = main_content.find(
        ["h2"],
        string=lambda text: text and text.strip() == heading_text
    )

    print(f"\n--- {heading_text} ---")

    if heading:
        print(heading.parent.prettify()[:3000])