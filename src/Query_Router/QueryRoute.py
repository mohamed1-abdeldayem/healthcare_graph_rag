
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
   Questions about symptoms, risk factors, complications,
   diagnostic tests, or treatments of a disease.


2. shared_diseases:
   Questions asking which diseases share symptoms
   with a specific disease.

3. disease_comparison:
   Questions comparing two diseases.

4. semantic_search:
   General healthcare questions requiring semantic
   retrieval from healthcare documents.

5. hybrid_search:
   Questions requiring both graph relationships
   and semantic document retrieval.

6. unknown:
   Unclear, unrelated, or unsupported questions.

Rules:
- Extract disease names when available.
- Extract symptom names when available.
- For disease_info, identify the requested relation.
- Use graph for structured relationship questions.
- Use vector for general semantic questions.
- Use hybrid when both sources are needed.
- Do not invent disease or symptom names.
- Do not diagnose the user.
- If the intent is unclear, return unknown
  and retrieval_type none.
- Confidence must be between 0 and 1.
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
