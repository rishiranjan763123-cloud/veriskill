"""Tenant context for PostgreSQL row-level security.

bind_tenant() records the tenant on the Session; an after_begin hook sets the transaction-local settings
`app.tenant_id` / `app.bypass_rls` on every new transaction, so nothing leaks across pooled connections.
"""
import uuid

from sqlalchemy import event, text
from sqlalchemy.orm import Session


def _apply(execute, tenant_id: str, bypass: str) -> None:
    execute(text("SELECT set_config('app.tenant_id', :t, true)"), {"t": tenant_id})
    execute(text("SELECT set_config('app.bypass_rls', :b, true)"), {"b": bypass})


@event.listens_for(Session, "after_begin")
def _on_begin(session: Session, transaction, connection) -> None:
    if connection.dialect.name != "postgresql" or "tenant_id" not in session.info:
        return
    _apply(connection.execute, session.info["tenant_id"], session.info.get("bypass", "off"))


def bind_tenant(db: Session, tenant_id: uuid.UUID | str | None, bypass: bool = False) -> None:
    db.info["tenant_id"] = str(tenant_id) if tenant_id else ""
    db.info["bypass"] = "on" if bypass else "off"
    if db.get_bind().dialect.name == "postgresql" and db.in_transaction():
        _apply(db.execute, db.info["tenant_id"], db.info["bypass"])
