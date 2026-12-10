
from io import BytesIO

from docx import Document
from pypdf import PdfReader


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def extract_resume(uploaded_file):
    """
    Extract text plus document facts used by the ATS checks.

    Returns {"text": str, "pages": int or None, "file_type": "pdf"|"docx"}.
    Word files have no fixed page count until printed, so pages is None.
    """

    text = extract_resume_text(uploaded_file)
    name = uploaded_file.name.lower()
    pages = None

    if name.endswith(".pdf"):
        try:
            pages = len(PdfReader(BytesIO(uploaded_file.getvalue())).pages)
        except Exception:
            pages = None

    return {"text": text, "pages": pages, "file_type": "pdf" if name.endswith(".pdf") else "docx"}


def extract_resume_text(uploaded_file):
    """
    Extract text from an uploaded PDF or DOCX resume.

    Args:
        uploaded_file: Streamlit UploadedFile object.

    Returns:
        Extracted resume text as a string.

    Raises:
        ValueError: If the file is invalid or unsupported.
    """

    if uploaded_file is None:
        raise ValueError("Please upload a resume.")

    file_name = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()

    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 10 MB.")

    try:
        if file_name.endswith(".pdf"):
            text = _extract_pdf_text(file_bytes)

        elif file_name.endswith(".docx"):
            text = _extract_docx_text(file_bytes)

        else:
            raise ValueError(
                "Unsupported file format. Please upload a PDF or DOCX file."
            )

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read this resume. Please upload a valid PDF or DOCX file."
        ) from error

    text = "\n".join(
        line.strip()
        for line in text.splitlines()
        if line.strip()
    )

    if not text.strip():
        raise ValueError(
            "No readable text was found. "
            "Scanned or image-only PDFs are not supported yet."
        )

    return text


def _extract_pdf_text(file_bytes):
    """Extract text from a PDF document."""

    reader = PdfReader(BytesIO(file_bytes))

    if reader.is_encrypted:
        raise ValueError(
            "This PDF is password-protected. Please upload an unlocked PDF."
        )

    extracted_pages = []

    for page in reader.pages:
        page_text = page.extract_text() or ""
        extracted_pages.append(page_text)

    return "\n".join(extracted_pages)


def _extract_docx_text(file_bytes):
    """Extract paragraphs and table content from a DOCX document."""

    document = Document(BytesIO(file_bytes))

    extracted_content = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            extracted_content.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            row_content = [
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            ]

            if row_content:
                extracted_content.append(" | ".join(row_content))

    return "\n".join(extracted_content)
