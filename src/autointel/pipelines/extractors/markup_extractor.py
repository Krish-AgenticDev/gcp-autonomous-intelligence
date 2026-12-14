"""HTML markup cleaner and readable text extractor."""

import logfire
from bs4 import BeautifulSoup


class HtmlMarkupExtractor:
    """Strips non-content tags and normalizes whitespace from HTML documents."""

    IGNORED_TAGS = ("script", "style", "meta", "noscript", "svg")

    @classmethod
    def extract(cls, source_path: str) -> str:
        with logfire.span("Extractor: HTML Markup", path=source_path):
            with open(source_path, "r", encoding="utf-8", errors="ignore") as handle:
                raw_html = handle.read()

            parser = BeautifulSoup(raw_html, "html.parser")
            for element in parser(list(cls.IGNORED_TAGS)):
                element.decompose()

            extracted = parser.get_text(separator="\n")
            normalized_lines = []
            for line in extracted.splitlines():
                collapsed = " ".join(part.strip() for part in line.split("  ") if part.strip())
                if collapsed:
                    normalized_lines.append(collapsed)

            return "\n".join(normalized_lines)
