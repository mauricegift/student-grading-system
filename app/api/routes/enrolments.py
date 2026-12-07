from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.schemas.result import EnrolmentUpdate
from app.services import students
from app.helpers.grade import calculate_grade
router=APIRouter(prefix="/api/v1",tags=["Enrolments"])
@router.patch("/enrolments/{enrolment_id}")
def update_enrolment(enrolment_id:int,payload:EnrolmentUpdate,db:Session=Depends(get_db)):
    record=students.update_enrolment(db,enrolment_id,payload.mark); return {"id":record.id,"mark":record.mark,"grade":calculate_grade(record.mark)}
@router.delete("/enrolments/{enrolment_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_enrolment(enrolment_id:int,db:Session=Depends(get_db)): students.delete_enrolment(db,enrolment_id)
