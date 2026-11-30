from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, StrictBool
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from interviews import owned_interview
from automated_verification import verification_passed
from face_observation_policy import face_observations
from security_event_policy import (
    SecurityEventBatch,
    unique_events,
)



router = APIRouter(
    prefix="/api/interviews",
    tags=["Interview Security"],
)

HEARTBEAT_MAX_AGE = 20


class HeartbeatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fullscreen: StrictBool
    visible: StrictBool
    focused: StrictBool
    camera_ready: StrictBool


def add_event(db, interview_id, event_type):
    db.execute(
        text("""
            INSERT INTO interview_security_events (
                interview_id, event_type
            )
            VALUES (:id, :event)
        """),
        {
            "id": interview_id,
            "event": event_type,
        },
    )


@router.post("/{interview_id}/security/heartbeat")
def heartbeat(
    interview_id: str,
    request: HeartbeatRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id, user, db, lock=True
    )

    if interview.status != "scheduled":
        raise HTTPException(
            status_code=409,
            detail="Interview is not active.",
        )

    values = request.model_dump()
    values["id"] = str(interview.id)

    values["camera_ready"] = (
        request.camera_ready
        and face_observations.ready(
            user.id, interview.id
        )
    )

    previous = db.execute(
        text("""
            SELECT *,
                EXTRACT(
                    EPOCH FROM (
                        clock_timestamp() - last_heartbeat
                    )
                ) AS previous_age_seconds
            FROM interview_security_state
            WHERE interview_id = :id
            FOR UPDATE
        """),
        {"id": values["id"]},
    ).mappings().first()

    if interview.started_at:
        transitions = {
            "fullscreen": "fullscreen_exit",
            "visible": "tab_hidden",
            "focused": "window_blur",
            "camera_ready": "camera_not_ready",
        }

        if previous:
            if (
                previous["previous_age_seconds"]
                > HEARTBEAT_MAX_AGE
            ):
                add_event(
                    db,
                    values["id"],
                    "heartbeat_interrupted",
                )

            for field, event in transitions.items():
                if previous[field] and not values[field]:
                    add_event(
                        db, values["id"], event
                    )

            was_ready = all(
                previous[field]
                for field in transitions
            )

            now_ready = all(
                values[field]
                for field in transitions
            )

            if not was_ready and now_ready:
                add_event(
                    db,
                    values["id"],
                    "security_restored",
                )

    db.execute(
        text("""
            INSERT INTO interview_security_state (
                interview_id,
                fullscreen,
                visible,
                focused,
                camera_ready,
                last_heartbeat
            )
            VALUES (
                :id,
                :fullscreen,
                :visible,
                :focused,
                :camera_ready,
                clock_timestamp()
            )
            ON CONFLICT (interview_id)
            DO UPDATE SET
                fullscreen = EXCLUDED.fullscreen,
                visible = EXCLUDED.visible,
                focused = EXCLUDED.focused,
                camera_ready = EXCLUDED.camera_ready,
                last_heartbeat = clock_timestamp()
        """),
        values,
    )

    db.commit()

    return {
        "ready": all(
            values[field]
            for field in (
                "fullscreen",
                "visible",
                "focused",
                "camera_ready",
            )
        ),
        "heartbeat_received": True,
    }


