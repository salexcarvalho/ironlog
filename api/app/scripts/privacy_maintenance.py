"""Privacy maintenance jobs (retention + anonymization).

Usage:
  python -m app.scripts.privacy_maintenance --run-once
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import create_engine, delete

# `select` vem do SQLModel de propósito: com o `select` do SQLAlchemy, o
# `Session.exec` do SQLModel devolve `Row` em vez de instância do model, e o
# laço abaixo estourava com AttributeError na primeira requisição que casasse
# o filtro. O job só "passava" quando não havia nada para anonimizar.
from sqlmodel import Session, select

from app.core.config import settings
from app.core.datetime_utils import utc_now_naive
from app.models.privacy import AuditLogModel, PrivacyRequestModel


@dataclass
class PrivacyMaintenanceResult:
    anonymized_requests: int
    deleted_audit_logs: int


def run_once() -> PrivacyMaintenanceResult:
    """Run retention/anonymization once."""
    engine = create_engine(settings.database_url_sync)
    now = utc_now_naive()

    requests_cutoff = now - timedelta(days=settings.privacy_request_retention_days)
    audit_cutoff = now - timedelta(days=settings.audit_log_retention_days)

    anonymized = 0
    deleted_logs = 0

    with Session(engine) as session:
        # Anonymize sensitive fields in resolved requests older than retention.
        old_requests = session.exec(
            select(PrivacyRequestModel).where(
                PrivacyRequestModel.status.in_(("completed", "rejected")),
                PrivacyRequestModel.updated_at < requests_cutoff,
            )
        ).all()
        for req in old_requests:
            changed = False
            if req.details is not None:
                req.details = None
                changed = True
            if req.data_payload is not None:
                req.data_payload = None
                changed = True
            if req.rejection_reason is not None:
                req.rejection_reason = None
                changed = True
            if changed:
                req.updated_at = now
                anonymized += 1

        # Delete old audit logs past retention.
        delete_result = session.exec(delete(AuditLogModel).where(AuditLogModel.created_at < audit_cutoff))
        # rowcount can be None depending on driver.
        deleted_logs = int(delete_result.rowcount or 0)

        session.commit()

    return PrivacyMaintenanceResult(
        anonymized_requests=anonymized,
        deleted_audit_logs=deleted_logs,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run privacy maintenance jobs")
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Execute once and exit",
    )
    args = parser.parse_args()

    if not args.run_once:
        parser.error("Use --run-once")

    result = run_once()
    print(
        "privacy maintenance complete",
        f"anonymized_requests={result.anonymized_requests}",
        f"deleted_audit_logs={result.deleted_audit_logs}",
    )


if __name__ == "__main__":
    main()
