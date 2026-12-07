from datetime import datetime
from decimal import Decimal
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base

class Enrolment(Base):
    __tablename__ = "enrolments"
    __table_args__ = (
        UniqueConstraint("student_id", "course_unit_id", "academic_year", "semester", name="uq_student_course_unit_year_semester"),
        CheckConstraint("mark >= 0 AND mark <= 100", name="ck_mark_range"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    course_unit_id: Mapped[int] = mapped_column(ForeignKey("course_units.id", ondelete="CASCADE"), nullable=False, index=True)
    academic_year: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1", index=True)
    semester: Mapped[str] = mapped_column(String(40), nullable=False, server_default="Semester 1", index=True)
    mark: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    student = relationship("Student", back_populates="enrolments")
    course_unit = relationship("CourseUnit", back_populates="enrolments")
