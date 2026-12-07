from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.schemas.student import StudentCreate, StudentRead, StudentUpdate
from app.schemas.result import EnrolmentCreate, EnrolmentRead, StudentResults, BulkUploadResponse, BulkClassUploadResponse
from app.services import students
from app.helpers.grade import calculate_grade
from app.helpers.exceptions import AppError
from app.services.transcripts import build_transcript_pdf
from fastapi.responses import Response
from typing import Literal
router=APIRouter(prefix="/api/v1", tags=["Students"])
@router.post("/students", response_model=StudentRead, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: Session=Depends(get_db)): return students.create_student(db,payload)
@router.get("/students", response_model=list[StudentRead])
def list_students(search: str|None=Query(None), skip: int=Query(0,ge=0), limit: int=Query(100,ge=1,le=200), db: Session=Depends(get_db)): return students.list_students(db,search,skip,limit)
@router.get("/students/{student_id}", response_model=StudentRead)
def get_student(student_id:int, db:Session=Depends(get_db)): return students.get_student(db,student_id)
@router.patch("/students/{student_id}", response_model=StudentRead)
def update_student(student_id:int, payload:StudentUpdate, db:Session=Depends(get_db)): return students.update_student(db,student_id,payload)
@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id:int, db:Session=Depends(get_db)): students.delete_student(db,student_id)
@router.post("/students/{student_id}/enrolments", response_model=EnrolmentRead, status_code=status.HTTP_201_CREATED)
def add_enrolment(student_id:int, payload:EnrolmentCreate, db:Session=Depends(get_db)):
    record=students.add_enrolment(db,student_id,payload)
    return EnrolmentRead(id=record.id,course_unit_id=record.course_unit_id,academic_year=record.academic_year,semester=record.semester,course_code=record.course_unit.code,course_name=record.course_unit.name,mark=record.mark,grade=calculate_grade(record.mark))
@router.get("/students/{student_id}/results", response_model=StudentResults)
def results(student_id:int, academic_year: int|None = Query(None, ge=1, le=4), semester: Literal["Semester 1", "Semester 2"]|None = Query(None), db:Session=Depends(get_db)): return students.get_results(db,student_id,academic_year,semester)
@router.get("/students/{student_id}/transcript.pdf", response_class=Response)
@router.get("/students/{student_id}/report-card.pdf", response_class=Response)
def transcript(student_id:int, academic_year: int = Query(1, ge=1, le=4), semester: Literal["Semester 1", "Semester 2"] = Query("Semester 1"), db:Session=Depends(get_db)):
    pdf=build_transcript_pdf(db, student_id, academic_year, semester)
    safe_name = f"year-{academic_year}-" + semester.lower().replace(" ", "-")
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=transcript-{student_id}-{safe_name}.pdf"})

@router.post("/students/{student_id}/results/bulk-upload", response_model=BulkUploadResponse, status_code=status.HTTP_201_CREATED)
def bulk_upload_results(student_id: int, academic_year: int = Query(..., ge=1, le=4), semester: Literal["Semester 1", "Semester 2"] = Query(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in {"text/csv", "application/csv", "application/vnd.ms-excel", None}:
        raise AppError("Upload must be a CSV file")
    return students.bulk_upload_results(db, student_id, academic_year, semester, file.file.read())

@router.post("/results/bulk-upload", response_model=BulkClassUploadResponse, status_code=status.HTTP_201_CREATED)
def bulk_upload_results_for_students(academic_year: int = Query(..., ge=1, le=4), semester: Literal["Semester 1", "Semester 2"] = Query(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in {"text/csv", "application/csv", "application/vnd.ms-excel", None}:
        raise AppError("Upload must be a CSV file")
    return students.bulk_upload_results_for_students(db, academic_year, semester, file.file.read())
