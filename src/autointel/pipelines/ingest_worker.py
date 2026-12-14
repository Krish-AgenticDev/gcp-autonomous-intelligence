"""Eventarc ingestion worker and CLI batch corpus indexer."""

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Optional

import logfire
from fastapi import BackgroundTasks, FastAPI, Request, status
from fastapi.responses import JSONResponse
from google.cloud import storage
from qdrant_client.http import models as qdrant_models

from autointel.core.telemetry import TelemetryBootstrap

TelemetryBootstrap.activate(service_name="autointel-ingest-worker")

from autointel.core.settings import get_platform_config
from autointel.knowledge.embedder import get_embedding_client
from autointel.knowledge.vector_store import get_index_gateway
from autointel.pipelines.extractors.dispatcher import extract_document_text
from autointel.pipelines.segmentation.paragraph_segmenter import ParagraphSegmenter


class StorageArtifactRelay:
    """Handles GCS artifact uploads and temporary downloads."""

    def __init__(self, project_id: str) -> None:
        self._gcs = storage.Client(project=project_id)

    def publish_file(self, local_path: str, bucket_name: str, object_key: str) -> None:
        with logfire.span("GCS: Publish Artifact", bucket=bucket_name, key=object_key):
            try:
                bucket = self._gcs.bucket(bucket_name)
                blob = bucket.blob(object_key)
                blob.upload_from_filename(local_path)
                logfire.info(f"Published artifact gs://{bucket_name}/{object_key}")
            except Exception as exc:
                logfire.error(f"GCS artifact upload failed: {exc}")

    def publish_json(self, payload: Any, bucket_name: str, object_key: str) -> None:
        with logfire.span("GCS: Publish Curated JSON", bucket=bucket_name, key=object_key):
            try:
                bucket = self._gcs.bucket(bucket_name)
                blob = bucket.blob(object_key)
                blob.upload_from_string(
                    json.dumps(payload),
                    content_type="application/json",
                )
                logfire.info(f"Published curated metadata gs://{bucket_name}/{object_key}")
            except Exception as exc:
                logfire.error(f"GCS curated upload failed: {exc}")

    def download_to_temp(self, bucket_name: str, object_key: str, suffix: str) -> str:
        temp_handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        temp_path = temp_handle.name
        temp_handle.close()
        bucket = self._gcs.bucket(bucket_name)
        blob = bucket.blob(object_key)
        blob.download_to_filename(temp_path)
        return temp_path


