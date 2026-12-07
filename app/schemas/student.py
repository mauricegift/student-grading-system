from datetime import datetime
from pydantic import Field, field_validator
from app.schemas.common import APIModel

def clean_text(value: str) -> str:
    value = " ".join(value.strip().split())
    if not value: raise ValueError("Value cannot be blank")
    return value

class StudentCreate(APIModel):
    full_name: str = Field(min_length=2, max_length=120)
    registration_number: str = Field(min_length=1, max_length=50)
    identification_number: str = Field(min_length=1, max_length=80)
    _clean_name = field_validator("full_name")(clean_text)
    _clean_registration = field_validator("registration_number")(clean_text)
    _clean_identification = field_validator("identification_number")(clean_text)

class StudentUpdate(APIModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    registration_number: str | None = Field(default=None, min_length=1, max_length=50)
    identification_number: str | None = Field(default=None, min_length=1, max_length=80)
    _clean_name = field_validator("full_name")(lambda v: clean_text(v) if v is not None else v)
    _clean_registration = field_validator("registration_number")(lambda v: clean_text(v) if v is not None else v)
    _clean_identification = field_validator("identification_number")(lambda v: clean_text(v) if v is not None else v)

class StudentRead(APIModel):
    id: int
    full_name: str
    registration_number: str
    identification_number: str
    created_at: datetime
    updated_at: datetime
