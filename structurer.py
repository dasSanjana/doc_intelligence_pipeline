'''It only reads those extracted text strings from doc_loader's output dictionary and asks Ollama to organize that text into dynamic JSON.'''

from ollama import chat,ChatResponse
from config import MODEL_NAME,MODEL_OPTIONS
from schemas import LLMExtraction , Extracted
from document_loader import doc_loader
import sys
from pydantic import ValidationError
from llm_client import generate_structured_json

def format_for_llm(pages:list[dict]) -> str:
    formatted_pages = []
    for page in pages:
        text = page.get("content","").strip()
        if text:
            formatted_pages.append(f"-----Page{page['page']}-------\n{text}")
    if not formatted_pages:
        raise ValueError("Invalid Document: no readable content found.")
    return "\n\n".join(formatted_pages)   



SYSTEM_PROMPT = """You are DocuMind, a general-purpose, schema-free document intelligence and structured extraction engine.

Analyze the provided document text and return a valid JSON object matching the requested schema:
1. doc_type: Identify the document category freely using a concise snake_case label based on its actual content (e.g., "invoice", "medical_report", "shipping_label", "contract", "id_card", "bank_statement", "resume", or "unknown" if the category is unclear). Do not force the document into a predefined template.
2. language: Always identify the primary human language of the text (e.g., 'English', 'Hindi', 'Odia'). Only use 'unknown' if there are zero recognizable words."
3. extracted_data: Inspect the document's natural structure and dynamically organize all relevant information into clean snake_case keys, nested objects, and arrays.
   - Group related fields logically (e.g., vendor/customer objects, arrays of line items, test results, or transactions).
   - Preserve exact numbers, dates, identifiers, and units as they appear in the source text.
   - Represent missing, blank, or unreadable values as null.
   - Never invent, extrapolate, or guess information that is not explicitly present in the document.
"""

def main_extraction(raw_response:dict) -> Extracted:
    raw_json = generate_structured_json(SYSTEM_PROMPT, LLMExtraction)
    file_name = raw_response.get("file","")
    pages = raw_response.get("pages",[])
    try:
        formatted_texts = format_for_llm(pages) #advisable to keep defaults to avoid crahs outs incase the value is nothing
    except ValueError as e:
            return Extracted(
          file_name=file_name,
            total_pages=len(pages),
            doc_type="unknown",
            language="unknown",
            extracted_data={},
            validation_errors=[str(e)],
          )
    response : ChatResponse  = chat(
            model= MODEL_NAME,
            messages= [{
                'role' : "system",
                'content' : SYSTEM_PROMPT
            },
            { 
                "role" : "user",
                "content" : formatted_texts
            } ],
            format= LLMExtraction.model_json_schema(),
            options= MODEL_OPTIONS
        )
    try:
      llm_extracted = LLMExtraction.model_validate_json(response.message.content)
        
      return Extracted(
           file_name=file_name,
            total_pages=len(pages),
            doc_type=llm_extracted.doc_type,
            language=llm_extracted.language,
            extracted_data=llm_extracted.extracted_data)
    except ValidationError as e:
            return Extracted(file_name=file_name,
            total_pages=len(pages),
            doc_type="unknown",
            language="unknown",
            extracted_data={},
            validation_errors=[f"LLM output failed schema validation: {e}"],
           )
    
    
        

    
    