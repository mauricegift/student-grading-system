"""add semester to enrolments"""
from alembic import op
import sqlalchemy as sa
revision="0002_add_semester"
down_revision="0001_initial"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("enrolments", sa.Column("semester", sa.String(40), nullable=False, server_default="Semester 1"))
    op.create_index("ix_enrolments_semester", "enrolments", ["semester"])
    with op.batch_alter_table("enrolments") as batch:
        batch.drop_constraint("uq_student_course_unit", type_="unique")
        batch.create_unique_constraint("uq_student_course_unit_semester", ["student_id", "course_unit_id", "semester"])

def downgrade():
    with op.batch_alter_table("enrolments") as batch:
        batch.drop_constraint("uq_student_course_unit_semester", type_="unique")
        batch.create_unique_constraint("uq_student_course_unit", ["student_id", "course_unit_id"])
    op.drop_index("ix_enrolments_semester", table_name="enrolments")
    op.drop_column("enrolments", "semester")
