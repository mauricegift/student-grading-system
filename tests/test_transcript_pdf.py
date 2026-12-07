from tests.conftest import client


def create_student_with_result():
    student = client.post(
        "/api/v1/students",
        json={
            "full_name": "Transcript Test Student",
            "registration_number": "PDF/2026/001",
            "identification_number": "PDF-ID-001",
        },
    ).json()
    course = client.post(
        "/api/v1/courses",
        json={"code": "PDF101", "name": "PDF Testing"},
    ).json()
    client.post(
        f"/api/v1/students/{student['id']}/enrolments",
        json={
            "course_unit_id": course["id"],
            "academic_year": 2,
            "semester": "Semester 1",
            "mark": 88,
        },
    )
    return student


def test_transcript_endpoint_returns_a_valid_pdf_download():
    student = create_student_with_result()

    response = client.get(
        f"/api/v1/students/{student['id']}/transcript.pdf",
        params={"academic_year": 2, "semester": "Semester 1"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 1000


def test_report_card_alias_returns_a_valid_pdf_for_the_requested_year_and_semester():
    student = create_student_with_result()

    response = client.get(
        f"/api/v1/students/{student['id']}/report-card.pdf",
        params={"academic_year": 2, "semester": "Semester 1"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_transcript_returns_not_found_when_year_and_semester_have_no_results():
    student = create_student_with_result()

    response = client.get(
        f"/api/v1/students/{student['id']}/transcript.pdf",
        params={"academic_year": 4, "semester": "Semester 2"},
    )

    assert response.status_code == 404
    assert "No grades found" in response.json()["detail"]


def test_transcript_rejects_an_invalid_semester():
    student = create_student_with_result()

    response = client.get(
        f"/api/v1/students/{student['id']}/transcript.pdf",
        params={"academic_year": 2, "semester": "Semester 3"},
    )

    assert response.status_code == 422
