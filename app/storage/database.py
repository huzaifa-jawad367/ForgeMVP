"""Database layer for Forge.

Uses SQLAlchemy 2.0 ORM style.  Reads ``DATABASE_URL`` from the
environment (falls back to a local SQLite file) so the same code works
unchanged against both SQLite during development and PostgreSQL in
production / Docker.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
    create_engine,
    desc,
    inspect,
    text,
)
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("forge.database")
from sqlalchemy.orm import (
    DeclarativeBase,
    Session,
    sessionmaker,
)

# ---------------------------------------------------------------------------
# Engine & session factory
# ---------------------------------------------------------------------------

DATABASE_URL: str = os.environ.get("DATABASE_URL", "sqlite:///forge.db")

# For SQLite we need ``check_same_thread=False`` so that the FastAPI
# background threads can share the connection.
_connect_args: dict = {}
if DATABASE_URL.startswith("sqlite"):
    _connect_args["check_same_thread"] = False

engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args=_connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Declarative base
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    """Shared declarative base for all Forge ORM models."""


# ---------------------------------------------------------------------------
# ORM models
# ---------------------------------------------------------------------------


class Source(Base):
    """A video / directory / stream source registered with Forge."""

    __tablename__ = "sources"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(256), nullable=False)
    source_type: str = Column(String(32), nullable=False)  # video | directory | stream
    path: str = Column(String(1024), nullable=False)
    status: str = Column(String(32), nullable=False, default="active")
    created_at: datetime = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class FrameMetric(Base):
    """Per-frame quality and detection metrics."""

    __tablename__ = "frame_metrics"
    __table_args__ = (
        Index("ix_frame_metrics_source_boot_seq", "source_id", "boot_id", "sequence_number"),
    )

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    source_id: int = Column(Integer, nullable=False, index=True)
    edge_id: str = Column(String(128), nullable=False, default="")
    payload_id: Optional[str] = Column(String(128), nullable=True)
    frame_index: int = Column(Integer, nullable=False)
    timestamp_ms: float = Column(Float, nullable=False)
    fps: float = Column(Float, nullable=False)
    inference_time_ms: float = Column(Float, nullable=False)
    mean_confidence: float = Column(Float, nullable=False, default=0.0)
    min_confidence: float = Column(Float, nullable=False, default=0.0)
    num_detections: int = Column(Integer, nullable=False, default=0)
    brightness: float = Column(Float, nullable=False, default=0.0)
    blur_score: float = Column(Float, nullable=False, default=0.0)
    noise_score: Optional[float] = Column(Float, nullable=True, default=0.0)
    anomaly_score: Optional[float] = Column(Float, nullable=True)
    has_anomaly: Optional[bool] = Column(Boolean, nullable=True)
    boot_id: str = Column(String(36), nullable=False, default="")
    sequence_number: int = Column(Integer, nullable=False, default=0)
    captured_at_ns: Optional[int] = Column(BigInteger, nullable=True)
    persisted_at_ns: Optional[int] = Column(BigInteger, nullable=True)
    created_at: datetime = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class SystemMetric(Base):
    """Point-in-time hardware telemetry snapshot."""

    __tablename__ = "system_metrics"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    cpu_percent: float = Column(Float, nullable=False)
    memory_percent: float = Column(Float, nullable=False)
    gpu_utilization: Optional[float] = Column(Float, nullable=True)
    gpu_memory_percent: Optional[float] = Column(Float, nullable=True)
    gpu_temperature: Optional[float] = Column(Float, nullable=True)
    created_at: datetime = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class Incident(Base):
    """An incident record with full evidence and metrics snapshot."""

    __tablename__ = "incidents"

    id: str = Column(String(36), primary_key=True)  # UUID
    incident_type: str = Column(String(64), nullable=False, index=True)
    source_id: Optional[int] = Column(Integer, nullable=True)
    start_time: datetime = Column(DateTime, nullable=False)
    end_time: Optional[datetime] = Column(DateTime, nullable=True)
    start_frame: int = Column(Integer, nullable=False)
    end_frame: Optional[int] = Column(Integer, nullable=True)
    status: str = Column(String(16), nullable=False, default="active")  # active | resolved
    severity: str = Column(String(16), nullable=False, default="warning")  # warning | critical
    evidence_path: Optional[str] = Column(String(1024), nullable=True)
    metrics_snapshot: Optional[str] = Column(Text, nullable=True)  # JSON string
    subsystem_attribution: Optional[str] = Column(String(64), nullable=True)  # FailureSubsystem
    root_cause_reason: Optional[str] = Column(Text, nullable=True)
    created_at: datetime = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class AuditLog(Base):
    """Immutable audit record for operator evidence access and compliance (GDPR/Betriebsrat)."""

    __tablename__ = "audit_logs"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    incident_id: str = Column(String(36), nullable=False, index=True)
    action: str = Column(String(32), nullable=False)  # AuditAction value (VIEW | DOWNLOAD | RESOLVE | EXPORT)
    client_ip: Optional[str] = Column(String(45), nullable=True)
    user_agent: Optional[str] = Column(String(256), nullable=True)
    details: Optional[str] = Column(Text, nullable=True)
    created_at: datetime = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )


# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------


def init_db() -> None:
    """Create all tables that do not yet exist, and migrate missing columns."""
    Base.metadata.create_all(bind=engine)

    try:
        with engine.connect() as conn:
            cursor = conn.connection.cursor()
            
            # Check frame_metrics migrations
            cursor.execute("PRAGMA table_info(frame_metrics)")
            fm_cols = {row[1] for row in cursor.fetchall()}
            if "noise_score" not in fm_cols:
                cursor.execute("ALTER TABLE frame_metrics ADD COLUMN noise_score FLOAT DEFAULT 0.0")
            if "boot_id" not in fm_cols:
                cursor.execute("ALTER TABLE frame_metrics ADD COLUMN boot_id VARCHAR(36) DEFAULT ''")
            if "sequence_number" not in fm_cols:
                cursor.execute("ALTER TABLE frame_metrics ADD COLUMN sequence_number INTEGER DEFAULT 0")
            if "captured_at_ns" not in fm_cols:
                cursor.execute("ALTER TABLE frame_metrics ADD COLUMN captured_at_ns BIGINT")
            if "persisted_at_ns" not in fm_cols:
                cursor.execute("ALTER TABLE frame_metrics ADD COLUMN persisted_at_ns BIGINT")
                
            # Check incidents migrations
            cursor.execute("PRAGMA table_info(incidents)")
            inc_cols = {row[1] for row in cursor.fetchall()}
            if "subsystem_attribution" not in inc_cols:
                cursor.execute("ALTER TABLE incidents ADD COLUMN subsystem_attribution VARCHAR(64)")
            if "root_cause_reason" not in inc_cols:
                cursor.execute("ALTER TABLE incidents ADD COLUMN root_cause_reason TEXT")
                
            conn.connection.commit()
    except Exception as e:
        logger.warning("Database schema migration check failed (non-fatal): %s", e)

    with engine.begin() as conn:
        columns = {column["name"] for column in inspect(conn).get_columns("frame_metrics")}
        if "edge_id" not in columns:
            conn.execute(text("ALTER TABLE frame_metrics ADD COLUMN edge_id VARCHAR(128) NOT NULL DEFAULT ''"))
        if "payload_id" not in columns:
            conn.execute(text("ALTER TABLE frame_metrics ADD COLUMN payload_id VARCHAR(128)"))
        if "anomaly_score" not in columns:
            conn.execute(text("ALTER TABLE frame_metrics ADD COLUMN anomaly_score FLOAT"))
        if "has_anomaly" not in columns:
            conn.execute(text("ALTER TABLE frame_metrics ADD COLUMN has_anomaly BOOLEAN"))
        conn.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_frame_edge_boot_sequence "
            "ON frame_metrics(edge_id, boot_id, sequence_number) "
            "WHERE edge_id <> '' AND boot_id <> ''"
        ))
        conn.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_frame_edge_payload "
            "ON frame_metrics(edge_id, payload_id) "
            "WHERE edge_id <> '' AND payload_id IS NOT NULL"
        ))


# ---------------------------------------------------------------------------
# Session helper
# ---------------------------------------------------------------------------


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Yield a transactional :class:`Session`, committing on success.

    Usage::

        with get_session() as session:
            session.add(obj)
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# ---------------------------------------------------------------------------
# CRUD helpers
# ---------------------------------------------------------------------------


from typing import Tuple

def store_frame_metric_idempotent(session: Session, data: Dict[str, Any]) -> Tuple[Optional[FrameMetric], bool]:
    """Idempotently insert a single :class:`FrameMetric` row.

    Edge deliveries use (edge_id, boot_id, sequence_number) and a stable payload_id.
    Legacy non-edge callers retain source-scoped lookup when boot_id is non-empty.

    Returns:
        Tuple of (metric, is_new).
    """
    source_id = data.get("source_id")
    edge_id = data.get("edge_id", "")
    boot_id = data.get("boot_id", "")
    seq_num = data.get("sequence_number", 0)

    def find_existing():
        if edge_id and data.get("payload_id"):
            found = session.query(FrameMetric).filter_by(
                edge_id=edge_id, payload_id=data["payload_id"]
            ).first()
            if found:
                return found
        if edge_id and boot_id:
            found = session.query(FrameMetric).filter_by(
                edge_id=edge_id, boot_id=boot_id, sequence_number=seq_num
            ).first()
            if found:
                return found
        elif boot_id:
            return session.query(FrameMetric).filter_by(
                source_id=source_id, boot_id=boot_id, sequence_number=seq_num
            ).first()
        elif data.get("payload_id"):
            return session.query(FrameMetric).filter_by(
                payload_id=data["payload_id"]
            ).first()
        return None

    def check_payload(existing):
        if data.get("payload_id") and existing.payload_id != data["payload_id"]:
            raise ValueError("A frame identity was reused for a different payload")
        return existing, False

    existing = find_existing()
    if existing:
        return check_payload(existing)

    valid_cols = {c.name for c in FrameMetric.__table__.columns}
    payload = {k: v for k, v in data.items() if k in valid_cols}
    metric = FrameMetric(**payload)
    if session.get_bind().dialect.name == "sqlite":
        connection = session.connection()
        if not connection.connection.driver_connection.in_transaction:
            # SQLite's legacy transaction mode otherwise commits a released savepoint independently.
            connection.exec_driver_sql("BEGIN")
    try:
        with session.begin_nested():
            session.add(metric)
            session.flush()
    except IntegrityError:
        existing = find_existing()
        if existing is None:
            raise
        return check_payload(existing)
    return metric, True

def store_frame_metric(session: Session, data: Dict[str, Any]) -> FrameMetric:
    """Insert a single :class:`FrameMetric` row.

    Args:
        session: Active SQLAlchemy session.
        data: Dictionary whose keys match :class:`FrameMetric` column names.

    Returns:
        The persisted ORM instance.
    """
    valid_cols = {c.name for c in FrameMetric.__table__.columns}
    payload = {k: v for k, v in data.items() if k in valid_cols}
    metric = FrameMetric(**payload)
    session.add(metric)
    session.flush()
    return metric


def store_system_metric(session: Session, data: Dict[str, Any]) -> SystemMetric:
    """Insert a single :class:`SystemMetric` row."""
    metric = SystemMetric(**data)
    session.add(metric)
    session.flush()
    return metric


def store_incident(session: Session, data: Dict[str, Any]) -> Incident:
    """Insert or update a single :class:`Incident` row.

    The ``metrics_snapshot`` value is automatically JSON-encoded if it is
    passed as a dict. If an incident with the given ID already exists,
    it is updated in-place (upsert).
    """
    payload = dict(data)
    incident_id = payload.get("id")

    # If events list is passed in data, preserve it in metrics_snapshot
    events_list = payload.pop("events", None)

    snap = payload.get("metrics_snapshot")
    if isinstance(snap, dict):
        if events_list is not None and "events" not in snap:
            snap["events"] = events_list
        payload["metrics_snapshot"] = json.dumps(snap, default=str)

    # Parse ISO datetime strings into proper datetime objects.
    for dt_field in ("start_time", "end_time"):
        val = payload.get(dt_field)
        if isinstance(val, str):
            try:
                payload[dt_field] = datetime.fromisoformat(val)
            except Exception:
                pass

    valid_cols = {c.name for c in Incident.__table__.columns}
    clean_payload = {k: v for k, v in payload.items() if k in valid_cols}

    if incident_id:
        existing = session.query(Incident).filter_by(id=incident_id).first()
        if existing:
            for k, v in clean_payload.items():
                if hasattr(existing, k):
                    setattr(existing, k, v)
            session.flush()
            return existing

    incident = Incident(**clean_payload)
    session.add(incident)
    session.flush()
    return incident


def get_recent_metrics(
    session: Session,
    source_id: int,
    limit: int = 100,
) -> List[FrameMetric]:
    """Return the most recent frame metrics for a source."""
    return (
        session.query(FrameMetric)
        .filter(FrameMetric.source_id == source_id)
        .order_by(desc(FrameMetric.id))
        .limit(limit)
        .all()
    )


def get_recent_system_metrics(
    session: Session,
    limit: int = 100,
) -> List[SystemMetric]:
    """Return the most recent system-level metrics."""
    return (
        session.query(SystemMetric)
        .order_by(desc(SystemMetric.id))
        .limit(limit)
        .all()
    )


def get_incidents(
    session: Session,
    status: Optional[str] = None,
    limit: int = 50,
) -> List[Incident]:
    """Return incidents, optionally filtered by status."""
    query = session.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    return query.order_by(desc(Incident.created_at)).limit(limit).all()


def update_incident(
    session: Session,
    incident_id: str,
    updates: Dict[str, Any],
) -> Optional[Incident]:
    """Apply *updates* to the incident identified by *incident_id*.

    Returns:
        The updated :class:`Incident` or *None* if not found.
    """
    incident = session.query(Incident).get(incident_id)
    if incident is None:
        return None

    for key, value in updates.items():
        if key == "metrics_snapshot" and isinstance(value, dict):
            value = json.dumps(value, default=str)
        if key in ("start_time", "end_time") and isinstance(value, str):
            value = datetime.fromisoformat(value)
        setattr(incident, key, value)

    session.flush()
    return incident


def store_audit_log(session: Session, data: Dict[str, Any]) -> AuditLog:
    """Insert an immutable audit log entry for operator evidence access."""
    valid_cols = {c.name for c in AuditLog.__table__.columns}
    payload = {k: v for k, v in data.items() if k in valid_cols}
    entry = AuditLog(**payload)
    session.add(entry)
    session.flush()
    return entry


def get_audit_logs(
    session: Session,
    incident_id: Optional[str] = None,
    limit: int = 100,
) -> List[AuditLog]:
    """Return audit log entries, optionally filtered by incident_id."""
    query = session.query(AuditLog)
    if incident_id:
        query = query.filter(AuditLog.incident_id == incident_id)
    return query.order_by(desc(AuditLog.created_at)).limit(limit).all()