def require_secure_environment(
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id, user, db
    )

    # Preserve existing completed-session idempotency.
    if interview.status == "completed":
        return

    if interview.status != "scheduled":
        raise HTTPException(
            status_code=409,
            detail="Interview is not active.",
        )

    state = db.execute(
        text("""
            SELECT fullscreen, visible,
                   focused, camera_ready,
                   EXTRACT(
                       EPOCH FROM (
                           clock_timestamp() - last_heartbeat
                       )
                   ) AS age_seconds
            FROM interview_security_state
            WHERE interview_id = :id
        """),
        {"id": str(interview.id)},
    ).mappings().first()

    if (
        not state
        or not (
            0 <= state["age_seconds"] <= HEARTBEAT_MAX_AGE
        )
    ):
        raise HTTPException(
            status_code=409,
            detail="Security heartbeat expired.",
        )

    if not all(
        state[field]
        for field in (
            "fullscreen",
            "visible",
            "focused",
            "camera_ready",
        )
    ):
        raise HTTPException(
            status_code=409,
            detail="Restore interview security requirements.",
        )

    if not face_observations.ready(
        user.id, interview.id
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Fresh single-face observation required."
            ),
        )

    if not interview.started_at:
        if not verification_passed(
            user.id, interview.id
        ):
            raise HTTPException(
                status_code=409,
                detail="Complete automated presence verification.",
            )




@router.post("/{interview_id}/security/events")
def receive_security_events(
    interview_id: str,
    request: SecurityEventBatch,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id, user, db, lock=True
    )

    if (
        interview.status != "scheduled"
        or not interview.started_at
    ):
        raise HTTPException(
            status_code=409,
            detail="Interview monitoring is not active.",
        )

    accepted = []
    inserted = 0

    for event in unique_events(request.events):

        # Browser observations remain distinguishable
        # from server-observed heartbeat transitions.
        if event.event_type not in {
            "tab_hidden",
            "window_blur",
            "fullscreen_exit",
        }:
            raise HTTPException(
                status_code=422,
                detail="Unsupported browser event.",
            )

        result = db.execute(
            text("""
                INSERT INTO interview_security_events (
                    interview_id,
                    event_type,
                    client_event_id
                )
                VALUES (
                    :interview_id,
                    :event_type,
                    CAST(:event_id AS UUID)
                )
                ON CONFLICT (
                    interview_id,
                    client_event_id
                )
                WHERE client_event_id IS NOT NULL
                DO NOTHING
            """),
            {
                "interview_id": str(interview.id),
                "event_type": "browser_" + event.event_type,
                "event_id": str(event.event_id),
            },
        )

        inserted += result.rowcount
        accepted.append(str(event.event_id))

    db.commit()

    return {
        "accepted_event_ids": accepted,
        "inserted": inserted,
    }


@router.get("/{interview_id}/security/summary")
def security_summary(
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id, user, db
    )

    rows = db.execute(
        text("""
            SELECT event_type, COUNT(*) AS total
            FROM interview_security_events
            WHERE interview_id = :id
            GROUP BY event_type
        """),
        {"id": str(interview.id)},
    ).mappings().all()

    return {
        "interview_id": str(interview.id),
        "events": {
            row["event_type"]: row["total"]
            for row in rows
        },
    }


@router.get("/{interview_id}/security/timeline")
def security_timeline(
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(
        interview_id, user, db
    )

    params = {"id": str(interview.id)}

    rows = db.execute(
        text("""
            SELECT id, event_type, created_at
            FROM interview_security_events
            WHERE interview_id = :id
            ORDER BY created_at DESC, id DESC
            LIMIT 200
        """),
        params,
    ).mappings().all()

    state = db.execute(
        text("""
            SELECT last_heartbeat
            FROM interview_security_state
            WHERE interview_id = :id
        """),
        params,
    ).mappings().first()

    total = db.execute(
        text("""
            SELECT COUNT(*)
            FROM interview_security_events
            WHERE interview_id = :id
        """),
        params,
    ).scalar_one()

    return {
        "interview_id": str(interview.id),
        "monitoring_observed": bool(
            interview.started_at is not None
            and state is not None
            and state["last_heartbeat"] is not None
            and state["last_heartbeat"] >= interview.started_at
        ),
        "total_events": total,
        "truncated": total > len(rows),
        "events": [
            {
                "id": row["id"],
                "type": row["event_type"],
                "timestamp": row["created_at"].isoformat(),
            }
            for row in reversed(rows)
        ],
    }
