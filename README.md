# Healthcare Graph RAG

## 1. Project Overview

Healthcare Graph RAG is a Retrieval-Augmented Generation (RAG) system that combines **Knowledge Graph Retrieval** and **Vector Search** to answer healthcare questions from MedlinePlus documents, with supporting evidence and source links.

The system uses:

- **Neo4j** as the Knowledge Graph database.
- **ChromaDB** as the vector database.
- **Sentence Transformers** (`all-MiniLM-L6-v2`) for text embeddings.
- **Gemini API** for query routing and grounded answer generation.
- **Streamlit** for a simple web interface.
- **Python** (managed with `uv`) for the whole pipeline.

The system retrieves evidence first and only then asks the LLM to explain it. Answers are generated from the retrieved context, not from the model's general knowledge, and source links are attached by the code, never written by the model.

> This is a research prototype. It provides general information only and must not be used for diagnosis or treatment decisions.

---

## 2. System Architecture

```text
                      User Question
                           |
                           v
                     Query Router
                       (Gemini)
                           |
                  Intent Classification
                           |
        +------------+-----+------+--------------+
        |            |            |              |
        v            v            v              v
  Graph Retrieval  Vector    Hybrid Retrieval  Unknown
     (Neo4j)     (ChromaDB)  (Neo4j + ChromaDB    |
        |            |         + RRF fusion)      v
        |            |            |          Out-of-scope
        +------------+------------+            message
                     |
                     v
          Supporting documents added
        (comparison / shared-disease only)
                     |
                     v
               Context Builder
                     |
                     v
          Answer Generation (Gemini)
                     |
                     v
            Answer + Source links
```

The single entry point for the whole flow is `answer_question()` in `src/pipeline.py`. Both the terminal runner and the web UI use it.

---

## 3. Components

### 3.1 Data Preparation and Chunking

Healthcare documents were prepared and divided into smaller text chunks. Each chunk contains disease, section, source URL and language metadata. The chunks are used to build the vector database.

### 3.2 Vector Retrieval

**File:** `src/Vector/vector_search.py`

Main function: `search_chunks(question, top_k=3)`

Each result:

```python
{
    "text": "...",
    "metadata": {"disease": "...", "section": "...", "url": "..."},
    "distance": 0.0
}
```

Lower distance means a closer match to the question.

### 3.3 Knowledge Graph

**Database:** Neo4j. Node labels: `Disease`, `Symptom`, `RiskFactor`, `Complication`, `Test`, `Treatment`, `Source`.

| Relationship | Description |
|---|---|
| HAS_SYMPTOM | Disease has a symptom |
| HAS_RISK_FACTOR | Disease has a risk factor |
| MAY_LEAD_TO | Disease may lead to a complication |
| DIAGNOSED_BY | Disease is diagnosed using a test |
| MANAGED_WITH | Disease is managed with a treatment |
| SUPPORTED_BY | Disease information is supported by a source |

Evidence, source name, source URL and section are stored on the relationships where available. The graph currently covers 10 diseases: Asthma, COPD, Chronic Kidney Disease, Coronary Artery Disease, Diabetes Type 2, Heart Failure, High Blood Pressure, Hypothyroidism, Pneumonia and Stroke.

### 3.4 Graph Retrieval

**File:** `src/graph/graph_retrieval.py`

| Function | Purpose | Returns source URLs |
|---|---|---|
| `retrieve_disease_info(disease_name, relation)` | Symptoms, risk factors, complications, tests or treatments of a disease | Yes |
| `find_shared_diseases(disease_name)` | Diseases sharing symptoms with a given disease | No |
| `compare_diseases(disease1, disease2)` | Shared and unique symptoms of two diseases | No |

### 3.5 Query Router

**Files:** `src/Query_Router/QueryRoute.py`, `src/Query_Router/Query_Route_Schema.py`

Gemini classifies the question and extracts entities into a Pydantic model.

| Intent | Retrieval | Description |
|---|---|---|
| `disease_info` | Graph | Symptoms, risk factors, complications, tests or treatments |
| `shared_diseases` | Graph | Diseases sharing symptoms |
| `disease_comparison` | Graph | Comparing two diseases |
| `semantic_search` | Vector | General questions needing document retrieval |
| `hybrid_search` | Hybrid | Questions needing both graph and vector information |
| `unknown` | None | Unsupported or unrelated questions |

Extracted fields: `disease_name`, `second_disease_name`, `symptom_name`, `relation`, `retrieval_type`, `confidence`.

### 3.6 Dispatcher

**File:** `src/Query_Router/dispatcher.py`

Calls the router, then the matching retrieval function, and returns:

