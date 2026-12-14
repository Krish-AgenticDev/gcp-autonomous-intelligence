"""Plain-text document extractor."""

import logfire


class PlaintextExtractor:
    """Reads UTF-8 compatible plain text files with permissive error handling."""

    @staticmethod
    def extract(source_path: str) -> str:
        with logfire.span("Extractor: Plaintext", path=source_path):
            with open(source_path, "r", encoding="utf-8", errors="ignore") as handle:
                return handle.read()
