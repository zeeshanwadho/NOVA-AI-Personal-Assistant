from io import BytesIO
from pypdf import PdfReader
from docx import Document

def extract_text(filename, file_bytes):
    name = filename.lower()
    if name.endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(file_bytes)).pages)
    if name.endswith(".docx"):
        return "\n".join(p.text for p in Document(BytesIO(file_bytes)).paragraphs)
    if name.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="replace")
    raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")
