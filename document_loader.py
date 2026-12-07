'''Converts raw files (PDFs, images, DOCX, TXT) into plain, unstructured text—just reading the words off the page.'''

from ollama import chat
from ollama import ChatResponse
from pathlib import Path
from config import (VISION_EXTENSIONS, TEXT_EXTENSIONS, MODEL_NAME, MODEL_OPTIONS,
                    MAX_PDF_PAGES,IMG_RES)
import sys
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
import zipfile
import pymupdf

def image_transcriber(image_source : Path | bytes) -> str:
    '''HELPS TO EXTRACT IMAGE CONTENT'''
    response : ChatResponse = chat(
            model= MODEL_NAME,
            messages = [{'role' : 'user' , 'content': 'Transcribe all visible text in this image accurately.', 'images': [image_source]}],
            options= MODEL_OPTIONS        
    )
    
    return response.message.content.strip()



def pdf_extractor(path : Path) -> dict:
   
   page_types = []
   extracted_pages = []
   with  pymupdf.open(path) as doc:
    if len(doc) > MAX_PDF_PAGES:
        raise ValueError(f"PDF exceeds max page limit ({len(doc)} > {MAX_PDF_PAGES})")
    
    for i, page in enumerate(doc):
        text = page.get_text().strip()
        image = page.get_images()
        page_num = i + 1

        if text and not image:
            page_types.append("Normal")
            extracted_pages.append(
                    {"page": page_num, "type": "Normal", "content": text}
                )
        elif image and not text:
                page_types.append("Scanned")
                pix = page.get_pixmap(dpi = 180).tobytes("png")
                ocr_text = image_transcriber(pix)
                extracted_pages.append(
                    {"page": page_num, "type": "Scanned", "content": ocr_text}
                )
        elif text and image:
                page_types.append('Hybrid')
                page_types.append("Hybrid")
                img_bytes = page.get_pixmap(dpi=IMG_RES).tobytes("png")
                ocr_text = image_transcriber(img_bytes)
                combined = f"{text}\n\n[Visual Content]\n{ocr_text}".strip()
                extracted_pages.append(
                    {"page": page_num, "type": "Hybrid", "content": combined}
                )
        else:
                page_types.append("Invalid")
                extracted_pages.append(
                    {"page": page_num, "type": "Invalid", "content": ""}
                )

    valid_types = {t for t in page_types if t!= "Invalid"}
    if not valid_types:
            pdf_type = "Invalid"
    elif len(valid_types) == 1:
            pdf_type = valid_types.pop()
    else:
            pdf_type = "Hybrid"
    return {
         'file' : path.name,
         'document_type' : pdf_type,
         'pages' : extracted_pages
    }



def doc_extractor(path : Path) -> dict:  
    with zipfile.ZipFile(path, mode='r') as zf:
        image_files = [f for f in zf.namelist() if f.startswith("word/media/")]
        image_bytes = [zf.read(f)  for f  in image_files]
        
    text_blocks = []
    doc=  Document(path)
    for block in doc.iter_inner_content():
        if isinstance(block,Paragraph):
            if block.text.strip():
                text_blocks.append(block.text.strip())
        elif isinstance(block,Table):
            for r in block.rows:
                text_blocks.append("|".join(c.text.strip() for c in r.cells))

    extracted_text = "\n".join(text_blocks)
    image_text = [image_transcriber(image) for image in image_bytes]

    if len(extracted_text) > 100 and not image_bytes:
        doc_type = "Normal"
    elif image_bytes and not extracted_text:
        doc_type = "Scanned"
    elif extracted_text and image_bytes:
        doc_type = "Hybrid"
    else:
        doc_type = "Invalid"

    combined_text = [p for p in [extracted_text , '\n\n'.join(image_text)] if p]
    return {
        "file": path.name,
        "document_type": doc_type,
        "pages": [
            {   "page" : 1,
                "type": doc_type,
                "content": "\n\n".join(combined_text),
            }
        ],
    }
        
def txt_extractor(path : Path) -> dict:
            content = path.read_text(encoding= 'utf-8').strip()
            return {
                'file' : path.name,
                "document_type": "Normal" if content else "Invalid",
        "pages": [{"page": 1, "type": "Normal", "content": content}],
   
 } 

def image_extractor(path: Path) -> dict:
     content = image_transcriber(path)
     return   {
          "file": path.name,
        "document_type": "Scanned",
        "pages": [{"page": 1, "type": "Scanned", "content": content}],
     }    

def doc_loader(file_path : str | Path) -> str:
    path  = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    file_type = path.suffix.lower()
    if file_type in VISION_EXTENSIONS:
      return image_extractor(path)
    elif file_type == '.pdf':
        return pdf_extractor(path)
    elif file_type == '.docx':
        return doc_extractor(path)
    elif file_type == '.txt':
        return txt_extractor(path)
    else:
        raise ValueError(f"Unsupported file format: {file_type}")



