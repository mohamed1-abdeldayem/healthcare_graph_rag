# Healthcare Graph RAG

## 1. Project Overview

Healthcare Graph RAG is a Retrieval-Augmented Generation (RAG) system that combines **Knowledge Graph Retrieval** and **Vector Search** to retrieve relevant healthcare information from medical documents.

The system uses:

- **Neo4j** as the Knowledge Graph database.
- **ChromaDB** as the vector database.
- **Sentence Transformers** for generating text embeddings.
- **Gemini API** for understanding and routing user queries.
- **Python** for implementing the retrieval pipeline.

The main goal is to support structured and semantic retrieval of healthcare information, while preserving supporting evidence and source references.

> The current implementation focuses on query understanding and information retrieval. Final LLM-based answer generation is not implemented yet.

---

## 2. System Architecture

The current pipeline consists of three main components:

1. Query Router
2. Graph Retrieval
3. Vector Retrieval

### Architecture Flow

```text
                  User Question
                       |
                       v
                Query Router
                  (Gemini)
                       |
              Intent Classification
                       |
          +------------+------------+
          |                         |
          v                         v
    Graph Retrieval           Vector Retrieval
       (Neo4j)                   (ChromaDB)
          |                         |
          v                         v
    Graph Results              Text Chunks
          |                         |
          +------------+------------+
                       |
                       v
                Retrieved Results
```

The Query Router determines which retrieval component should handle the question.

---

## 3. Implemented Components

### 3.1 Data Preparation and Chunking

Healthcare documents were prepared and divided into smaller text chunks.

Each chunk contains:

- Disease information.
- Section information.
- Source URL.
- Language metadata.

The generated chunks are used to build the vector database.

### 3.2 Vector Retrieval

**File:** `src/vector/vector_search.py`

Implemented using:

- ChromaDB
- Sentence Transformers
- `all-MiniLM-L6-v2`

The embedding model converts user questions into vector representations and searches for semantically relevant chunks.

**Main function:**

```python
search_chunks(question, top_k=3)
```

Parameters:

- `question`: User query.
- `top_k`: Maximum number of chunks to retrieve.

Each retrieved result contains:

```python
{
    "text": "...",
    "metadata": {
        "disease": "...",
        "section": "...",
        "url": "..."
    },
    "distance": 0.0
}
```

The distance represents the vector distance between the query and the retrieved chunk. Lower distances indicate closer vector representations.

### 3.3 Knowledge Graph Construction

**Database:** Neo4j

The Knowledge Graph represents relationships between healthcare entities.

Main node labels:

- Disease
- Symptom
- RiskFactor
- Complication
- Test
- Treatment
- Source

Main relationships:

| Relationship | Description |
|---|---|
| HAS_SYMPTOM | Disease has a symptom |
| HAS_RISK_FACTOR | Disease has a risk factor |
| MAY_LEAD_TO | Disease may lead to a complication |
| DIAGNOSED_BY | Disease is diagnosed using a test |
| MANAGED_WITH | Disease is managed with a treatment |
| SUPPORTED_BY | Disease is supported by a source |

Evidence and source information are stored on the relationships where available.

### 3.4 Graph Retrieval

**File:** `src/graph/graph_retrieval.py`

Four retrieval functions have been implemented:

| Function | Purpose |
|---|---|
| `retrieve_disease_info(disease_name, relation)` | Retrieves disease information based on a selected relation |
| `find_shared_diseases(disease_name)` | Finds diseases that share symptoms with a given disease |
| `compare_diseases(disease1, disease2)` | Compares the symptoms of two diseases |

The retrieval queries return available evidence, source names, source URLs, and section information.

### 3.5 Query Router

**Files:**

- `src/Query_Router/QueryRoute.py`
- `src/Query_Router/Query_Route_Schema.py`

The Query Router uses the Gemini API to classify user questions and extract relevant entities.

It returns structured information using a Pydantic model.

Current supported intents:

| Intent | Retrieval Type | Description |
|---|---|---|
| `disease_info` | Graph | Questions about disease symptoms, risk factors, complications, tests, or treatments |
| `shared_diseases` | Graph | Questions about diseases sharing symptoms |
| `disease_comparison` | Graph | Questions comparing two diseases |
| `semantic_search` | Vector | General healthcare questions requiring semantic document retrieval |
| `hybrid_search` | Hybrid | Questions requiring both graph and vector information |
| `unknown` | None | Unsupported or unrelated questions |

The router extracts:

- `disease_name`
- `second_disease_name`
- `symptom_name`
- `relation`
- `retrieval_type`
- `confidence`

The router uses a structured response schema to ensure consistent output.

**Important:** The `hybrid_search` intent is defined in the routing schema, but its actual retrieval implementation is still pending.

### 3.6 Dispatcher

**File:** `src/Query_Router/dispatcher.py`

The Dispatcher connects the Query Router with the existing retrieval functions.

Its main responsibility is to:

1. Receive a user question.
2. Send it to the Gemini Query Router.
3. Read the returned intent and extracted entities.
4. Call the appropriate Graph or Vector retrieval function.
5. Return the retrieved results.

Current routing logic:

| Intent | Function |
|---|---|
| `disease_info` | `retrieve_disease_info()` |
| `shared_diseases` | `find_shared_diseases()` |
| `disease_comparison` | `compare_diseases()` |
| `semantic_search` | `search_chunks()` |
| `unknown` | Returns an unsupported-query message |

The Dispatcher has been implemented and tested with the supported retrieval routes.

