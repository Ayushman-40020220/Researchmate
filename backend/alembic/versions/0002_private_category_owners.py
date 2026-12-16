"""Associate newly created categories with their owner."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_category_owners"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("categories")}
    if "owner_id" in columns:  # Fresh installs already use the current metadata.
        return
    op.drop_index("ix_categories_name", table_name="categories")
    op.create_index("ix_categories_name", "categories", ["name"])
    op.add_column("categories", sa.Column("owner_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_categories_owner_id_users", "categories", "users", ["owner_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_categories_owner_id", "categories", ["owner_id"])
    op.create_unique_constraint("uq_categories_owner_id_name", "categories", ["owner_id", "name"])


def downgrade():
    inspector = inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("categories")}
    if "owner_id" not in columns:
        return
    op.drop_constraint("uq_categories_owner_id_name", "categories", type_="unique")
    op.drop_index("ix_categories_owner_id", table_name="categories")
    op.drop_constraint("fk_categories_owner_id_users", "categories", type_="foreignkey")
    op.drop_column("categories", "owner_id")
    op.drop_index("ix_categories_name", table_name="categories")
    op.create_index("ix_categories_name", "categories", ["name"], unique=True)
