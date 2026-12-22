"""Skills, evidence, integrations, roles"""
from alembic import op

from app.db.base import Base, import_all_models

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = ["skills", "student_skills", "evidence", "integrations", "job_roles", "role_requirements"]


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
