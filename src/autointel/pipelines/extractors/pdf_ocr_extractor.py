"""Google Cloud Document AI PDF extractor with automatic page-window batching."""

import io
from typing import List, Optional
import logfire
from google.cloud import documentai
from pypdf import PdfReader, PdfWriter

from autointel.core.settings import get_platform_config


class DocumentAiPdfExtractor:
    """Parses PDFs via Document AI, slicing multi-page files into synchronous windows."""

    SYNC_PAGE_CEILING = 15

    def __init__(self) -> None:
        self._client: Optional[documentai.DocumentProcessorServiceClient] = None

    def _get_client(self) -> documentai.DocumentProcessorServiceClient:
        if self._client is None:
            self._client = documentai.DocumentProcessorServiceClient()
        return self._client

    def _processor_resource_name(self) -> str:
        cfg = get_platform_config()
        return self._get_client().processor_path(
            cfg.gcp_project_id,
            cfg.docai_region,
            cfg.docai_processor_id,
        )

    def _invoke_processor(self, pdf_bytes: bytes, processor_name: str) -> str:
        raw_doc = documentai.RawDocument(content=pdf_bytes, mime_type="application/pdf")
        request = documentai.ProcessRequest(name=processor_name, raw_document=raw_doc)
        outcome = self._get_client().process_document(request=request)
        return outcome.document.text

    def extract(self, source_path: str) -> str:
        """Extract OCR and layout-aware text from any PDF regardless of page count."""
        with logfire.span("Extractor: Document AI PDF", path=source_path):
            reader = PdfReader(source_path)
            page_total = len(reader.pages)
            processor_name = self._processor_resource_name()
            logfire.info(f"Processing PDF with {page_total} pages via Document AI")

            if page_total <= self.SYNC_PAGE_CEILING:
                with open(source_path, "rb") as handle:
                    return self._invoke_processor(handle.read(), processor_name)

            text_segments: List[str] = []
            for start_idx in range(0, page_total, self.SYNC_PAGE_CEILING):
                end_idx = min(start_idx + self.SYNC_PAGE_CEILING, page_total)
                writer = PdfWriter()
                for page_idx in range(start_idx, end_idx):
                    writer.add_page(reader.pages[page_idx])

                buffer = io.BytesIO()
                writer.write(buffer)
                window_bytes = buffer.getvalue()

                with logfire.span(f"Document AI Window {start_idx + 1}-{end_idx}"):
                    window_text = self._invoke_processor(window_bytes, processor_name)
                    text_segments.append(window_text)

            merged = "\n".join(text_segments)
            logfire.info(f"Completed multi-window PDF extraction ({len(merged)} chars)")
            return merged
