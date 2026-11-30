from uuid import uuid4
from datetime import datetime

from sqlalchemy import (
    String, Integer, Text, DateTime,
    ForeignKey, CheckConstraint, func
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from database import Base
from models import User


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )

    role: Mapped[str] = mapped_column(String(150))
    type: Mapped[str] = mapped_column(String(30))
    difficulty: Mapped[str] = mapped_column(String(30))
    duration: Mapped[int] = mapped_column(Integer)

    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="scheduled",
        nullable=False
    )

    topics: Mapped[str | None] = mapped_column(Text)

    resume_name: Mapped[str | None] = mapped_column(
        String(255)
    )

    job_description: Mapped[str | None] = mapped_column(Text)

    jd_analysis: Mapped[dict | None] = mapped_column(JSONB)

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    score: Mapped[int | None] = mapped_column(Integer)

    questions_answered: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'completed', 'cancelled', 'missed')",
            name="valid_interview_status"
        ),
        CheckConstraint(
            "duration IN (10, 15, 20, 30)",
            name="valid_interview_duration"
        ),
        CheckConstraint(
            "score BETWEEN 0 AND 100",
            name="valid_interview_score"
        ),
        CheckConstraint(
            "questions_answered >= 0",
            name="valid_questions_answered"
        ),
    )


class InterviewMessage(Base):
    __tablename__ = "interview_messages"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    interview_id: Mapped[str] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )

    sequence_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    speaker: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "speaker IN ('interviewer', 'candidate')",
            name="valid_message_speaker"
        ),
    )


class AssessmentReport(Base):
    __tablename__ = "assessment_reports"

    interview_id: Mapped[str] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"),
        primary_key=True
    )

    score: Mapped[int | None] = mapped_column(Integer)

    assessment_details: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True
    )

    strengths: Mapped[list[str]] = mapped_column(
        JSONB, default=list
    )

    improvements: Mapped[list[str]] = mapped_column(
        JSONB, default=list
    )

    not_assessed: Mapped[list[str]] = mapped_column(
        JSONB, default=list
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "score BETWEEN 0 AND 100",
            name="valid_report_score"
        ),
    )
