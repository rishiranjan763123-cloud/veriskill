"""Tenancy, users, student profiles, consents"""
from alembic import op

from app.db.base import Base, import_all_models

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ["tenants", "users", "student_profiles", "consents"]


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
