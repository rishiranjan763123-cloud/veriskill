"""Drives, eligibility, appeals, applications"""
from alembic import op

from app.db.base import Base, import_all_models

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TABLES = ["companies", "drives", "eligibility_rule_sets", "eligibility_results", "appeals", "applications", "support_flags", "fairness_reports"]


def upgrade() -> None:
    import_all_models()
    bind = op.get_bind()
    for name in TABLES:
        Base.metadata.tables[name].create(bind, checkfirst=True)



def downgrade() -> None:
    import_all_models()
    bind = op.get_bind()
    for name in reversed(TABLES):
        Base.metadata.tables[name].drop(bind, checkfirst=True)
