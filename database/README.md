# Neo4j Database

This directory contains the Neo4j database schema and constraints for the Healthcare Knowledge Graph RAG project.

## Graph Database

- **Database:** Neo4j
- **Database Type:** Property Graph
- **Data Source:** MedlinePlus

## Node Labels

| Node | Description |
|---|---|
| Disease | Medical diseases |
| Symptom | Symptoms associated with diseases |
| RiskFactor | Disease risk factors |
| Complication | Possible disease complications |
| Test | Diagnostic tests |
| Treatment | Disease treatments |
| Source | Medical information sources |

## Relationships

| Relationship | Description |
|---|---|
| HAS_SYMPTOM | Disease has a symptom |
| HAS_RISK_FACTOR | Disease has a risk factor |
| MAY_LEAD_TO | Disease may lead to a complication |
| DIAGNOSED_BY | Disease is diagnosed using a test |
| MANAGED_WITH | Disease is managed with a treatment |
| SUPPORTED_BY | Disease information is supported by a source |

## Setup

1. Install and start Neo4j Desktop.
2. Create a Neo4j DBMS instance.
3. Configure the connection details in the project's `.env` file.
4. Run the constraints in `constraints.cypher` using Neo4j Query.
5. Build the graph from the processed extraction data:

```powershell
uv run python src/healthcare_graph_rag/build_graph.py
```

## Environment Variables

Configure the following variables in `.env`:

```env
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
```

**Important:** Never commit `.env` or expose database credentials.

## Files

- `constraints.cypher`: Unique constraints for graph nodes.
- `schema.cypher`: Graph node labels and relationship types documentation.
- `README.md`: Database setup and documentation.