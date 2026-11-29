from datetime import datetime, timezone
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    AwareDatetime,
    field_validator
)


class InterviewCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str = Field(min_length=2, max_length=150)

    type: Literal[
        "Technical", "HR", "Behavioral", "Mixed"
    ]

    difficulty: Literal[
        "Beginner", "Intermediate", "Advanced"
    ]

    duration: Literal[10, 15, 20, 30]

    scheduledAt: AwareDatetime

    topics: str | None = Field(
        default=None, max_length=400
    )

    resumeName: str | None = Field(
        default=None, max_length=255
    )

    @field_validator("role", mode="before")
    @classmethod
    def clean_role(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("scheduledAt")
    @classmethod
    def validate_schedule(cls, value):
        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "Choose a future date and time."
            )
        return value


class InterviewResponse(BaseModel):
    id: str
    role: str
    type: str
    difficulty: str
    duration: int
    scheduledAt: datetime
    status: str
    topics: str | None = None
    resumeName: str | None = None
    score: int | None = None
    questionsAnswered: int = 0
    startedAt: datetime | None = None


class InterviewReschedule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduledAt: AwareDatetime

    @field_validator("scheduledAt")
    @classmethod
    def validate_schedule(cls, value):
        if value <= datetime.now(timezone.utc):
            raise ValueError(
                "Choose a future date and time."
            )
        return value
