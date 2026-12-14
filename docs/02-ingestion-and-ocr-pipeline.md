# Ingestion and OCR Pipeline

The autonomous ingestion subsystem (`src/autointel/pipelines/`) converts heterogeneous enterprise artifacts into normalized, 768-dimensional semantic vectors stored in Qdrant while preserving raw and parsed artifacts in Cloud Storage.

## Supported Artifact Formats

| Extension | Extractor Class | Strategy |
| :--- | :--- | :--- |
| `.pdf` | `DocumentAiPdfExtractor` | Sends PDFs to Google Cloud Document AI; splits files exceeding 15 pages into sequential in-memory PDF windows using `pypdf`. |
| `.html`, `.htm` | `HtmlMarkupExtractor` | Parses markup via BeautifulSoup, decomposes `<script>`, `<style>`, `<meta>`, `<noscript>`, and `<svg>` tags, and normalizes whitespace. |
| `.docx`, `.pptx` | `OfficeDocumentExtractor` | Extracts structural elements locally using `unstructured.partition.auto.partition`. |
| `.txt` | `PlaintextExtractor` | Reads UTF-8 text streams permissively. |

## Paragraph-Aligned Segmentation

`ParagraphSegmenter` divides extracted text along double-newline boundaries (`\n\n`) up to a configurable ceiling (`max_chars=1500`). Keeping whole paragraphs intact reduces broken sentences and preserves context for downstream cross-encoder scoring.

## Dual-Bucket Eventarc Loop Prevention

To prevent recursive triggers, the platform isolates raw inputs from processed JSON payloads across two buckets:

1. **Landing Bucket (`GCS_LANDING_BUCKET`)**: Watched by Eventarc (`google.cloud.storage.object.v1.finalized`). When a file lands here, `handle_gcs_eventarc` queues `process_gcs_event_object` with `bypass_landing_upload=True`.
2. **Curated Bucket (`GCS_CURATED_BUCKET`)**: Stores `{corpus_tier}/{document_name}.json` containing extracted segments. No Eventarc trigger watches this bucket.

## Batch CLI Execution

```bash
PYTHONPATH=src python -m autointel.pipelines.ingest_worker datasets --recreate
```
