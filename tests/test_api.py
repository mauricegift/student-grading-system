from tests.conftest import client

def setup_data():
    student=client.post("/api/v1/students",json={"full_name":"Amina Hassan","registration_number":"UON/2026/0145","identification_number":"28765431"})
    course=client.post("/api/v1/courses",json={"code":"CSC101","name":"Introduction to Programming"})
    return student.json(),course.json()

def test_health(): assert client.get("/health").json()=={"status":"ok"}
def test_student_course_result_and_search():
    s,c=setup_data(); assert s["registration_number"]=="UON/2026/0145"
    enrolled=client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":1,"semester":"Semester 1","mark":84}); assert enrolled.status_code==201; assert enrolled.json()["grade"]=="A"
    results=client.get(f"/api/v1/students/{s['id']}/results"); assert results.status_code==200; assert results.json()["summary"]["average_mark"]==84.0
    assert len(client.get("/api/v1/students?search=amina").json())==1
    assert len(client.get("/api/v1/students?search=28765431").json())==1
    pdf=client.get(f"/api/v1/students/{s['id']}/transcript.pdf?academic_year=1&semester=Semester%201")
    assert pdf.status_code==200 and pdf.headers["content-type"]=="application/pdf" and pdf.content.startswith(b"%PDF") and len(pdf.content)>1000
    assert client.get(f"/api/v1/students/{s['id']}/report-card.pdf?academic_year=1&semester=Semester%201").status_code==200
    second=client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":2,"semester":"Semester 1","mark":91})
    assert second.status_code==201
    semester_one=client.get(f"/api/v1/students/{s['id']}/results?academic_year=1&semester=Semester%201").json()
    semester_two=client.get(f"/api/v1/students/{s['id']}/results?academic_year=2&semester=Semester%201").json()
    assert semester_one["summary"]["course_count"]==1 and semester_one["summary"]["average_mark"]==84.0
    assert semester_two["summary"]["course_count"]==1 and semester_two["summary"]["average_mark"]==91.0
    third=client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":3,"semester":"Semester 2","mark":77})
    assert third.status_code==201

def test_validation_and_duplicate_protection():
    s,c=setup_data()
    assert client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":1,"semester":"Semester 1","mark":101}).status_code==422
    assert client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":1,"semester":"Semester 1","mark":75}).status_code==201
    assert client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":1,"semester":"Semester 1","mark":75}).status_code==409


def test_transcript_requires_grades_for_requested_semester():
    s,c=setup_data()
    response=client.get(f"/api/v1/students/{s['id']}/transcript.pdf?academic_year=4&semester=Semester%201")
    assert response.status_code==404


def test_invalid_semester_is_rejected():
    s,c=setup_data()
    response=client.post(f"/api/v1/students/{s['id']}/enrolments",json={"course_unit_id":c["id"],"academic_year":1,"semester":"Semester 3","mark":80})
    assert response.status_code==422


def test_bulk_upload_results_csv():
    s,c=setup_data()
    csv_content=b"course_code,course_name,mark\nCSC101,Introduction to Programming,86\n"
    response=client.post(f"/api/v1/students/{s['id']}/results/bulk-upload?academic_year=1&semester=Semester%202", files={"file": ("results.csv", csv_content, "text/csv")})
    assert response.status_code==201
    body=response.json()
    assert body["inserted_count"]==1 and body["academic_year"]==1 and body["semester"]=="Semester 2"
    assert body["results"][0]["grade"]=="A"
    result=client.get(f"/api/v1/students/{s['id']}/results?academic_year=1&semester=Semester%202").json()
    assert result["summary"]["average_mark"]==86.0

def test_bulk_upload_is_atomic_on_invalid_row():
    s,c=setup_data()
    csv_content=b"course_code,mark\nCSC101,86\nUNKNOWN999,91\n"
    response=client.post(f"/api/v1/students/{s['id']}/results/bulk-upload?academic_year=1&semester=Semester%202", files={"file": ("results.csv", csv_content, "text/csv")})
    assert response.status_code==400
    result=client.get(f"/api/v1/students/{s['id']}/results?academic_year=1&semester=Semester%202").json()
    assert result["summary"]["course_count"]==0
