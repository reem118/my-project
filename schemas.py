from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RequirementStatus(str, Enum):
    COVERED = "Covered"
    MISSING = "Missing"
    POTENTIALLY_NON_COMPLIANT = "Potentially Non-Compliant"


class RequirementResultCreate(BaseModel):
    """نتيجة واحدة جاية من الـ AI (بعد ما الـ Parser يحولها)."""

    requirement_text: str = Field(min_length=1)
    status: RequirementStatus
    evidence_text: str | None = None
    source_text: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)

    @field_validator("requirement_text")
    @classmethod
    def requirement_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("requirement_text must not be empty")
        return v

    @field_validator("evidence_text", "source_text")
    @classmethod
    def empty_to_none(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


class RequirementResultOut(BaseModel):
    """شكل النتيجة اللي بنرجعها في الـ GET."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    document_id: int
    requirement_text: str
    status: str
    evidence_text: str | None
    source_text: str | None
    confidence: float | None
    created_at: datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class DocumentCreate(BaseModel):
    file_name: str = Field(min_length=1)


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    file_name: str


class UploadSummary(BaseModel):
    saved: int
    rejected: int
    errors: list[dict]