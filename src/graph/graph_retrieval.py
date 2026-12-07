
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(
        os.getenv("NEO4J_USERNAME"),
        os.getenv("NEO4J_PASSWORD"),
    )
)


# ==========================================
# 1. Basic Disease Information Retrieval
# ==========================================

DISEASE_INFO_QUERIES = {
    "symptoms": """
        MATCH (d:Disease {name: $disease})
              -[r:HAS_SYMPTOM]->(s:Symptom)
        RETURN d.name AS disease,
               s.name AS information,
               r.evidence AS evidence,
               r.source_name AS source,
               r.source_url AS source_url,
               r.section AS section
    """,

    "risk_factors": """
        MATCH (d:Disease {name: $disease})
              -[r:HAS_RISK_FACTOR]->(s:RiskFactor)
        RETURN d.name AS disease,
               s.name AS information,
               r.evidence AS evidence,
               r.source_name AS source,
               r.source_url AS source_url,
               r.section AS section
    """,

    "complications": """
        MATCH (d:Disease {name: $disease})
              -[r:MAY_LEAD_TO]->(c:Complication)
        RETURN d.name AS disease,
               c.name AS information,
               r.evidence AS evidence,
               r.source_name AS source,
               r.source_url AS source_url,
               r.section AS section
    """,

    "tests": """
        MATCH (d:Disease {name: $disease})
              -[r:DIAGNOSED_BY]->(t:Test)
        RETURN d.name AS disease,
               t.name AS information,
               r.evidence AS evidence,
               r.source_name AS source,
               r.source_url AS source_url,
               r.section AS section
    """,

    "treatments": """
        MATCH (d:Disease {name: $disease})
              -[r:MANAGED_WITH]->(t:Treatment)
        RETURN d.name AS disease,
               t.name AS information,
               r.evidence AS evidence,
               r.source_name AS source,
               r.source_url AS source_url,
               r.section AS section
    """
}


def retrieve_disease_info(disease_name, relation):

    if relation not in DISEASE_INFO_QUERIES:
        raise ValueError("Unsupported relation")

    with driver.session() as session:
        result = session.run(
            DISEASE_INFO_QUERIES[relation],
            disease=disease_name
        )

        return [record.data() for record in result]



# ==========================================
# 3. Find Diseases with Shared Symptoms
# ==========================================

SHARED_SYMPTOMS_QUERY = """
    MATCH (d1:Disease {name: $disease})
          -[:HAS_SYMPTOM]->(s1:Symptom)

    WITH d1, collect(DISTINCT s1.name) AS symptoms1

    MATCH (d2:Disease)-[:HAS_SYMPTOM]->(s2:Symptom)

    WHERE d1 <> d2

    WITH d1, symptoms1, d2,
         collect(DISTINCT s2.name) AS symptoms2

    WITH d1, d2, symptoms1, symptoms2,
         [s IN symptoms1 WHERE s IN symptoms2] AS shared

    WHERE size(shared) > 0

    RETURN
        d1.name AS disease,
        d2.name AS related_disease,
        shared AS shared_symptoms,
        size(shared) AS shared_count,

        round(
            100.0 * size(shared) /
            (size(symptoms1) + size(symptoms2) - size(shared)),
            2
        ) AS jaccard_percentage

    ORDER BY jaccard_percentage DESC
"""


def find_shared_diseases(disease_name):

    with driver.session() as session:
        result = session.run(
            SHARED_SYMPTOMS_QUERY,
            disease=disease_name
        )

        return [record.data() for record in result]


# ==========================================
# 4. Compare Two Diseases
# ==========================================

COMPARE_DISEASES_QUERY = """
    MATCH (d1:Disease {name: $disease1})
          -[:HAS_SYMPTOM]->(s1:Symptom)

    WITH d1, collect(DISTINCT s1.name) AS symptoms1

    MATCH (d2:Disease {name: $disease2})
          -[:HAS_SYMPTOM]->(s2:Symptom)

    WITH d1, d2, symptoms1,
         collect(DISTINCT s2.name) AS symptoms2

    WITH d1, d2, symptoms1, symptoms2,
         [s IN symptoms1 WHERE s IN symptoms2] AS shared

    RETURN
        d1.name AS disease1,
        d2.name AS disease2,

        shared AS shared_symptoms,

        [s IN symptoms1 WHERE NOT s IN symptoms2]
            AS disease1_only_symptoms,

        [s IN symptoms2 WHERE NOT s IN symptoms1]
            AS disease2_only_symptoms,

        size(shared) AS shared_count
"""


def compare_diseases(disease1, disease2):

    with driver.session() as session:
        result = session.run(
            COMPARE_DISEASES_QUERY,
            disease1=disease1,
            disease2=disease2
        )

        return [record.data() for record in result]


# ==========================================
# 5. Display Results
# ==========================================

def display_results(results):

    if not results:
        print("\nNo information found.")
        return

    for item in results:
        print("\n------------------------------")

        for key, value in item.items():
            print(f"{key}: {value}")


# ==========================================
# 6. Main Menu
# ==========================================

def main():

    while True:

        print("\n========== Graph Retrieval ==========")

        print("1. Retrieve Disease Information")
        print("2. Find Diseases by Symptom")
        print("3. Find Diseases with Shared Symptoms")
        print("4. Compare Two Diseases")
        print("0. Exit")

        choice = input("\nChoose an option: ").strip()

        if choice == "1":

            disease = input("Enter disease name: ").strip()

            relation = input(
                "Enter relation "
                "(symptoms, risk_factors, complications, tests, treatments): "
            ).strip().lower()

            results = retrieve_disease_info(disease, relation)
            display_results(results)

        elif choice == "2":

            symptom = input("Enter symptom name: ").strip()

            results = find_diseases_by_symptom(symptom)
            display_results(results)

        elif choice == "3":

            disease = input("Enter disease name: ").strip()

            results = find_shared_diseases(disease)
            display_results(results)

        elif choice == "4":

            disease1 = input("Enter first disease: ").strip()
            disease2 = input("Enter second disease: ").strip()

            results = compare_diseases(disease1, disease2)
            display_results(results)

        elif choice == "0":

            print("Exiting Graph Retrieval...")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
        main()

   
