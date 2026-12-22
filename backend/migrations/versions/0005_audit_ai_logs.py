"""Audit and AI logs, then row-level security"""
from alembic import op

from app.db.base import Base, import_all_models

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

TABLES = ["audit_logs", "ai_recommendation_logs"]


def upgrade() -> None:
    import_all_models()
    bind = op.get_bind()
    for name in TABLES:
        Base.metadata.tables[name].create(bind, checkfirst=True)
    if bind.dialect.name == "postgresql":
        from pathlib import Path

        sql = (Path(__file__).resolve().parents[2] / "app" / "db" / "rls.sql").read_text()
        cur = bind.connection.cursor()  # raw DBAPI cursor: the script contains % and $$ which must not be parameter-processed
        cur.execute(sql)
        cur.close()



def downgrade() -> None:
    import_all_models()
    bind = op.get_bind()
    for name in reversed(TABLES):
        Base.metadata.tables[name].drop(bind, checkfirst=True)
