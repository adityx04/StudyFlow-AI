from io import BytesIO
import fitz

MAX_FILE_MB = 20
MAX_TEXT_CHARS = 120000

def extract_pdf(uploaded_file) -> tuple[str, int]:
    # Streamlit provides getvalue(); Django UploadedFile provides read().
    raw = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()
    if len(raw) > MAX_FILE_MB*1024*1024: raise ValueError(f"Please upload PDFs smaller than {MAX_FILE_MB} MB.")
    try: doc=fitz.open(stream=BytesIO(raw), filetype="pdf")
    except Exception as e: raise ValueError("This file is not a readable PDF.") from e
    try:
        text="\n".join(page.get_text("text") for page in doc)[:MAX_TEXT_CHARS]
        if len(text.strip()) < 80: raise ValueError("No selectable text was found. This may be a scanned/image PDF; run OCR first and upload the OCR-enabled version.")
        return text, doc.page_count
    finally: doc.close()
