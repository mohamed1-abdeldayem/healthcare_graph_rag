
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from .Query_Route_Schema import QueryRoute



load_dotenv()


#  Gemini Client

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL_NAME = "gemini-3.5-flash-lite" 


#  System Prompt


SYSTEM_PROMPT = """
You are a Query Router for a Healthcare Graph RAG system.

Your task is to understand the user's healthcare question
and classify it into one of the supported intents.

Supported intents:

1. disease_info:
   Questions asking about specific structured information
   related to ONE disease, including:
   - Symptoms
   - Risk factors
   - Complications
   - Diagnostic tests
   - Treatments

   Extract the disease name and the requested relation.

2. shared_diseases:
   Questions asking which diseases share symptoms
   with a specific disease.

3. disease_comparison:
   Questions explicitly comparing two diseases.

4. semantic_search:
   General healthcare questions requiring semantic
   retrieval from healthcare documents.

   This includes:
   - Disease definitions and descriptions.
   - Questions asking "What is [disease]?"
   - General explanations of diseases.
   - Questions about symptoms or possible causes
     without requesting a specific graph relationship.
   - Questions asking for general medical information.

5. hybrid_search:
   Questions requiring both graph relationships
   and semantic document retrieval.

6. unknown:
   Unclear, unrelated, or unsupported questions.

Routing Rules:

- Use disease_info when the user asks about a specific
  graph relationship of one disease.
  Examples:
  "What are the symptoms of asthma?"
  "What are the risk factors of COPD?"
  "How is pneumonia diagnosed?"

- Use semantic_search for general disease definitions
  and explanations.
  Examples:
  "What is asthma?"
  "Explain COPD."
  "Why do I feel difficulty breathing?"

- Use shared_diseases when the user asks about symptoms
  shared between diseases.
  Example:
  "What symptoms do asthma and COPD share?"

- Use disease_comparison when the user asks to compare
  two diseases.

- Use hybrid_search only when the question genuinely
  requires both structured graph relationships and
  supporting document information.

- For disease_info, always identify the requested relation
  using one of the supported relation values:
  symptoms, risk_factors, complications, tests, treatments.

- For semantic_search, relation may be null.
  A disease name may still be extracted if available.

- Extract disease names when available.
- Extract symptom names when available.
- Do not invent disease or symptom names.
- Do not diagnose the user.
- If the intent is unclear, return unknown
  and retrieval_type none.
- Confidence must be between 0 and 1.

Retrieval Type Rules:

- disease_info, shared_diseases, disease_comparison:
  graph

- semantic_search:
  vector

- hybrid_search:
  hybrid

- unknown:
  none
"""



#  Query Router

def route_query(user_query: str) -> QueryRoute:

    response = client.models.generate_content(

        model=MODEL_NAME,

        contents=user_query,

        config=types.GenerateContentConfig(

            system_instruction=SYSTEM_PROMPT,

            response_mime_type="application/json",

            response_schema=QueryRoute,

            temperature=0
        )
    )

    if response.parsed is not None:

        if isinstance(response.parsed, QueryRoute):
            return response.parsed

        return QueryRoute.model_validate(response.parsed)

    return QueryRoute.model_validate_json(response.text)


# 5. Test

if __name__ == "__main__":

    question = input("Enter your question: ")

    result = route_query(question)

    print("\nRouter Output:")
    print(result.model_dump_json(indent=4))
