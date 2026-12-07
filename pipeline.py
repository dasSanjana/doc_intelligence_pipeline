from pathlib import Path
import sys
from document_loader import doc_loader
from structurer import main_extraction
from validator import validate_extraction
from schemas import Extracted
from config import OUTPUT




def process_document(file_path: str|Path) -> Extracted:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return Extracted(
            file_name=str(path),
            total_pages=0,
            doc_type="unknown",
            language="unknown",
            extracted_data={},
            validation_errors=[f"File not found: {path}"],
        )
    loaded = doc_loader(str(path))
    structured = main_extraction(loaded)
    validated = validate_extraction(structured,loaded)
    return validated

def save_result(result:Extracted,output_dir:str | Path = "data_out") -> Path:
   output_dir = OUTPUT
   output_dir.mkdir(parents=True, exist_ok=True)
   out_path = output_dir / f"{Path(result.file_name).stem}.json"
   out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
   return out_path

if __name__ == "__main__":
    if len(sys.argv[1]) < 2:
        print("Usage: python pipeline.py <path_to_document>")
        sys.exit(1)

    result = process_document(sys.argv[1])
    saved_path = save_result(result)
    print(f"Saved to {saved_path} | Valid: {result.is_valid}")
    print(result.model_dump_json(indent=2))