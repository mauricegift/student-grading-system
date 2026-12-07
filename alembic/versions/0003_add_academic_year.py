"""add academic year to enrolments"""
from alembic import op
import sqlalchemy as sa
revision="0003_add_academic_year"
down_revision="0002_add_semester"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("enrolments", sa.Column("academic_year", sa.Integer(), nullable=False, server_default="1"))
    op.create_index("ix_enrolments_academic_year", "enrolments", ["academic_year"])
    with op.batch_alter_table("enrolments") as batch:
        batch.drop_constraint("uq_student_course_unit_semester", type_="unique")
        batch.create_unique_constraint("uq_student_course_unit_year_semester", ["student_id", "course_unit_id", "academic_year", "semester"])
def downgrade():
    with op.batch_alter_table("enrolments") as batch:
        batch.drop_constraint("uq_student_course_unit_year_semester", type_="unique")
        batch.create_unique_constraint("uq_student_course_unit_semester", ["student_id", "course_unit_id", "semester"])
    op.drop_index("ix_enrolments_academic_year", table_name="enrolments")
    op.drop_column("enrolments", "academic_year")
