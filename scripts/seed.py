from app.db.session import SessionLocal
from app.models import CourseUnit
from app.services.courses import create_course
from app.schemas.course import CourseCreate

def main():
    db=SessionLocal()
    try:
        for code,name in [("CSC101","Introduction to Programming"),("MAT102","University Mathematics"),("ENG103","Communication Skills")]:
            if not db.query(CourseUnit).filter(CourseUnit.code==code).first(): create_course(db,CourseCreate(code=code,name=name))
        print("Seed courses created or already present.")
    finally: db.close()
if __name__ == "__main__": main()
