
from pathlib import Path
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import json

# 1. Locate XML file
xml_files = list(
    Path("data/raw/mplus_topics_compressed_2026-12-05").glob("*.xml")
)

if not xml_files:
    raise FileNotFoundError("No XML file found!")

xml_path = xml_files[0]

# 2. Parse XML
tree = ET.parse(xml_path)
root = tree.getroot()

print("Root:", root.tag)
print("Total topics:", len(root.findall(".//health-topic")))


# 3. Extract text from XML elements
def get_text(element):
    if element is None:
        return ""

    html_content = ET.tostring(
        element,
        encoding="unicode",
        method="html"
    )

    soup = BeautifulSoup(html_content, "html.parser")

    return soup.get_text(
        separator=" ",
        strip=True
    )


# 4. Extract health topics
topics = []

for topic in root.findall(".//health-topic"):

    title = topic.get("title", "")

    summary = get_text(
        topic.find("full-summary")
    )

    synonyms = [
        get_text(item)
        for item in topic.findall("also-called")
    ]

    groups = [
        get_text(item)
        for item in topic.findall("group")
    ]

    related_topics = [
        {
            "name": get_text(item),
            "url": item.get("url")
        }
        for item in topic.findall("related-topic")
    ]

    record = {
        "title": title,
        "url": topic.get("url"),
        "id": topic.get("id"),
        "language": topic.get("language"),
        "summary": summary,
        "synonyms": synonyms,
        "groups": groups,
        "related_topics": related_topics
    }

    topics.append(record)


# 5. Save extracted data
output_path = Path("data/processed/health_topics.json")

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(
        topics,
        file,
        ensure_ascii=False,
        indent=4
    )

print(f"Extracted {len(topics)} topics")
print(f"Saved to: {output_path}")
