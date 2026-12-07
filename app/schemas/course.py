from datetime import datetime
from pydantic import Field, field_validator
from app.schemas.common import APIModel
class CourseCreate(APIModel):
    code: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=2, max_length=150)
    @field_validator("code", "name")
    @classmethod
    def clean(cls, value: str) -> str:
        value = " ".join(value.strip().split())
        if not value: raise ValueError("Value cannot be blank")
        return value
class CourseRead(APIModel):
    id: int
    code: str
    name: str
    is_active: bool
    created_at: datetime
