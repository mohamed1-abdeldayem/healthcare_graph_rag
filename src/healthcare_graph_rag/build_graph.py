import json
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()


input_path = Path("data/processed/extracted_entities.json")

with open(input_path, "r", encoding="utf-8") as file:
    records = json.load(file)


driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(
        os.getenv("NEO4J_USERNAME"),
        os.getenv("NEO4J_PASSWORD"),
    ),
)

driver.verify_connectivity()

def create_diseases(tx, records):
    query = """
    UNWIND $records AS record

    MERGE (d:Disease {name: record.disease})

    """

    tx.run(query, records=records)

def create_symptoms(tx, records):
    query = """
    UNWIND $records AS record
    UNWIND record.symptoms AS symptom

    MERGE (s:Symptom {name: symptom.name})
    """

    tx.run(query, records=records)

def create_risk_factors(tx, records):
    query = """
    UNWIND $records AS record
    UNWIND record.risk_factors AS risk_factor

    MERGE (r:RiskFactor {name: risk_factor.name})
    """

    tx.run(query, records=records)

def create_complications(tx, records):
    query = """
    UNWIND $records AS record
    UNWIND record.complications AS complication

    MERGE (c:Complication {name: complication.name})
    """

    tx.run(query, records=records)

def create_tests(tx, records):
    query = """
    UNWIND $records AS record
    UNWIND record.tests AS test

    MERGE (t:Test {name: test.name})
    """

    tx.run(query, records=records)

def create_treatments(tx, records):
    query = """
    UNWIND $records AS record
    UNWIND record.treatments AS treatment

    MERGE (t:Treatment {name: treatment.name})
    """

    tx.run(query, records=records)

def create_sources(tx, records):
    query = """
    UNWIND $records AS record

    MERGE (s:Source {url: record.source_url})

    SET s.name = record.source_name
    """

    tx.run(query, records=records)

def create_source_relationships(tx, records):
    query = """
    UNWIND $records AS record

    MATCH (d:Disease {name: record.disease})
    MATCH (s:Source {url: record.source_url})

    MERGE (d)-[:SUPPORTED_BY]->(s)
    """

    tx.run(query, records=records)

def create_treatment_relationships(tx, records):
    query = """
    UNWIND $records AS record
    MATCH (d:Disease {name: record.disease})

    UNWIND record.treatments AS treatment
    MATCH (t:Treatment {name: treatment.name})

    MERGE (d)-[rel:MANAGED_WITH {
        evidence: treatment.evidence,
        source_name: record.source_name,
        source_url: record.source_url,
        section: record.section
    }]->(t)
    """

    tx.run(query, records=records)

def create_test_relationships(tx, records):
    query = """
    UNWIND $records AS record
    MATCH (d:Disease {name: record.disease})

    UNWIND record.tests AS test
    MATCH (t:Test {name: test.name})

    MERGE (d)-[rel:DIAGNOSED_BY {
        evidence: test.evidence,
        source_name: record.source_name,
        source_url: record.source_url,
        section: record.section
    }]->(t)
    """

    tx.run(query, records=records)

def create_complication_relationships(tx, records):
    query = """
    UNWIND $records AS record
    MATCH (d:Disease {name: record.disease})

    UNWIND record.complications AS complication
    MATCH (c:Complication {name: complication.name})

    MERGE (d)-[rel:MAY_LEAD_TO {
        evidence: complication.evidence,
        source_name: record.source_name,
        source_url: record.source_url,
        section: record.section
    }]->(c)
    """

    tx.run(query, records=records)

def create_risk_factor_relationships(tx, records):
    query = """
    UNWIND $records AS record
    MATCH (d:Disease {name: record.disease})

    UNWIND record.risk_factors AS risk_factor
    MATCH (r:RiskFactor {name: risk_factor.name})

    MERGE (d)-[rel:HAS_RISK_FACTOR {
        evidence: risk_factor.evidence,
        source_name: record.source_name,
        source_url: record.source_url,
        section: record.section
    }]->(r)
    """

    tx.run(query, records=records)

def create_symptom_relationships(tx, records):
    query = """
    UNWIND $records AS record
    MATCH (d:Disease {name: record.disease})

    UNWIND record.symptoms AS symptom
    MATCH (s:Symptom {name: symptom.name})

    MERGE (d)-[r:HAS_SYMPTOM {
        evidence: symptom.evidence,
        source_name: record.source_name,
        source_url: record.source_url,
        section: record.section
    }]->(s)
    """

    tx.run(query, records=records)


with driver.session() as session:
    session.execute_write(create_diseases, records)
    print("Disease nodes created successfully")

    session.execute_write(create_symptoms, records)
    print("Symptom nodes created successfully")

    session.execute_write(create_symptom_relationships, records)
    print("Symptom relationships created successfully")

    session.execute_write(create_risk_factors, records)
    print("RiskFactor nodes created successfully")

    session.execute_write(create_risk_factor_relationships, records)
    print("RiskFactor relationships created successfully")

    session.execute_write(create_complications, records)
    print("Complication nodes created successfully")

    session.execute_write(create_complication_relationships, records)
    print("Complication relationships created successfully")

    session.execute_write(create_tests, records)
    print("Test nodes created successfully")

    session.execute_write(create_test_relationships, records)
    print("Test relationships created successfully")

    session.execute_write(create_treatments, records)
    print("Treatment nodes created successfully")

    session.execute_write(create_treatment_relationships, records)
    print("Treatment relationships created successfully")

    session.execute_write(create_sources, records)
    print("Source nodes created successfully")

    session.execute_write(create_source_relationships, records)
    print("Source relationships created successfully")

print("Total records:", len(records))
print("Neo4j connection successful")


driver.close()