```python
{
    "intent": "...",
    "retrieval_type": "...",
    "relation": "...",       # used to label graph results
    "results": [...]
}
```

Unsupported or incomplete requests return `{"error": ...}` or `{"intent": "unknown", "message": ...}`.

### 3.7 Hybrid Retrieval and Result Fusion

**Files:** `src/hybrid/hybrid_retrieval.py`, `src/hybrid/rrf.py`

`hybrid_retrieve(question, route, top_k=12, vector_k=5, per_relation=5)`:

1. Retrieves graph records for the detected disease across all five relations (symptoms, risk factors, complications, tests, treatments). Each record is tagged with its `relation`.
2. Retrieves the top vector chunks for the same question.
3. Fuses both ranked lists with **Reciprocal Rank Fusion** (`k=60`). RRF uses ranks only, which makes it possible to combine graph results (no distance) with vector results.
4. Removes duplicates and keeps the top-K items.

If one source fails or returns nothing, the other source is still used. If no disease name was detected, only vector results are returned.

### 3.8 Context Builder

**File:** `src/generation/context_builder.py`

`build_context(dispatch_result)` turns any dispatcher result into:

```python
{"text": "...", "sources": [{"name": "...", "url": "..."}], "has_evidence": True}
```

- Detects each result type (disease info, shared diseases, comparison, document chunk) and formats it with section and evidence.
- Groups graph records by relation, so hybrid results get labels such as "Symptom" and "Risk factor".
- **Groups similar symptom wordings in comparisons** (for example "Coughing" and "Frequent coughing", or "Chest tightness" and "Tightness in your chest") so they are not shown as differences between diseases.
- Removes duplicates, limits graph items per relation, and shortens long chunks (1500 characters).
- Builds the source list from retrieved data only (deduplicated by URL).
- `has_evidence` is `False` when nothing was retrieved, so the LLM is not called.

### 3.9 Answer Generation

**File:** `src/generation/answer_generator.py`

`generate_answer(question, dispatch_result)` returns:

```python
{
    "answer": "...",
    "sources": [{"name": "...", "url": "..."}],
    "insufficient_context": False,
    "status": "ok"   # ok | insufficient | out_of_scope | error
}
```

- The prompt instructs Gemini to use only the provided context, admit when the context is insufficient, avoid diagnosis, avoid adding facts, and never write URLs.
- Out-of-scope questions and empty retrieval never reach the LLM.
- Temporary Gemini failures (503, rate limits, dropped connections) are retried with growing waits.
- The model is configurable with `GEMINI_MODEL` in `.env`.

### 3.10 Pipeline

**File:** `src/pipeline.py`

`answer_question(question)` runs routing → retrieval → context → generation and never raises (errors become a readable result). Graph-only routes (`disease_comparison`, `shared_diseases`) return no source URLs, so the pipeline adds a few document excerpts for the diseases involved. This gives the model text evidence and gives the user real source links. The router call is retried on temporary failures.

### 3.11 Web Interface

**File:** `app.py` (Streamlit)

- Chat-style interface with example questions in the sidebar.
- Shows the answer, source links, and an expandable "How this answer was found" section with the detected intent and the exact context sent to the model.

---

## 4. Project Structure

```text
healthcare_graph_rag/
│
├── app.py                      # Streamlit UI
├── src/
│   ├── pipeline.py             # Single entry point: answer_question()
│   │
│   ├── graph/
│   │   └── graph_retrieval.py
│   │
│   ├── Vector/
│   │   ├── chunks.py
│   │   ├── embeddings.py
│   │   └── vector_search.py
│   │
│   ├── Query_Router/
│   │   ├── QueryRoute.py
│   │   ├── Query_Route_Schema.py
│   │   └── dispatcher.py
│   │
│   ├── hybrid/
│   │   ├── hybrid_retrieval.py
│   │   └── rrf.py
│   │
│   ├── generation/
│   │   ├── context_builder.py
│   │   └── answer_generator.py
│   │
│   └── healthcare_graph_rag/   # Data preparation and graph building scripts
│
├── tests_manual/
│   └── try_generation.py       # Offline generation tests (no database needed)
│
├── database/
│   ├── constraints.cypher
│   ├── schema.cypher
│   └── chroma_db/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── .env.example
├── pyproject.toml
└── README.md
```

Folder names are case-sensitive on Linux and macOS: use `src/Vector` and `src/Query_Router` exactly.

---

## 5. Installation and Configuration

### 5.1 Requirements

Python with `uv`. Main packages: `neo4j`, `chromadb`, `sentence-transformers`, `google-genai`, `pydantic`, `python-dotenv`, `streamlit`.

```bash
uv sync
```