---

## 4. Project Structure

Current relevant project structure:

```text
healthcare_graph_rag/
│
├── src/
│   ├── graph/
│   │   └── graph_retrieval.py
│   │
│   ├── vector/
│   │   ├── chunking.py
│   │   ├── embeddings.py
│   │   └── vector_search.py
│   │
│   └── Query_Router/
│       ├── QueryRoute.py
│       ├── Query_Route_Schema.py
│       └── dispatcher.py
│
├── database/
│   └── chroma_db/
│
├── .env
├── .gitignore
└── README.md
```

Some data preparation and database construction files may exist in additional project directories.

---

## 5. Installation and Configuration

### 5.1 Requirements

The project uses Python and the following main packages:

```text
neo4j
chromadb
sentence-transformers
google-genai
pydantic
python-dotenv
```

The project uses `uv` for dependency management.

Install dependencies using:

```bash
uv sync
```

### 5.2 Environment Variables

Create a `.env` file in the project root:

```env
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=12345678

GEMINI_API_KEY=your_gemini_api_key
```

**Important:**

- Use the Neo4j database credentials, not the Neo4j Aura account password.
- Obtain the Gemini API key from Google AI Studio.
- Never commit the `.env` file to GitHub.
- The Neo4j instance must be accessible.
- The ChromaDB database must already be created and populated before running vector retrieval.

### 5.3 Database Requirements

Before running the retrieval pipeline, ensure that:

1. The Neo4j Knowledge Graph has been created and populated.
2. The ChromaDB collection `healthcare_chunks` exists.
3. The ChromaDB persistence directory is available at:

```text
database/chroma_db/
```
or run 
```bash
uv run python -m src.Vector.embeddings
```

4. The embedding model can be downloaded or loaded locally.

---

## 6. How to Run the Project

Run commands from the project root directory.

### 6.1 Run Graph Retrieval

```bash
uv run python -m src.graph.graph_retrieval
```

This runs the Graph Retrieval module and its interactive menu, if the main menu is retained.

### 6.2 Run Vector Retrieval

```bash
uv run python -m src.vector.vector_search
```

Enter a healthcare question to retrieve the most relevant chunks.

### 6.3 Run Query Router

```bash
uv run python -m src.Query_Router.QueryRoute
```

Enter a question to see the router's classification and extracted entities.

### 6.4 Run the Dispatcher

```bash
uv run python -m src.Query_Router.dispatcher
```

Enter a question to execute the routing and retrieval pipeline.

---

## 7. Testing

The Query Router was tested using representative questions for its supported intents.

| Example Question | Expected Intent |
|---|---|
| What are the symptoms of Asthma? | `disease_info` |
| Which diseases share symptoms with Asthma? | `shared_diseases` |
| Compare Asthma and COPD | `disease_comparison` |
| Why do I feel difficulty breathing? | `semantic_search` |
| Explain Asthma and how it affects the respiratory system | `hybrid_search` |
| What is the best programming language? | `unknown` |

All seven routing tests passed before the removal of the `symptom_diseases` intent. After that change, the affected routing cases should be re-tested.

Graph and Vector retrieval were also tested independently, and the Dispatcher was tested for the implemented routing paths.

---

## 8. Current Limitations

The current implementation has some limitations:

- Hybrid retrieval is not implemented yet.
- The system retrieves information but does not generate a final natural-language answer.
- Query Router confidence is model-reported and not calibrated.
- Exact entity names in Graph queries may fail when user terminology differs from stored terminology.
- Retrieval ranking and result fusion have not been implemented.
- There is no complete evaluation framework for retrieval quality and answer faithfulness yet.
- The system is a research prototype and should not be used for

## 11. Next Steps for the Next Developer

Continue the development from the current implementation. The following tasks should be completed in order:

### 1. Implement Hybrid Retrieval
- Combine Neo4j Graph Retrieval and ChromaDB Vector Retrieval.
- Retrieve structured relationships and relevant text chunks for the same query.
- Preserve evidence and source metadata from both databases.
- Handle cases where one retrieval source returns no results.

### 2. Implement Result Fusion and Ranking
- Combine Graph and Vector results.
- Apply Reciprocal Rank Fusion (RRF) to rank the retrieved results.
- Remove duplicate or redundant information.
- Support configurable Top-K results.

### 3. Build the Context Builder
- Prepare the retrieved results in a structured context.
- Include relevant text, entities, relationships, evidence, and source URLs.
- Ensure the context is organized and ready for the LLM.

### 4. Implement Answer Generation
- Integrate Gemini to generate answers based on the retrieved context.
- Provide clear answers grounded in the retrieved information.
- Include references and source URLs.
- Handle insufficient or missing information without generating unsupported answers.

### 5. Evaluate the Complete RAG Pipeline
- Test Graph, Vector, and Hybrid Retrieval.
- Evaluate retrieval quality using Recall@K, Precision@K, MRR, and nDCG.
- Evaluate generated answers for faithfulness and relevance.
- Compare different retrieval configurations and Top-K values.



**Starting Point:** Begin with Hybrid Retrieval using the existing Graph Retrieval, Vector Retrieval, and Query Dispatcher modules. Do not rebuild the existing databases or retrieval components unless a specific issue requires it.

**Expected Final Outcome:** A complete Healthcare Graph RAG pipeline that understands user questions, retrieves relevant information from both Neo4j and ChromaDB, combines the retrieved evidence, and generates grounded answers using Gemini.