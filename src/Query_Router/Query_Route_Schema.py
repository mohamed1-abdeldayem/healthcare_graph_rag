
from typing import Literal, Optional
from pydantic import BaseModel, Field


class QueryRoute(BaseModel):

    intent: Literal[
        "disease_info",
        "shared_diseases",
        "disease_comparison",
        "semantic_search",
        "hybrid_search",
        "unknown"
    ]

    disease_name: Optional[str] = None

    second_disease_name: Optional[str] = None

    symptom_name: Optional[str] = None

    relation: Optional[
        Literal[
            "symptoms",
            "risk_factors",
            "complications",
            "tests",
            "treatments"
        ]
    ] = None

    retrieval_type: Literal[
        "graph",
        "vector",
        "hybrid",
        "none"
    ]

    confidence: float = Field(
        ge=0.0,
        le=1.0
    )
