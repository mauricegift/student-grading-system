from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from app.schemas.common import APIModel
class EnrolmentCreate(APIModel):
    course_unit_id: int = Field(gt=0)
    academic_year: int = Field(default=1, ge=1, le=4)
    semester: Literal["Semester 1", "Semester 2"] = "Semester 1"
    mark: Decimal = Field(ge=0, le=100)
class EnrolmentUpdate(APIModel):
    mark: Decimal = Field(ge=0, le=100)
class EnrolmentRead(APIModel):
    id: int
    course_unit_id: int
    academic_year: int
    semester: str
    course_code: str
    course_name: str
    mark: float
    grade: str
class ResultsSummary(BaseModel):
    total_marks: float
    average_mark: float
    overall_grade: str
    course_count: int
class StudentResults(APIModel):
    academic_year: int | None = None
    semester: str | None = None
    student_id: int
    student_name: str
    registration_number: str
    identification_number: str
    courses: list[EnrolmentRead]
    summary: ResultsSummary

class BulkUploadRow(BaseModel):
    row_number: int
    course_code: str
    mark: float
    grade: str

class BulkUploadResponse(BaseModel):
    student_id: int
    academic_year: int
    semester: str
    inserted_count: int
    results: list[BulkUploadRow]

class BulkClassUploadRow(BaseModel):
    row_number: int
    student_id: int
    registration_number: str
    course_code: str
    mark: float
    grade: str

class BulkClassUploadResponse(BaseModel):
    academic_year: int
    semester: str
    inserted_count: int
    results: list[BulkClassUploadRow]
