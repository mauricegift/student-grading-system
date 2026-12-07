import csv
import io
from decimal import Decimal, InvalidOperation
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from app.helpers.exceptions import AppError, ConflictError, NotFoundError
from app.models import CourseUnit, Enrolment, Student
from app.schemas.result import StudentResults, ResultsSummary, EnrolmentRead, BulkUploadResponse, BulkUploadRow, BulkClassUploadResponse, BulkClassUploadRow
from app.helpers.grade import calculate_grade, round_mark
from app.utils.normalization import normalize_code, normalize_search

def get_student(db: Session, student_id: int) -> Student:
    student=db.get(Student, student_id)
    if not student: raise NotFoundError("Student not found")
    return student

def create_student(db: Session, data):
    student=Student(full_name=data.full_name, registration_number=data.registration_number.upper(), identification_number=data.identification_number)
    db.add(student)
    try: db.commit(); db.refresh(student)
    except IntegrityError: db.rollback(); raise ConflictError("Registration number or identification number already exists")
    return student

def list_students(db: Session, search: str | None = None, skip=0, limit=100):
    query=select(Student).order_by(Student.full_name).offset(skip).limit(limit)
    if search:
        term=f"%{normalize_search(search)}%"
        query=query.where(or_(Student.full_name.ilike(term), Student.registration_number.ilike(term), Student.identification_number.ilike(term)))
    return list(db.scalars(query).all())

def update_student(db: Session, student_id: int, data):
    student=get_student(db, student_id)
    for key,value in data.model_dump(exclude_unset=True).items():
        setattr(student, key, value.upper() if key == "registration_number" else value)
    try: db.commit(); db.refresh(student)
    except IntegrityError: db.rollback(); raise ConflictError("Registration number or identification number already exists")
    return student

def delete_student(db: Session, student_id: int):
    student=get_student(db, student_id); db.delete(student); db.commit()

def add_enrolment(db: Session, student_id: int, data):
    student=get_student(db, student_id); course=db.get(CourseUnit, data.course_unit_id)
    if not course or not course.is_active: raise NotFoundError("Active course/unit not found")
    if db.scalar(select(Enrolment).where(Enrolment.student_id==student_id, Enrolment.course_unit_id==course.id, Enrolment.academic_year==data.academic_year, Enrolment.semester==data.semester)):
        raise ConflictError("Student is already enrolled in this course/unit")
    record=Enrolment(student=student, course_unit=course, academic_year=data.academic_year, semester=data.semester, mark=round_mark(data.mark)); db.add(record); db.commit(); db.refresh(record); return record

def get_results(db: Session, student_id: int, academic_year: int | None = None, semester: str | None = None):
    student=get_student(db, student_id)
    query=select(Enrolment).options(joinedload(Enrolment.course_unit)).where(Enrolment.student_id==student_id).order_by(Enrolment.id)
    if academic_year is not None: query=query.where(Enrolment.academic_year==academic_year)
    if semester: query=query.where(Enrolment.semester==semester)
    records=list(db.scalars(query).all())
    total=sum((round_mark(r.mark) for r in records), round_mark(0)); average=round_mark(total/len(records)) if records else round_mark(0)
    courses=[EnrolmentRead(id=r.id, course_unit_id=r.course_unit_id, academic_year=r.academic_year, semester=r.semester, course_code=r.course_unit.code, course_name=r.course_unit.name, mark=round_mark(r.mark), grade=calculate_grade(r.mark)) for r in records]
    return StudentResults(academic_year=academic_year, semester=semester, student_id=student.id, student_name=student.full_name, registration_number=student.registration_number, identification_number=student.identification_number, courses=courses, summary=ResultsSummary(total_marks=total, average_mark=average, overall_grade=calculate_grade(average) if records else "N/A", course_count=len(records)))

def update_enrolment(db: Session, enrolment_id: int, mark):
    record=db.scalar(select(Enrolment).where(Enrolment.id==enrolment_id))
    if not record: raise NotFoundError("Enrolment not found")
    record.mark=round_mark(mark); db.commit(); db.refresh(record); return record

def delete_enrolment(db: Session, enrolment_id: int):
    record=db.scalar(select(Enrolment).where(Enrolment.id==enrolment_id))
    if not record: raise NotFoundError("Enrolment not found")
    db.delete(record); db.commit()


