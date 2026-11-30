"""Validation policy for browser security observations."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


SecurityEventType = Literal[
    "tab_hidden",
    "window_blur",
    "fullscreen_exit",
    "camera_unavailable",
    "security_restored",
]


class SecurityEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    event_type: SecurityEventType


class SecurityEventBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: list[SecurityEvent] = Field(
        min_length=1,
        max_length=50,
    )


def unique_events(events):
    seen = set()
    result = []

    for event in events:
        if event.event_id in seen:
            continue

        seen.add(event.event_id)
        result.append(event)

    return result
