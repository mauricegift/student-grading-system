from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.schemas.course import CourseCreate, CourseRead
from app.services import courses
router=APIRouter(prefix="/api/v1",tags=["Courses/Units"])
@router.post("/courses",response_model=CourseRead,status_code=status.HTTP_201_CREATED)
def create_course(payload:CourseCreate,db:Session=Depends(get_db)): return courses.create_course(db,payload)
@router.get("/courses",response_model=list[CourseRead])
def list_courses(active_only:bool=Query(True),db:Session=Depends(get_db)): return courses.list_courses(db,active_only)
