"""Assessments, mock drives, learning"""
from alembic import op

from app.db.base import Base, import_all_models

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABLES = ["question_banks", "questions", "assessments", "assessment_attempts", "mock_drives", "mock_reports", "mock_rounds", "learning_plans", "learning_steps"]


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
