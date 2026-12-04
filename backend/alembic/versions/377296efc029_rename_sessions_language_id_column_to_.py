"""rename sessions language_id column to language_code

Revision ID: 377296efc029
Revises: 0691bd12c8b6
Create Date: 2026-12-04 13:22:48.806723

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '377296efc029'
down_revision: Union[str, Sequence[str], None] = '0691bd12c8b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f('fk_sessions_language_id_languages'), 'sessions', type_='foreignkey')
    op.alter_column('sessions', 'language_id', new_column_name='language_code')
    op.create_foreign_key(op.f('fk_sessions_language_code_languages'), 'sessions', 'languages', ['language_code'], ['code'])
 

def downgrade() -> None:
    """Downgrade schema."""
    
    op.drop_constraint(op.f('fk_sessions_language_code_languages'), 'sessions', type_='foreignkey')
    op.alter_column('sessions', 'language_code', new_column_name='language_id')
    op.create_foreign_key(op.f('fk_sessions_language_id_languages'), 'sessions', 'languages', ['language_id'], ['code'])
