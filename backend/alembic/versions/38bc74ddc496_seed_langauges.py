"""seed langauges

Revision ID: 38bc74ddc496
Revises: 32104b33debe
Create Date: 2026-11-19 14:35:37.110754

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '38bc74ddc496'
down_revision: Union[str, Sequence[str], None] = '32104b33debe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

language_table = sa.sql.table(
    'languages',
    sa.Column('code', sa.String(length=2)),
    sa.Column('local_name', sa.String()),
    sa.Column('latin_name', sa.String()),
    sa.Column('direction', sa.Enum('LTR', 'RTL', name='language_direction_enum')),
    )

seed_data = [
    {
        "code": "en",
        "local_name": "English",
        "latin_name": "English",
        "direction": "LTR"
    },
    {
        "code": "ja",
        "local_name": "Japanese",
        "latin_name": "日本語",
        "direction": "LTR"
    }
]

def upgrade() -> None:
    """Upgrade schema."""
    op.bulk_insert(
        language_table,
        seed_data
    )


def downgrade() -> None:
    """Downgrade schema."""
    seeded_codes = [data["code"] for data in seed_data]
    
    op.execute(
        language_table.delete()
        .where(language_table.c.code.in_(seeded_codes))
    )
