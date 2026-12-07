from decimal import Decimal
from app.helpers.grade import calculate_grade

def test_grade_boundaries():
    assert calculate_grade(100)=="A"; assert calculate_grade(80)=="A"; assert calculate_grade(79.99)=="B"; assert calculate_grade(70)=="B"; assert calculate_grade(69.99)=="C"; assert calculate_grade(60)=="C"; assert calculate_grade(59.99)=="D"; assert calculate_grade(50)=="D"; assert calculate_grade(49.99)=="F"
