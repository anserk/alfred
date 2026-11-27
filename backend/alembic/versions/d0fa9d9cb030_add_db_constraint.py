"""add db constraint

Revision ID: d0fa9d9cb030
Revises: 984a93293ca4
Create Date: 2026-11-22 21:21:49.940750

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d0fa9d9cb030"
down_revision: Union[str, Sequence[str], None] = "984a93293ca4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE messages
        DROP CONSTRAINT IF EXISTS messages_topic_id_fkey;
    """)

    op.execute("""
        ALTER TABLE messages
        ADD CONSTRAINT messages_topic_id_fkey
        FOREIGN KEY (topic_id) REFERENCES topic(id);
    """)

    op.execute("""
        UPDATE messages
        SET created_at = NOW()
        WHERE created_at is NULL;

        ALTER TABLE messages
        ALTER COLUMN created_at SET NOT NULL;
    """)

    op.execute("""
        INSERT INTO topic (id, title, summary, created_at)
        VALUES ('3f8c2a71-9d4e-4b6a-a1c5-7e20f9d84b13', 'Default topic', 'Default topic for uncategorized messages', NOW())
        ON CONFLICT (id) DO NOTHING;

        UPDATE messages
        SET topic_id = '3f8c2a71-9d4e-4b6a-a1c5-7e20f9d84b13'
        WHERE topic_id is NULL;

        ALTER TABLE messages
        ALTER COLUMN topic_id SET NOT NULL;
    """)

    op.execute("""
        ALTER TABLE messages DROP CONSTRAINT messages_role_check;

        ALTER TABLE messages
            ADD CONSTRAINT messages_role_check
          CHECK (role IN ('system', 'user', 'assistant', 'tool'));
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE messages
        DROP CONSTRAINT IF EXISTS messages_topic_id_fkey;
    """)

    op.execute("""
        ALTER TABLE messages
        ADD CONSTRAINT messages_topic_id_fkey
        FOREIGN KEY (topic_id) REFERENCES topic(id) ON DELETE CASCADE
    """)

    op.execute("""
        ALTER TABLE messages
        ALTER COLUMN created_at DROP NOT NULL;
    """)

    op.execute("""
        ALTER TABLE messages
        ALTER COLUMN topic_id DROP NOT NULL;
    """)

    op.execute("""
        ALTER TABLE messages DROP CONSTRAINT messages_role_check;
        ALTER TABLE messages
          ADD CONSTRAINT messages_role_check
          CHECK (role IN ('user', 'assistant'));
    """)
