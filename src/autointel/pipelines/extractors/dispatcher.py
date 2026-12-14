"""Unified extractor registry dispatching by file extension."""

from pathlib import Path
from autointel.pipelines.extractors.markup_extractor import HtmlMarkupExtractor
from autointel.pipelines.extractors.office_suite_extractor import OfficeDocumentExtractor
from autointel.pipelines.extractors.pdf_ocr_extractor import DocumentAiPdfExtractor
from autointel.pipelines.extractors.plaintext_extractor import PlaintextExtractor

_pdf_extractor = DocumentAiPdfExtractor()


def extract_document_text(file_path: str) -> str:
    """Select the appropriate parser for file_path and return extracted text."""
    suffix = Path(file_path).suffix.lower()

    if suffix == ".pdf":
        return _pdf_extractor.extract(file_path)
    if suffix in {".html", ".htm"}:
        return HtmlMarkupExtractor.extract(file_path)
    if suffix == ".txt":
        return PlaintextExtractor.extract(file_path)
    if suffix in {".docx", ".pptx"}:
        return OfficeDocumentExtractor.extract(file_path)

    raise ValueError(f"Unsupported document extension: {suffix}")
