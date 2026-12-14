"""Office Open XML (.docx, .pptx) document extractor."""

import logfire
from unstructured.partition.auto import partition


class OfficeDocumentExtractor:
    """Extracts structured text blocks from Word and PowerPoint artifacts."""

    @staticmethod
    def extract(source_path: str) -> str:
        with logfire.span("Extractor: Office Suite", path=source_path):
            nodes = partition(filename=source_path)
            combined = "\n".join(str(node) for node in nodes)
            if not combined.strip():
                logfire.warning(f"Office extractor returned blank output for {source_path}")
            else:
                logfire.info(f"Extracted {len(combined)} characters from Office artifact")
            return combined
