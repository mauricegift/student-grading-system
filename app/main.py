from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.routes import courses, enrolments, health, students
from app.core.config import get_settings
from app.helpers.exceptions import AppError
from app.db.session import Base, engine
import app.models  # noqa: F401
settings=get_settings()
@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment == "test":
        Base.metadata.create_all(bind=engine)
    yield

app=FastAPI(title=settings.app_name,version="1.0.0",debug=settings.debug,description="University student registration, course/unit marks, grading, and search API.", lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.exception_handler(AppError)
def app_error_handler(request:Request, exc:AppError): return JSONResponse(status_code=exc.status_code,content={"detail":exc.message})
app.include_router(health.router); app.include_router(students.router); app.include_router(courses.router); app.include_router(enrolments.router)
