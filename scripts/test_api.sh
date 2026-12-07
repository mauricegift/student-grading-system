#!/usr/bin/env bash
set -Eeuo pipefail

# Run against a locally hosted or remote API:
#   BASE_URL=http://localhost:8000 ./scripts/test_api.sh
# Requirements: curl, jq, and a writable /tmp directory.
BASE_URL="${BASE_URL:-http://localhost:8000}"
BASE_URL="${BASE_URL%/}"
API="$BASE_URL/api/v1"
TMP_DIR="${TMPDIR:-/tmp}/student-grading-api-test-$$"
mkdir -p "$TMP_DIR"
trap 'rm -rf "$TMP_DIR"' EXIT

pass() { printf '\033[32mPASS\033[0m %s\n' "$1"; }
request_json() { curl --silent --show-error --fail-with-body "$@"; }
request_status() { curl --silent --show-error -o /dev/null -w '%{http_code}' "$@"; }

printf 'Testing API at %s\n\n' "$BASE_URL"

status=$(request_status "$BASE_URL/health")
test "$status" = "200" && pass "GET /health"

student_json=$(request_json -X POST "$API/students" -H 'Content-Type: application/json' -d '{"full_name":"Postman Curl Student","registration_number":"TEST/2026/001","identification_number":"TEST-ID-001"}')
student_id=$(jq -er '.id' <<<"$student_json")
pass "POST /students (student_id=$student_id)"

course_json=$(request_json -X POST "$API/courses" -H 'Content-Type: application/json' -d '{"code":"CSC101","name":"Introduction to Programming"}')
course_id=$(jq -er '.id' <<<"$course_json")
pass "POST /courses (course_id=$course_id)"

request_json "$API/students" >/dev/null; pass "GET /students"
request_json "$API/students?search=Postman%20Curl" >/dev/null; pass "GET /students?search=..."
request_json "$API/students/$student_id" >/dev/null; pass "GET /students/{student_id}"
request_json -X PATCH "$API/students/$student_id" -H 'Content-Type: application/json' -d '{"full_name":"Postman Curl Student Updated"}' >/dev/null; pass "PATCH /students/{student_id}"
request_json "$API/courses" >/dev/null; pass "GET /courses"

result_json=$(request_json -X POST "$API/students/$student_id/enrolments" -H 'Content-Type: application/json' -d "{\"course_unit_id\":$course_id,\"academic_year\":1,\"semester\":\"Semester 1\",\"mark\":84}")
enrolment_id=$(jq -er '.id' <<<"$result_json")
pass "POST /students/{student_id}/enrolments (enrolment_id=$enrolment_id)"
request_json "$API/students/$student_id/results?academic_year=1&semester=Semester%201" >/dev/null; pass "GET /students/{student_id}/results"

request_json -X PATCH "$API/enrolments/$enrolment_id" -H 'Content-Type: application/json' -d '{"mark":86}' >/dev/null; pass "PATCH /enrolments/{enrolment_id}"

CSV_FILE="$TMP_DIR/results.csv"
printf 'course_code,course_name,mark\nCSC101,Introduction to Programming,88\n' > "$CSV_FILE"
# Use a different academic year/semester so the bulk upload is independent of the single result above.
request_json -X POST "$API/students/$student_id/results/bulk-upload?academic_year=2&semester=Semester%201" -F "file=@$CSV_FILE;type=text/csv" >/dev/null
pass "POST /students/{student_id}/results/bulk-upload (single-student)"

CLASS_CSV_FILE="$TMP_DIR/class-results.csv"
printf 'registration_number,course_code,course_name,mark\nTEST/2026/001,CSC101,Introduction to Programming,89\n' > "$CLASS_CSV_FILE"
request_json -X POST "$API/results/bulk-upload?academic_year=3&semester=Semester%201" -F "file=@$CLASS_CSV_FILE;type=text/csv" >/dev/null
pass "POST /results/bulk-upload (registration-number class upload)"

curl --silent --show-error --fail-with-body -D "$TMP_DIR/transcript.headers" -o "$TMP_DIR/transcript.pdf" "$API/students/$student_id/transcript.pdf?academic_year=1&semester=Semester%201"
grep -qi '^content-type: application/pdf' "$TMP_DIR/transcript.headers"
test "$(head -c 4 "$TMP_DIR/transcript.pdf")" = "%PDF"
pass "GET /students/{student_id}/transcript.pdf (valid PDF)"

curl --silent --show-error --fail-with-body -D "$TMP_DIR/report.headers" -o "$TMP_DIR/report-card.pdf" "$API/students/$student_id/report-card.pdf?academic_year=2&semester=Semester%201"
grep -qi '^content-type: application/pdf' "$TMP_DIR/report.headers"
test "$(head -c 4 "$TMP_DIR/report-card.pdf")" = "%PDF"
pass "GET /students/{student_id}/report-card.pdf (valid PDF)"

request_json -X DELETE "$API/enrolments/$enrolment_id" >/dev/null; pass "DELETE /enrolments/{enrolment_id}"
request_json -X DELETE "$API/students/$student_id" >/dev/null; pass "DELETE /students/{student_id}"

printf '\nAll API endpoint checks passed. PDFs saved temporarily under %s during the run.\n' "$TMP_DIR"
