from src.generation.context_builder import build_context
from src.generation.answer_generator import generate_answer

disease_info = {"intent": "disease_info", "relation": "symptoms", "results": [{
    "disease": "Asthma", "information": "Wheezing",
    "evidence": "Symptoms include wheezing.", "source": "MedlinePlus",
    "source_url": "https://example.com/asthma", "section": "Symptoms"}]}

comparison = {"intent": "disease_comparison", "results": [{
    "disease1": "Asthma", "disease2": "COPD", "shared_symptoms": ["Cough"],
    "disease1_only_symptoms": ["Wheezing"], "disease2_only_symptoms": ["Sputum"],
    "shared_count": 1}]}

vector = {"intent": "semantic_search", "results": [{
    "text": "Asthma affects the airways.",
    "metadata": {"disease": "Asthma", "section": "Overview", "url": "https://example.com/a"},
    "distance": 0.15}]}

for d in (disease_info, comparison, vector):
    print(build_context(d)); print()

print(generate_answer("Compare Asthma and COPD", comparison))
print(generate_answer("Symptoms of Lupus?", {"intent": "disease_info", "results": []}))
print(generate_answer("Best programming language?", {"intent": "unknown", "message": "Sorry, healthcare only."}))