from pydantic import BaseModel,Field,computed_field
from typing import Any

class LLMExtraction(BaseModel):
    '''Schema passed to Ollama so the LLM only generates what it discovers.'''
    doc_type : str = Field(description= "Category of the document (e.g., invoice, medical_report, contract, id_card, or unknown).")
    language : str = Field(
        default= "unknown",
        description= "Primary language detected in the document (e.g., English, Hindi, Odia)"
    )
    extracted_data : dict[str, Any] = Field(
        description="Dynamically structured key-value pairs, nested objects, and arrays extracted from the document."
    )

class Extracted(BaseModel):
    """Final output envelope combining system metadata and LLM extraction."""
    file_name : str 
    total_pages : int 
    doc_type : str 
    language : str = "unknown"
    extracted_data : dict[str,Any]
    validation_errors : list[str]  = Field(default_factory=list)
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    validation_errors: list[str] = Field(default_factory=list)
    @computed_field
    @property
    def is_valid(self) -> bool:
        return len(self.validation_errors) == 0

