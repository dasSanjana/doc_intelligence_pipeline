import json
from pathlib import Path
import tempfile
import streamlit as st

from pipeline import process_document, save_result

st.set_page_config(page_title="DocuMind", page_icon="📄", layout="wide")
st.title("DocuMind — Schema-Free Document Intelligence")
st.caption("Upload a PDF, DOCX, TXT, or Image to extract, validate, and review structured JSON locally.")

uploaded_file = st.file_uploader(
    "Choose a document",
    type=["pdf", "docx", "txt", "png", "jpg", "jpeg"],
)

if uploaded_file is not None:
    if st.button("Extract & Validate", type="primary"):
        suffix = Path(uploaded_file.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.getbuffer())
            tmp_path = Path(tmp.name)

        try:
            with st.spinner(f"Processing {uploaded_file.name} with Ollama..."):
                result = process_document(tmp_path)
                result.file_name = uploaded_file.name
                saved_path = save_result(result)
                st.session_state["result"] = result
                st.session_state["saved_path"] = str(saved_path)
        finally:
            tmp_path.unlink(missing_ok=True)

if "result" in st.session_state:
    result = st.session_state["result"]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Document Type", result.doc_type)
    col2.metric("Language", result.language)
    col3.metric("Total Pages", result.total_pages)
    col4.metric("Confidence", f"{int(result.confidence_score * 100)}%")
    col5.metric("Validation Status", "Valid" if result.is_valid else "Needs Review")
    
    if result.validation_errors:
        st.warning("Validation Warnings:\n" + "\n".join(f"- {err}" for err in result.validation_errors))
    else:
        st.success(f"All grounding and schema checks passed. Saved to `{st.session_state['saved_path']}`.")

    left, right = st.columns(2)

    with left:
        st.subheader("Extracted JSON")
        st.json(result.extracted_data)

    with right:
        st.subheader("Human Review & Edit")
        edited_text = st.text_area(
            "Edit extracted_data JSON if needed:",
            value=json.dumps(result.extracted_data, indent=2),
            height=350,
        )
        if st.button("Save Reviewed JSON"):
            try:
                result.extracted_data = json.loads(edited_text)
                saved_path = save_result(result)
                st.success(f"Updated JSON saved to `{saved_path}`.")
            except json.JSONDecodeError as e:
                st.error(f"Invalid JSON syntax: {e}")

    st.download_button(
        label="Download Full Output (.json)",
        data=result.model_dump_json(indent=2),
        file_name=f"{Path(result.file_name).stem}.json",
        mime="application/json",
    )