class DocumentIngestionCoordinator:
    """Orchestrates extraction, segmentation, embedding, and Qdrant indexing."""

    def __init__(self) -> None:
        self._cfg = get_platform_config()
        self._relay = StorageArtifactRelay(project_id=self._cfg.gcp_project_id)
        self._segmenter = ParagraphSegmenter(max_chars=1500)
        self._embedder = get_embedding_client()
        self._index = get_index_gateway()

    def process_single_artifact(
        self,
        local_path: str,
        document_name: str,
        corpus_tier: str,
        bypass_landing_upload: bool = False,
    ) -> None:
        """Process one local artifact end-to-end into GCS curated store and Qdrant."""
        landing_key = f"{corpus_tier}/{document_name}"

        with logfire.span("Pipeline: Ingest Artifact", document=document_name, tier=corpus_tier):
            try:
                if not bypass_landing_upload:
                    self._relay.publish_file(local_path, self._cfg.landing_bucket, landing_key)
                else:
                    logfire.info(f"Skipping landing upload for {document_name} (already in GCS)")

                try:
                    raw_text = extract_document_text(local_path)
                except ValueError as unsupported:
                    logfire.warning(str(unsupported))
                    return

                segments = self._segmenter.segment(raw_text)
                if not segments:
                    logfire.warning(f"No segments extracted from {document_name}")
                    return

                curated_record = {
                    "document_name": document_name,
                    "corpus_tier": corpus_tier,
                    "segments": segments,
                }
                curated_key = f"{corpus_tier}/{document_name}.json"
                self._relay.publish_json(curated_record, self._cfg.curated_bucket, curated_key)

                with logfire.span("Pipeline: Vectorize & Index"):
                    vectors = self._embedder.encode_documents(segments)
                    point_batch = [
                        qdrant_models.PointStruct(
                            id=str(uuid.uuid4()),
                            vector=vec,
                            payload={
                                "body": seg,
                                "document_name": document_name,
                                "corpus_tier": corpus_tier,
                                "landing_uri": f"gs://{self._cfg.landing_bucket}/{landing_key}",
                            },
                        )
                        for seg, vec in zip(segments, vectors)
                    ]
                    self._index.upsert_points(point_batch)

            except Exception as exc:
                logfire.error(f"Ingestion failed for {document_name}: {exc}")

    def process_gcs_event_object(
        self, bucket_name: str, object_key: str, document_name: str, corpus_tier: str
    ) -> None:
        """Download a GCS object temporarily, process it, and clean up disk state."""
        suffix = f"_{document_name}"
        temp_path = self._relay.download_to_temp(bucket_name, object_key, suffix=suffix)
        try:
            self.process_single_artifact(
                local_path=temp_path,
                document_name=document_name,
                corpus_tier=corpus_tier,
                bypass_landing_upload=True,
            )
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def ingest_directory_tree(
        self, root_folder: str, default_tier: Optional[str] = None, recreate_index: bool = False
    ) -> None:
        """Walk a local dataset root and ingest all files grouped by corpus tier."""
        with logfire.span("Pipeline: Batch Corpus Ingestion", root=root_folder):
            self._index.ensure_collection(recreate=recreate_index)
            root = Path(root_folder)
            subfolders = [p for p in root.iterdir() if p.is_dir()]

            if not subfolders:
                self._ingest_flat_directory(root, default_tier or "general")
                return

            for folder in subfolders:
                lower_name = folder.name.lower()
                if "verified" in lower_name or "true" in lower_name:
                    tier = "verified"
                elif "distractor" in lower_name or "noisy" in lower_name:
                    tier = "distractor"
                else:
                    tier = folder.name
                self._ingest_flat_directory(folder, tier)

    def _ingest_flat_directory(self, folder: Path, corpus_tier: str) -> None:
        for entry in folder.iterdir():
            if entry.is_file() and not entry.name.startswith("."):
                self.process_single_artifact(
                    local_path=str(entry),
                    document_name=entry.name,
                    corpus_tier=corpus_tier,
                    bypass_landing_upload=False,
                )


coordinator = DocumentIngestionCoordinator()
ingest_app = FastAPI(title="GCP Autonomous Intelligence - Ingestion Worker")


@ingest_app.post("/")
async def handle_gcs_eventarc(request: Request, background_tasks: BackgroundTasks):
    """Receive Google Cloud Storage object-finalized notifications via Eventarc."""
    try:
        event_body = await request.json()
        bucket_name = event_body.get("bucket")
        object_key = event_body.get("name")

        if not bucket_name or not object_key:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"outcome": "rejected", "reason": "missing bucket or object key"},
            )

        cfg = get_platform_config()
        if bucket_name != cfg.landing_bucket:
            logfire.warning(f"Ignored event from non-landing bucket: {bucket_name}")
            return {"outcome": "ignored", "bucket": bucket_name}

        segments = object_key.split("/")
        corpus_tier = segments[0] if len(segments) > 1 else "general"
        document_name = segments[-1]

        background_tasks.add_task(
            coordinator.process_gcs_event_object,
            bucket_name,
            object_key,
            document_name,
            corpus_tier,
        )
        return {"outcome": "queued", "object": object_key}
    except Exception as exc:
        logfire.error(f"Eventarc handler error: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"outcome": "error"},
        )


def main_cli() -> None:
    recreate = "--recreate" in sys.argv or "--wipe" in sys.argv
    positional = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    corpus_path = positional[0] if positional else "datasets"
    tier_override = positional[1] if len(positional) > 1 else None

    if not os.path.exists(corpus_path):
        print(f"Target dataset path not found: {corpus_path}")
        sys.exit(1)

    coordinator.ingest_directory_tree(
        root_folder=corpus_path,
        default_tier=tier_override,
        recreate_index=recreate,
    )
    logfire.info("Batch corpus ingestion completed")


if __name__ == "__main__":
    main_cli()
