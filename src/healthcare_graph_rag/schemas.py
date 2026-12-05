
from pydantic import BaseModel, Field


class ExtractedEntity(BaseModel):
    name: str = Field(
        description="Name of the medical entity"
    )

    evidence: str = Field(
        description="Exact supporting text from the source"
    )


class DiseaseExtraction(BaseModel):
    disease: str = Field(
        description="Name of the disease"
    )

    symptoms: list[ExtractedEntity] = Field(default_factory=list)
    risk_factors: list[ExtractedEntity] = Field(default_factory=list)
    complications: list[ExtractedEntity] = Field(default_factory=list)
    tests: list[ExtractedEntity] = Field(default_factory=list)
    treatments: list[ExtractedEntity] = Field(default_factory=list)

    source_name: str = "MedlinePlus"
    source_url: str
