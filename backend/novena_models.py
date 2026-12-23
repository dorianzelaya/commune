"""Staged novena schema. Do not import into production startup until release."""
from sqlalchemy import Column, Integer, String, JSON, ForeignKey, Index, CheckConstraint, DateTime
from sqlalchemy.sql import func
from database import Base

class NovenaRun(Base):
    __tablename__ = "novena_runs"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    id = Column(String(36), primary_key=True)
    catalog_id = Column(String(64), nullable=False)
    catalog_revision = Column(String(64), nullable=False)
    start_date = Column(String(10), nullable=False)
    completed_dates = Column(JSON, nullable=False, default=list)
    status = Column(String(12), nullable=False, default="active")
    revision = Column(Integer, nullable=False, default=0)
    restarted_from = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint("status IN ('active','completed','abandoned')", name="ck_novena_status"),
        CheckConstraint("revision >= 0", name="ck_novena_revision"),
    )

# Enforce the invariant even if two devices start concurrently.
Index("uq_novena_active", NovenaRun.user_id, NovenaRun.catalog_id, unique=True,
      sqlite_where=NovenaRun.status == "active", postgresql_where=NovenaRun.status == "active")
Index("ix_novena_history", NovenaRun.user_id, NovenaRun.created_at, NovenaRun.id)
