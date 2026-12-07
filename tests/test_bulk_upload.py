from tests.conftest import client


def create_student_and_courses():
    student = client.post(
        "/api/v1/students",
        json={
            "full_name": "Bulk Upload Test Student",
            "registration_number": "BULK/2026/001",
            "identification_number": "BULK-ID-001",
        },
    ).json()
    course_one = client.post(
        "/api/v1/courses",
        json={"code": "BULK101", "name": "Bulk Programming"},
    ).json()
    course_two = client.post(
        "/api/v1/courses",
        json={"code": "BULK102", "name": "Bulk Mathematics"},
    ).json()
    return student, course_one, course_two


def upload(student_id, csv_content, academic_year=1, semester="Semester 1"):
    return client.post(
        f"/api/v1/students/{student_id}/results/bulk-upload",
        params={"academic_year": academic_year, "semester": semester},
        files={"file": ("results.csv", csv_content, "text/csv")},
    )


def upload_for_class(csv_content, academic_year=1, semester="Semester 1"):
    return client.post(
        "/api/v1/results/bulk-upload",
        params={"academic_year": academic_year, "semester": semester},
        files={"file": ("class-results.csv", csv_content, "text/csv")},
    )


def test_bulk_upload_inserts_all_valid_rows_and_returns_grades():
    student, course_one, course_two = create_student_and_courses()
    csv_content = (
        b"course_code,course_name,mark\n"
        b"BULK101,Bulk Programming,86\n"
        b"BULK102,Bulk Mathematics,74\n"
    )

    response = upload(student["id"], csv_content, academic_year=3, semester="Semester 2")

    assert response.status_code == 201
    body = response.json()
    assert body["student_id"] == student["id"]
    assert body["academic_year"] == 3
    assert body["semester"] == "Semester 2"
    assert body["inserted_count"] == 2
    assert [row["grade"] for row in body["results"]] == ["A", "B"]
    assert [row["row_number"] for row in body["results"]] == [2, 3]


def test_bulk_upload_is_atomic_when_a_row_has_an_unknown_course():
    student, course_one, course_two = create_student_and_courses()
    csv_content = b"course_code,mark\nBULK101,86\nDOES_NOT_EXIST,91\n"

    response = upload(student["id"], csv_content)

    assert response.status_code == 400
    assert "DOES_NOT_EXIST" in response.json()["detail"]
    results = client.get(
        f"/api/v1/students/{student['id']}/results",
        params={"academic_year": 1, "semester": "Semester 1"},
    ).json()
    assert results["summary"]["course_count"] == 0


def test_bulk_upload_rejects_missing_headers_and_invalid_marks():
    student, course_one, course_two = create_student_and_courses()

    missing_header = upload(student["id"], b"course_name,mark\nAnything,80\n")
    assert missing_header.status_code == 400
    assert "required headers" in missing_header.json()["detail"]

    invalid_mark = upload(student["id"], b"course_code,mark\nBULK101,101\n")
    assert invalid_mark.status_code == 400
    assert "0 to 100" in invalid_mark.json()["detail"]


def test_bulk_upload_rejects_duplicate_course_codes_in_same_file():
    student, course_one, course_two = create_student_and_courses()
    csv_content = b"course_code,mark\nBULK101,80\nBULK101,81\n"

    response = upload(student["id"], csv_content)

    assert response.status_code == 400
    assert "duplicate course_code" in response.json()["detail"]


def test_class_bulk_upload_maps_each_row_using_registration_number():
    first_student, course_one, course_two = create_student_and_courses()
    second_student = client.post(
        "/api/v1/students",
        json={
            "full_name": "Second Bulk Student",
            "registration_number": "BULK/2026/002",
            "identification_number": "BULK-ID-002",
        },
    ).json()
    csv_content = (
        b"registration_number,course_code,course_name,mark\n"
        b"BULK/2026/001,BULK101,Bulk Programming,86\n"
        b"BULK/2026/002,BULK102,Bulk Mathematics,74\n"
    )

    response = upload_for_class(csv_content, academic_year=3, semester="Semester 2")

    assert response.status_code == 201
    body = response.json()
    assert body["inserted_count"] == 2
    assert {row["registration_number"] for row in body["results"]} == {"BULK/2026/001", "BULK/2026/002"}
    assert {row["student_id"] for row in body["results"]} == {first_student["id"], second_student["id"]}


def test_class_bulk_upload_requires_registration_number_header():
    response = upload_for_class(b"course_code,mark\nBULK101,80\n")

    assert response.status_code == 400
    assert "registration_number" in response.json()["detail"]


def test_class_bulk_upload_rolls_back_all_rows_when_one_student_is_unknown():
    student, course_one, course_two = create_student_and_courses()
    csv_content = (
        b"registration_number,course_code,mark\n"
        b"BULK/2026/001,BULK101,86\n"
        b"UNKNOWN/2026/999,BULK102,74\n"
    )

    response = upload_for_class(csv_content, academic_year=4, semester="Semester 1")

    assert response.status_code == 400
    assert "UNKNOWN/2026/999" in response.json()["detail"]
    results = client.get(
        f"/api/v1/students/{student['id']}/results",
        params={"academic_year": 4, "semester": "Semester 1"},
    ).json()
    assert results["summary"]["course_count"] == 0
