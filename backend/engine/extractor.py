"""
PDF text extraction using PyMuPDF (fitz).

Extracts text from every page of an uploaded PDF notice.
Handles scanned PDFs gracefully (returns empty text with a warning).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of extracting text from a PDF."""
    text: str
    page_count: int
    warnings: list[str]


def extract_text_from_pdf(pdf_path: str | Path) -> ExtractionResult:
    """
    Extract text from a PDF file using PyMuPDF.

    Parameters
    ----------
    pdf_path : str or Path
        Absolute path to the PDF file.

    Returns
    -------
    ExtractionResult
        Extracted text, page count, and any warnings.

    Raises
    ------
    FileNotFoundError
        If the PDF file does not exist.
    ValueError
        If the file is not a valid PDF.
    """
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {pdf_path.suffix}")

    warnings: list[str] = []
    pages_text: list[str] = []

    try:
        doc = fitz.open(str(pdf_path))
    except Exception as exc:
        raise ValueError(f"Could not open PDF: {exc}") from exc

    try:
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")

            if text.strip():
                pages_text.append(text)
            else:
                # Page has no extractable text — likely scanned
                warnings.append(
                    f"Page {page_num + 1}: No text extracted (may be scanned image). "
                    "OCR is not enabled in this version."
                )
                logger.warning(
                    "Page %d of %s has no extractable text.",
                    page_num + 1,
                    pdf_path.name,
                )

        full_text = "\n\n".join(pages_text)

        if not full_text.strip():
            warnings.append(
                "No text could be extracted from the entire document. "
                "The PDF may be a scanned image. OCR support will be "
                "added in a future release."
            )

        return ExtractionResult(
            text=full_text,
            page_count=len(doc),
            warnings=warnings,
        )

    finally:
        doc.close()


def extract_metadata(pdf_path: str | Path) -> dict:
    """
    Extract PDF metadata (author, creation date, etc.).

    Returns a dict with available metadata fields.
    """
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    try:
        meta = doc.metadata or {}
        return {
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "subject": meta.get("subject", ""),
            "creator": meta.get("creator", ""),
            "producer": meta.get("producer", ""),
            "creation_date": meta.get("creationDate", ""),
            "mod_date": meta.get("modDate", ""),
            "page_count": len(doc),
        }
    finally:
        doc.close()