def bulk_upload_results(db: Session, student_id: int, academic_year: int, semester: str, csv_bytes: bytes):
    student = get_student(db, student_id)
    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError("CSV file must be UTF-8 encoded") from exc
    reader = csv.DictReader(io.StringIO(text))
    required = {"course_code", "mark"}
    headers = set(reader.fieldnames or [])
    if not required.issubset(headers):
        raise AppError("CSV must contain the required headers: course_code, mark")
    rows = list(reader)
    if not rows:
        raise AppError("CSV file contains no result rows")
    prepared = []
    seen_codes = set()
    errors = []
    for row_number, row in enumerate(rows, start=2):
        code = normalize_code(row.get("course_code", ""))
        raw_mark = (row.get("mark") or "").strip()
        if not code:
            errors.append(f"Row {row_number}: course_code is required")
            continue
        if code in seen_codes:
            errors.append(f"Row {row_number}: duplicate course_code {code} in file")
            continue
        seen_codes.add(code)
        try:
            mark = round_mark(Decimal(raw_mark))
        except (InvalidOperation, ValueError):
            errors.append(f"Row {row_number}: mark must be a number from 0 to 100")
            continue
        if mark < 0 or mark > 100:
            errors.append(f"Row {row_number}: mark must be a number from 0 to 100")
            continue
        course = db.scalar(select(CourseUnit).where(CourseUnit.code == code, CourseUnit.is_active.is_(True)))
        if not course:
            errors.append(f"Row {row_number}: active course/unit {code} was not found")
            continue
        existing = db.scalar(select(Enrolment).where(Enrolment.student_id == student_id, Enrolment.course_unit_id == course.id, Enrolment.academic_year == academic_year, Enrolment.semester == semester))
        if existing:
            errors.append(f"Row {row_number}: result already exists for {code}, Year {academic_year}, {semester}")
            continue
        prepared.append((row_number, course, mark))
    if errors:
        raise AppError("CSV upload rejected: " + "; ".join(errors))
    results = []
    try:
        for row_number, course, mark in prepared:
            record = Enrolment(student=student, course_unit=course, academic_year=academic_year, semester=semester, mark=mark)
            db.add(record)
            results.append(BulkUploadRow(row_number=row_number, course_code=course.code, mark=float(mark), grade=calculate_grade(mark)))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return BulkUploadResponse(student_id=student_id, academic_year=academic_year, semester=semester, inserted_count=len(results), results=results)


def bulk_upload_results_for_students(db: Session, academic_year: int, semester: str, csv_bytes: bytes):
    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError("CSV file must be UTF-8 encoded") from exc
    reader = csv.DictReader(io.StringIO(text))
    required = {"registration_number", "course_code", "mark"}
    headers = set(reader.fieldnames or [])
    if not required.issubset(headers):
        raise AppError("CSV must contain the required headers: registration_number, course_code, mark")
    rows = list(reader)
    if not rows:
        raise AppError("CSV file contains no result rows")

    prepared = []
    seen_keys = set()
    errors = []
    for row_number, row in enumerate(rows, start=2):
        registration_number = (row.get("registration_number") or "").strip().upper()
        code = normalize_code(row.get("course_code", ""))
        raw_mark = (row.get("mark") or "").strip()
        if not registration_number:
            errors.append(f"Row {row_number}: registration_number is required")
            continue
        if not code:
            errors.append(f"Row {row_number}: course_code is required")
            continue
        key = (registration_number, code)
        if key in seen_keys:
            errors.append(f"Row {row_number}: duplicate registration_number/course_code pair {registration_number}/{code} in file")
            continue
        seen_keys.add(key)
        student = db.scalar(select(Student).where(Student.registration_number == registration_number))
        if not student:
            errors.append(f"Row {row_number}: student registration_number {registration_number} was not found")
            continue
        try:
            mark = round_mark(Decimal(raw_mark))
        except (InvalidOperation, ValueError):
            errors.append(f"Row {row_number}: mark must be a number from 0 to 100")
            continue
        if mark < 0 or mark > 100:
            errors.append(f"Row {row_number}: mark must be a number from 0 to 100")
            continue
        course = db.scalar(select(CourseUnit).where(CourseUnit.code == code, CourseUnit.is_active.is_(True)))
        if not course:
            errors.append(f"Row {row_number}: active course/unit {code} was not found")
            continue
        existing = db.scalar(select(Enrolment).where(Enrolment.student_id == student.id, Enrolment.course_unit_id == course.id, Enrolment.academic_year == academic_year, Enrolment.semester == semester))
        if existing:
            errors.append(f"Row {row_number}: result already exists for {registration_number}/{code}, Year {academic_year}, {semester}")
            continue
        prepared.append((row_number, student, course, mark))

    if errors:
        raise AppError("CSV upload rejected: " + "; ".join(errors))

    results = []
    try:
        for row_number, student, course, mark in prepared:
            db.add(Enrolment(student=student, course_unit=course, academic_year=academic_year, semester=semester, mark=mark))
            results.append(BulkClassUploadRow(row_number=row_number, student_id=student.id, registration_number=student.registration_number, course_code=course.code, mark=float(mark), grade=calculate_grade(mark)))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return BulkClassUploadResponse(academic_year=academic_year, semester=semester, inserted_count=len(results), results=results)
