from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Literal


class PrepareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jd: str = Field(min_length=20, max_length=20000)


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    answer: str = Field(min_length=1, max_length=4000)


class SavedAnalysis(BaseModel):
    role: str
    skills: list[str]
    responsibilities: list[str]
    experience: str


class SavedMessage(BaseModel):
    id: str
    speaker: Literal["interviewer", "candidate"]
    text: str
    sequenceNumber: int
    createdAt: datetime


class SavedReport(BaseModel):
    score: int | None = Field(ge=0, le=100)
    assessment_details: dict | None = None
    strengths: list[str]
    improvements: list[str]
    not_assessed: list[str]


class SessionResponse(BaseModel):
    interviewId: str
    status: str
    jd: str | None = None
    analysis: SavedAnalysis | None = None
    startedAt: datetime | None = None
    messages: list[SavedMessage]
    questionsAnswered: int
    totalQuestions: int = 5
    report: SavedReport | None = None