### 5.2 Environment Variables

Copy `.env.example` to `.env` in the project root and fill it in:

```env
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

- Use the password of your local Neo4j database, not an Aura account password.
- Get the Gemini key from Google AI Studio. If a model name stops working, choose a current one from AI Studio and update `GEMINI_MODEL`.
- Never commit `.env`.

### 5.3 Database Setup

**Neo4j** (the graph is stored in the Neo4j server, not in git, so each developer builds a local copy):

1. Install and start Neo4j Desktop, and create an instance.
2. Run `database/constraints.cypher` in Neo4j Query.
3. Build the graph from the processed extraction data (run from the project root):

```bash
uv run python src/healthcare_graph_rag/build_graph.py
```

4. Verify in Neo4j Query:

```cypher
MATCH (n) RETURN labels(n) AS label, count(*) AS total
```

**ChromaDB:** the collection `healthcare_chunks` must exist in `database/chroma_db/`. If it is missing, build it with:

```bash
uv run python -m src.Vector.embeddings
```

---

## 6. How to Run the Project

Run all commands from the project root.

| What | Command |
|---|---|
| Web interface | `uv run streamlit run app.py` |
| Full pipeline in the terminal | `uv run python -m src.pipeline` |
| Answer generation only | `uv run python -m src.generation.answer_generator` |
| Hybrid retrieval only | `uv run python -m src.hybrid.hybrid_retrieval` |
| Dispatcher (retrieval only) | `uv run python -m src.Query_Router.dispatcher` |
| Query Router only | `uv run python -m src.Query_Router.QueryRoute` |
| Graph retrieval menu | `uv run python -m src.graph.graph_retrieval` |
| Vector retrieval | `uv run python -m src.Vector.vector_search` |
| Offline generation tests | `uv run python -m tests_manual.try_generation` |

---

## 7. Testing

### Routing

| Example Question | Expected Intent |
|---|---|
| What are the symptoms of Asthma? | `disease_info` |
| Which diseases share symptoms with Asthma? | `shared_diseases` |
| Compare Asthma and COPD | `disease_comparison` |
| Why do I feel difficulty breathing? | `semantic_search` |
| Explain Asthma and how it affects the respiratory system | `hybrid_search` |
| What is the best programming language? | `unknown` |

The routing cases should be re-tested after any change to the router prompt or schema.

### Generation

`tests_manual/try_generation.py` checks the context builder and the answer generator with fake retrieval data in each result shape, plus the empty-result and out-of-scope cases.

| Scenario | Expected behaviour |
|---|---|
| Normal question with evidence | Grounded answer with source links |
| Comparison | Similar symptom wordings grouped; "recorded only for" never claims absence in reality |
| Empty retrieval | "Not enough information" message, no LLM call |
| Unrelated question | Out-of-scope message, no LLM call |
| Evidence without URL | No invented source |
| Gemini temporarily unavailable | Retries, then a readable error instead of a crash |

---

## 8. Current Limitations

- The knowledge graph covers only 10 diseases, and graph queries match disease names exactly (for example "COPD", not "chronic obstructive pulmonary disease").
- Graph data quality: some symptoms appear with several wordings, and a few items extracted as symptoms are actually warning signs or emergency advice (for example "Fever" and "Trouble catching your breath or talking" for COPD). The context builder groups similar wordings, but the real fix belongs in the entity extraction step.
- `find_shared_diseases` and `compare_diseases` return no source URLs, so the pipeline adds supporting document excerpts.
- Hybrid retrieval uses the first disease detected by the router, so it targets single-disease questions.
- RRF fuses ranked lists by position only. Graph and vector results rarely overlap, so in practice it interleaves the two sources.
- Router confidence is model-reported and not calibrated.
- Gemini can return temporary 503 or rate-limit errors; retries reduce but do not remove them.
- There is no automated evaluation yet.
- The system is a research prototype and must not be used for diagnosis or treatment decisions.

---

## 9. Next Steps

1. **Evaluate the complete pipeline.**
   - Build a test set of 10 to 15 questions covering answerable, partially answerable, unanswerable and out-of-scope cases.
   - Evaluate retrieval with Recall@K, Precision@K, MRR and nDCG.
   - Evaluate generated answers for faithfulness and relevance.
   - Compare different Top-K values and retrieval configurations.
2. **Improve graph data quality**: normalize similar entity names and avoid extracting warning signs as symptoms.
3. **Expand coverage** beyond the current 10 diseases, and add name matching for synonyms and abbreviations.
4. **Return source URLs from the comparison and shared-disease graph queries** so supporting documents are not needed.
5. **Support multi-disease hybrid questions** and cross-source de-duplication in RRF.