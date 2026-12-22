from io import BytesIO

import fitz


def extract_pdf_text(content: bytes) -> str:
    if not content:
        raise ValueError("Empty PDF response.")
    try:
        with fitz.open(stream=BytesIO(content), filetype="pdf") as document:
            if document.is_encrypted:
                raise ValueError("Encrypted PDF cannot be processed safely.")
            text = "\n".join(page.get_text("text") for page in document)
            if not text.strip():
                return ""
            return text
    except (fitz.FileDataError, RuntimeError) as exc:
        raise ValueError("Invalid PDF response.") from exc
