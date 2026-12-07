"""FOR CONTENT QUALITY CHECK"""
import re
import sys
from schemas import Extracted
from structurer import main_extraction
from document_loader import doc_loader
from typing import Any

def inner_check(data:Any) -> bool:
   '''In case of nested data , it checks repeatedly.'''
   if isinstance(data,dict):
      return any(inner_check(v) for v in data.values())
   if isinstance(data,list):
      return any(inner_check(item) for item in data)
   return data is not None and str(data).strip()!= ""
       

def extract_numeric(data:Any) -> set[str]:
   """Extracting number from the llm output to check if it hallucinated"""
   tokens : set[str] = set()
   if isinstance(data,dict):
      for v in data.values():
        tokens.update(extract_numeric(v))
   elif isinstance(data,list):
      for item in data:
        tokens.update(extract_numeric(item))
   elif data is not None and not isinstance(data,bool):
      normalized = str(data).replace(",","")
      matches = re.findall(r"\b\d+\.\d+\b|\b\d{3,}\b",normalized)
      tokens.update(matches)
   return tokens
      
def checking(extracted_data: dict[str, Any] , raw_response:dict) -> list[str]:
   """for checking against the raw text, each number in the set is checked against the whole raw text numbers"""
   errors = []
   content =  " ".join(page.get("content","") for page in raw_response.get("pages",[])).lower().replace(",","")
   for num in sorted(extract_numeric(extracted_data)):
      if num not in content:
        errors.append(f"Unverified value '{num}' not found in source document.")
   return errors
         

def count_leaf_fields(data: Any) -> tuple[int, int]:
    """Returns (populated_leaves, total_leaves) across nested dicts and lists."""
    if isinstance(data, dict):
        if not data:
            return (0, 0)
        pop, tot = 0, 0
        for v in data.values():
            p, t = count_leaf_fields(v)
            pop += p
            tot += t
        return (pop, tot)
    if isinstance(data, list):
        if not data:
            return (0, 0)
        pop, tot = 0, 0
        for item in data:
            p, t = count_leaf_fields(item)
            pop += p
            tot += t
        return (pop, tot)
    is_pop = 1 if (data is not None and str(data).strip() != "") else 0
    return (is_pop, 1)


def compute_confidence(
    extracted: Extracted,
    total_nums: int,
    unverified_nums: int,
) -> float:
    """Computes a deterministic confidence score between 0.0 and 1.0."""
    pop_fields, total_fields = count_leaf_fields(extracted.extracted_data)
    if total_fields == 0 or pop_fields == 0:
        return 0.0

    
    completeness = pop_fields / total_fields

    
    grounding = 1.0 if total_nums == 0 else (total_nums - unverified_nums) / total_nums

    
    meta_score = 1.0
    if extracted.doc_type == "unknown":
        meta_score -= 0.5
    if extracted.language == "unknown":
        meta_score -= 0.25
    if extracted.validation_errors:
        meta_score -= 0.25

    score = (0.4 * completeness) + (0.4 * grounding) + (0.2 * max(meta_score, 0.0))
    return round(max(0.0, min(1.0, score)), 2)

def validate_extraction(extracted : Extracted , raw_response : dict) -> Extracted:
   if  len(extracted.validation_errors) != 0:
      return extracted
   if not extracted.extracted_data or not inner_check(extracted.extracted_data):
      extracted.validation_errors.append("Extraction returned no data.")
      return extracted
   extracted_nums = extract_numeric(extracted.extracted_data)
   grounding_errors = checking(extracted.extracted_data, raw_response)
   if grounding_errors:
        extracted.validation_errors.extend(grounding_errors)
   if extracted.doc_type == "unknown":
       extracted.validation_errors.append("Document category could not be determined")
   pages = raw_response.get("pages", [])
   if extracted.total_pages <= 0 or extracted.total_pages != len(pages):
        extracted.validation_errors.append(
            f"Page count mismatch: expected {len(pages)}, got {extracted.total_pages}."
        )
   extracted.confidence_score = compute_confidence(
        extracted,
        total_nums=len(extracted_nums),
        unverified_nums=len(grounding_errors),
    )
   
   return extracted




