from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.helpers.exceptions import ConflictError, NotFoundError
from app.models import CourseUnit
from app.utils.normalization import normalize_code

def create_course(db: Session, data):
    course=CourseUnit(code=normalize_code(data.code), name=data.name)
    db.add(course)
    try: db.commit(); db.refresh(course)
    except IntegrityError: db.rollback(); raise ConflictError("Course/unit code already exists")
    return course

def list_courses(db: Session, active_only=True):
    query=select(CourseUnit).order_by(CourseUnit.code)
    if active_only: query=query.where(CourseUnit.is_active.is_(True))
    return list(db.scalars(query).all())
