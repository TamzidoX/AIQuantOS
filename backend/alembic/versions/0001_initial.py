"""Initial migration skeleton.

Run `alembic revision --autogenerate -m "initial"` to populate migration
based on models, or fill this file manually with `op.create_table(...)` calls.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Autogenerate is recommended for the initial migration. This file is a
    # placeholder and intentionally left empty until `alembic revision`
    # is executed in the development environment.
    pass


def downgrade() -> None:
    pass
