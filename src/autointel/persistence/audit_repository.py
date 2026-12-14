"""Cloud SQL PostgreSQL repository for interaction telemetry and audit trails."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional
import logfire
from google.cloud.sql.connector import Connector, IPTypes
from sqlalchemy import JSON, Column, DateTime, Float, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from autointel.core.settings import get_platform_config

OrmBase = declarative_base()


class InteractionAuditRecord(OrmBase):
    """ORM model storing query/response pairs, latency metrics, and trace metadata."""

    __tablename__ = "autointel_interaction_audits"

    trace_id = Column(String, primary_key=True)
    user_prompt = Column(Text, nullable=False)
    assistant_reply = Column(Text, nullable=False)
    duration_seconds = Column(Float, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    extra_attributes = Column(JSON, nullable=True)


class PostgresAuditRepository:
    """Manages Cloud SQL connectivity and safe persistence of interaction logs."""

    def __init__(self) -> None:
        self._cfg = get_platform_config()
        self._connector: Optional[Connector] = None
        self._session_factory: Optional[sessionmaker] = None
        self._initialize_pool()

    def _open_pg8000_connection(self):
        if self._connector is None:
            self._connector = Connector()
        return self._connector.connect(
            self._cfg.pg_instance_connection,
            "pg8000",
            user=self._cfg.pg_username,
            password=self._cfg.pg_password,
            db=self._cfg.pg_database,
            ip_type=IPTypes.PUBLIC,
        )

    def _initialize_pool(self) -> None:
        if self._cfg.standalone_mode or not self._cfg.pg_instance_connection:
            logfire.info("Audit repository running in no-op mode (standalone or unconfigured)")
            return

        try:
            engine = create_engine("postgresql+pg8000://", creator=self._open_pg8000_connection)
            self._session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            OrmBase.metadata.create_all(bind=engine)
            logfire.info("Connected Cloud SQL audit repository")
        except Exception as exc:
            logfire.error(f"Cloud SQL audit repository initialization failed: {exc}")
            self._session_factory = None

    def record_interaction(
        self,
        trace_id: str,
        user_prompt: str,
        assistant_reply: str,
        duration_seconds: float,
        extra_attributes: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Persist a single query execution audit record if Cloud SQL is active."""
        if self._session_factory is None:
            return

        session = self._session_factory()
        try:
            entry = InteractionAuditRecord(
                trace_id=trace_id,
                user_prompt=user_prompt,
                assistant_reply=assistant_reply,
                duration_seconds=duration_seconds,
                extra_attributes=extra_attributes or {},
            )
            session.add(entry)
            session.commit()
        except Exception as exc:
            session.rollback()
            logfire.error(f"Failed to persist interaction audit: {exc}")
        finally:
            session.close()


_audit_repo = PostgresAuditRepository()


def get_audit_repository() -> PostgresAuditRepository:
    """Return the shared PostgresAuditRepository instance."""
    return _audit_repo
