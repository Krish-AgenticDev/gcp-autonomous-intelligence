"""Paragraph-aligned text segmentation for preserving semantic coherence."""

from typing import List
import logfire


class ParagraphSegmenter:
    """Splits long extracted documents into bounded passages along paragraph boundaries."""

    def __init__(self, max_chars: int = 1500) -> None:
        self.max_chars = max_chars

    def segment(self, raw_text: str) -> List[str]:
        """Partition raw_text into non-empty chunks respecting paragraph boundaries."""
        with logfire.span("Pipeline: Text Segmentation", char_count=len(raw_text)):
            if not raw_text or not raw_text.strip():
                return []

            blocks = [blk.strip() for blk in raw_text.split("\n\n") if blk.strip()]
            passages: List[str] = []
            buffer: List[str] = []
            buffer_len = 0

            for block in blocks:
                projected = buffer_len + len(block) + (2 if buffer else 0)
                if projected <= self.max_chars or not buffer:
                    buffer.append(block)
                    buffer_len = projected
                else:
                    passages.append("\n\n".join(buffer))
                    buffer = [block]
                    buffer_len = len(block)

            if buffer:
                passages.append("\n\n".join(buffer))

            logfire.info(f"Produced {len(passages)} document segments")
            return passages
