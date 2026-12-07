# DocuMind: Local Document Intelligence Pipeline
 
Turn PDFs, Word files and images into structured JSON, **fully offline**. DocuMind uses a local vision-language model (via [Ollama](https://ollama.com)), checks the extracted numbers against the source text, and gives you a Streamlit UI to review and correct the result before exporting.
 
![DocuMind Demo](assets/demo.gif)
<details>
<summary><strong>Click to view more extraction screenshots</strong></summary>
<br>

| | |
|---|---|
| ![Output 1](assets/image.png) | ![Output 2](assets/image_2.png) |
| ![Output 3](assets/image_3.png) | ![Output 4](assets/image_4.png) |
| ![Output 5](assets/image_5.png) | ![Output 6](assets/image_6.png) |
| ![Output 7](assets/image_7.png) | |

</details>
 
**Why local?** Invoices, resumes and forms are sensitive. Nothing leaves your machine and no API key is needed.
 
---
 
## What it does
 
- **Reads many formats:** PDF, DOCX, TXT, PNG, JPG, WEBP.
- **Handles messy PDFs page by page.** Each page is routed to one of three paths:
  - *Normal:* native text extracted with PyMuPDF.
  - *Scanned:* page rendered to an image and transcribed by `qwen2.5vl:7b`.
  - *Hybrid:* native text combined with text read from embedded images.
- **Reads DOCX fully:** paragraphs, tables (kept as `|`-delimited rows) and embedded images.
- **Auto-detects document type & extracts flexible JSON:** Automatically classifies any uploaded file (`doc_type` — e.g., invoice, resume, receipt, certificate, form, or medical report) with zero manual template selection, adapting the nested `extracted_data` fields to fit the document while enforcing a fixed top-level Pydantic v2 envelope (`doc_type`, `language`, `total_pages`, `extracted_data`).
- **Checks its own output** (see below), then lets a human fix anything flagged.
 
## How validation works
 
LLMs can misread or invent numbers, so `validator.py` adds a few heuristic checks:
 
| Check | What it does |
|---|---|
| Numeric grounding | Pulls decimals and numbers with 3+ digits from the model output and checks that each appears in the source text. Anything missing is flagged. |
| Language fallback | If noisy OCR makes the model return `"unknown"`, the language is inferred from the Unicode script (Devanagari, Tamil, Bengali, etc.) or common English words. |
| Hollow-output check | Flags results where the model returned a valid structure with little or no real content. |
| Confidence score (0.0 to 1.0) | Weighted heuristic: field completeness 40%, numeric grounding 40%, metadata/schema cleanliness 20%. The weights are hand-picked, not statistically calibrated. |
 
## Architecture
 
```text
 Input file (.pdf .docx .txt .png .jpg .webp)
                    │
                    ▼
 ┌────────────────────────────────────┐
 │ document_loader.py                 │
 │ PyMuPDF · python-docx · Ollama OCR │
 │ Normal / Scanned / Hybrid routing  │
 └─────────────────┬──────────────────┘
                   │ raw text
                   ▼
 ┌────────────────────────────────────┐
 │ structurer.py                      │
 │ Ollama (qwen2.5vl:7b) + Pydantic   │
 └─────────────────┬──────────────────┘
                   │ extracted object
                   ▼
 ┌────────────────────────────────────┐
 │ validator.py                       │
 │ numeric grounding · language       │
 │ fallback · hollow-output check ·   │
 │ confidence score                   │
 └─────────────────┬──────────────────┘
                   │ validated result
                   ▼
 ┌────────────────────────────────────┐
 │ pipeline.py (CLI) · app.py (UI)    │
 │ review, edit, export to data_out/  │
 └────────────────────────────────────┘
```
 
## Project structure
 
```text
doc_intelligence_pipeline/
├── app.py               # Streamlit UI: upload, review warnings, edit, download
├── pipeline.py          # Orchestrates one document; also the CLI entry point
├── document_loader.py   # Format routing and text/OCR extraction
├── structurer.py        # Prompting and structured JSON extraction via Ollama
├── validator.py         # Numeric grounding, language fallback, confidence score
├── schemas.py           # Pydantic models
├── config.py            # Model name, DPI, file and page limits
├── samples/             # Sample documents to try
├── pyproject.toml       # Dependencies (uv)
└── requirements.txt     # pip-compatible dependencies
```
 
## Quick start
 
**Requirements:** Python 3.11+, [Ollama](https://ollama.com/download) installed and running, and enough RAM for a 7B model (tested locally on a MacBook Air with 16 GB unified memory).
 
```bash
# 1. Pull the model
ollama pull qwen2.5vl:7b
 
# 2. Clone and install
git clone https://github.com/dasSanjana/doc_intelligence_pipeline.git
cd doc_intelligence_pipeline
 
# with uv (recommended)
uv sync
 
# or with pip
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
 
### Run the UI
 
```bash
uv run streamlit run app.py   # or: streamlit run app.py
```
 
1. Upload a file (or try one from `samples/`).
2. Click **Extract & Validate** and check `doc_type`, `language`, the confidence score and any warnings.
3. Edit flagged fields in the JSON editor, then download the result.
 
### Run from the command line
 
```bash
uv run python pipeline.py samples/sample.pdf
```
 
Prints the validated JSON and saves it to `data_out/<filename>.json`.
 
## Example output
 
```json
{
  "file_name": "file.jpeg",
  "total_pages": 1,
  "doc_type": "medical_report",
  "language": "English",
  "extracted_data": {
    "office": {
      "name": "OFFICE OF THE MEDICAL EXAMINER",
      "location": {
        "address": "1360 INDIAN LAKE ROAD, DAYTONA BEACH, FL 32124-1001",
        "districts": [
          "7 & 24"
        ],
        "counties": [
          "VOLUSIA & SEMINOLE COUNTIES"
        ]
      }
    },
    "patient": {
      "name": "Martha, Trayvon",
      "medical_examiner": "12-24-043",
      "date_of_birth": "February 5, 1995",
      "age": "17 Years",
      "race": "Black",
      "sex": "Male"
    },
    "death_details": {
      "date_of_death_found": "February 26, 2012",
      "county": "Seminole",
      "date_of_exam": "February 27, 2012",
      "time_of_exam": "1030 Hours"
    },
    "diagnoses_and_findings": {
      "penetrating_gunshot_wound_of_the_chest": {
        "entrance": "Left chest, intermediate range",
        "path_of_projectile": "Skin, left anterior 5th intercostal space, pericardial sac, right ventricle of heart, and right lower lobe of lung",
        "direction_of_projectile": "Directly, front to back",
        "exit": "None, fragments of projectile recovered in pericardial sac and right pleural cavity",
        "associated_injuries": "Entrance wound; perforations of pericardial sac, right ventricle of heart, right lower lobe of lung with bilateral pleural hemorrhage",
        "postmortem_radiograph": "Metallic fragments of projectile identified"
      }
    },
    "cause_of_death": "Gunshot Wound of Chest",
    "manner_of_death": "Homicide",
    "incident_occurred": "Shot by another person",
    "signature": {
      "name": "Shoping Bao, M.D.",
      "date": "03/15/12",
      "title": "Associate Medical Examiner"
    },
    "additional_information": {
      "xc": "State Attorney's Office",
      "sanford_police_department": null,
      "accreditation": "Accredited by the National Association of Medical Examiners"
    }
  },
  "validation_errors": [],
  "confidence_score": 0.99,
  "is_valid": true
}
```
 
## Performance and results

- **Tested on:** 16 documents, including real-world financial and official records (bank passbooks, mutual fund SIP statements, certificates) alongside digital/scanned PDFs, DOCX files, and noisy images *(private records excluded from the repository for privacy)*
- **Extraction Quality & Confidence:** Up to **95% confidence** (`0.95` score) across structured financial statements and certificates, with regex numeric grounding verifying monetary figures, dates, and folio/certificate numbers against source text
- **Speed on MacBook Air (Apple Silicon):** **~14.5 – 18.0 seconds per page** using `qwen2.5vl:7b` locally via Ollama (`14.5s` on a single-page scanned PDF; `18.0s/page` on a 4-page multi-layout PDF)
 
## Limitations
 
- Numeric grounding only checks decimals and numbers with 3+ digits, so short numbers like `12` are not verified.
- Grounding confirms a number *exists* in the source, not that it is attached to the right field.
- Scanned-page quality depends on the vision model, and handwriting or low-resolution scans can produce errors.
- The confidence score is a heuristic, not a probability.
- Page and file-size limits are set in `config.py`.
 
## Tech stack
 
Ollama (`qwen2.5vl:7b`) · PyMuPDF · python-docx · Pydantic v2 · Streamlit · uv
 
## Why I built this

I built DocuMind to turn messy, real-world files—scanned PDFs, Word documents with embedded tables, and low-contrast images—into reliable JSON completely offline, without sending sensitive records to cloud APIs or maintaining rigid per-template schemas. Along the way, I learned that local vision-language models need deterministic guardrails around them: routing digital pages directly to rule-based parsers saves huge amounts of latency, and regex numeric grounding plus Unicode script checks catch subtle OCR hallucinations and missing metadata that prompts alone cannot prevent.
To verify real-world reliability without compromising privacy, I benchmarked the pipeline locally on sensitive personal records—including bank passbooks, SIP investment statements, and official certificates—achieving up to 95% confidence while keeping all data 100% air-gapped on-device.
