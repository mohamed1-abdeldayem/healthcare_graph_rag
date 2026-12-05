
CREATE CONSTRAINT disease_name_unique IF NOT EXISTS
FOR (d:Disease)
REQUIRE d.name IS UNIQUE;

CREATE CONSTRAINT symptom_name_unique IF NOT EXISTS
FOR (s:Symptom)
REQUIRE s.name IS UNIQUE;

CREATE CONSTRAINT risk_factor_name_unique IF NOT EXISTS
FOR (r:RiskFactor)
REQUIRE r.name IS UNIQUE;

CREATE CONSTRAINT complication_name_unique IF NOT EXISTS
FOR (c:Complication)
REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT test_name_unique IF NOT EXISTS
FOR (t:Test)
REQUIRE t.name IS UNIQUE;

CREATE CONSTRAINT treatment_name_unique IF NOT EXISTS
FOR (t:Treatment)
REQUIRE t.name IS UNIQUE;

CREATE CONSTRAINT source_url_unique IF NOT EXISTS
FOR (s:Source)
REQUIRE s.url IS UNIQUE;
