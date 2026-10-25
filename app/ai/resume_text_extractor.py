"""Extract selectable plain text from the configured resume PDF."""

from pypdf import PdfReader

from app.config.settings import settings


def extract_resume_text() -> str:
    """Return plain text from the PDF at the configured resume path.

    Pages are returned in document order and separated by blank lines. This
    extracts text already present in the PDF; it does not perform OCR or AI
    parsing.

    Raises:
        FileNotFoundError: The configured resume PDF does not exist.
        ValueError: The PDF contains no extractable text, as may happen with a
            scanned or image-only document.
    """
    pdf_path = settings.resume_pdf_path
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Resume PDF not found: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    page_texts = [
        text.strip()
        for page in reader.pages
        if (text := page.extract_text()) and text.strip()
    ]
    resume_text = "\n\n".join(page_texts)
    if not resume_text:
        raise ValueError(
            f"No extractable text found in resume PDF: {pdf_path}. "
            "The file may be scanned or image-only."
        )

    return resume_text
