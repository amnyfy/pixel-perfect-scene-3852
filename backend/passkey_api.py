"""Authenticated WebAuthn enrollment and interview step-up."""

import os
from hashlib import sha256
import time

from threading import Lock
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from webauthn import (
    generate_registration_options,
    verify_registration_response,
    generate_authentication_options,
    verify_authentication_response,
)

from webauthn.helpers import (
    options_to_json,
    base64url_to_bytes,
    bytes_to_base64url,
)

from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    UserVerificationRequirement,
    PublicKeyCredentialDescriptor,
)

from webauthn.helpers.exceptions import WebAuthnException

from auth import get_current_user
from security import verify_password
from database import get_db
from interviews import owned_interview
from passive_verification import require_consent
from passive_session_policy import passive_sessions
from passkey_policy import challenges

import json


router = APIRouter(
    prefix="/api",
    tags=["Candidate Passkeys"],
)

RP_ID = os.getenv(
    "WEBAUTHN_RP_ID", "localhost"
)

ORIGIN = os.getenv(
    "WEBAUTHN_ORIGIN",
    "http://localhost:8081",
)

RP_NAME = "InterviewAI"

MAX_CREDENTIALS = 5
AUTH_VALIDITY = 120
MAX_GRANTS = 1000

grants = {}
grant_lock = Lock()


class RegistrationConfirmation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(
        min_length=1,
        max_length=1024,
    )


class CredentialRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    credential: dict[str, Any] = Field(
        max_length=12
    )


def login_session_key(request: Request):
    authorization = request.headers.get(
        "Authorization", ""
    )

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    return sha256(token.encode()).hexdigest()


def invalidate_grants(uid, iid=None):
    with grant_lock:
        keys = [
            key for key in grants
            if key[0] == str(uid)
            and (
                iid is None
                or key[1] == str(iid)
            )
        ]

        for key in keys:
            grants.pop(key, None)


def issue_challenge(key):
    try:
        return challenges.issue(key)
    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="Authentication temporarily busy.",
        ) from error


def consume_challenge(key):
    challenge = challenges.consume(key)

    if challenge is None:
        raise HTTPException(
            status_code=409,
            detail="Challenge expired or already used.",
        )

    return challenge


def credentials_for(db, uid):
    return db.execute(
        text("""
            SELECT credential_id, public_key, sign_count
            FROM candidate_passkeys
            WHERE user_id = :uid
            ORDER BY created_at
        """),
        {"uid": uid},
    ).mappings().all()


def descriptors(rows):
    return [
        PublicKeyCredentialDescriptor(
            id=base64url_to_bytes(
                row["credential_id"]
            )
        )
        for row in rows
    ]


def lock_user(db, uid):
    db.execute(
        text("""
            SELECT id FROM users
            WHERE id = :uid
            FOR UPDATE
        """),
        {"uid": uid},
    ).scalar_one()


def active_interview(interview_id, user, db, lock=False):
    db.expire_all()

    interview = owned_interview(
        interview_id, user, db, lock=lock
    )

    if (
        interview.status != "scheduled"
        or not interview.job_description
    ):
        raise HTTPException(
            status_code=409,
            detail="Prepared active interview required.",
        )

    return interview


def record_grant(uid, iid, consent_at, session_key=None):
    with grant_lock:
        now = time.monotonic()

        expired = [
            key for key, value in grants.items()
            if value[0] <= now
        ]

        for key in expired:
            grants.pop(key, None)

        key = (str(uid), str(iid))

        if (
            key not in grants
            and len(grants) >= MAX_GRANTS
        ):
            raise HTTPException(
                status_code=503,
                detail="Authorization capacity reached.",
            )

        grants[key] = (
            now + AUTH_VALIDITY,
            consent_at,
            session_key,
        )


def passkey_authenticated(uid, iid, consent_at, session_key=None):
    with grant_lock:
        value = grants.get(
            (str(uid), str(iid))
        )

        return bool(
            value
            and value[0] > time.monotonic()
            and value[1] == consent_at
            and len(value) == 3
            and value[2] == session_key
        )


@router.get("/passkeys/status")
def passkey_status(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = credentials_for(db, str(user.id))

    return {
        "registered": bool(rows),
        "credential_count": len(rows),
    }


@router.post("/passkeys/register/options")
def registration_options(
    request: Request,
    confirmation: RegistrationConfirmation,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = str(user.id)

    consent_at = require_consent(db, uid)

    if not verify_password(
        confirmation.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Password confirmation failed.",
        )

    rows = credentials_for(db, uid)

    if len(rows) >= MAX_CREDENTIALS:
        raise HTTPException(
            status_code=409,
            detail="Maximum passkeys reached.",
        )

    options = generate_registration_options(
        rp_id=RP_ID,
        rp_name=RP_NAME,
        user_id=uid.encode(),
        user_name=user.email,
        challenge=issue_challenge(
            (uid, "register", login_session_key(request), consent_at)
        ),
        timeout=120000,
        exclude_credentials=descriptors(rows),
        authenticator_selection=(
            AuthenticatorSelectionCriteria(
                user_verification=(
                    UserVerificationRequirement.REQUIRED
                )
            )
        ),
    )

    return json.loads(options_to_json(options))


@router.post("/passkeys/register/verify")
def registration_verify(
    request: Request,
    body: CredentialRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uid = str(user.id)

    consent_at = require_consent(db, uid)

    challenge = consume_challenge(
        (uid, "register", login_session_key(request), consent_at)
    )

    try:
        result = verify_registration_response(
            credential=body.credential,
            expected_challenge=challenge,
            expected_rp_id=RP_ID,
            expected_origin=ORIGIN,
            require_user_verification=True,
        )

    except (
        WebAuthnException,
        ValueError,
        TypeError,
        KeyError,
    ) as error:
        raise HTTPException(
            status_code=400,
            detail="Passkey registration failed.",
        ) from error

    lock_user(db, uid)
    if require_consent(db, uid, lock=True) != consent_at:
        raise HTTPException(
            status_code=409,
            detail="Enrollment consent changed.",
        )

    if len(credentials_for(db, uid)) >= MAX_CREDENTIALS:
        raise HTTPException(
            status_code=409,
            detail="Maximum passkeys reached.",
        )

    try:
        db.execute(
            text("""
                INSERT INTO candidate_passkeys (
                    credential_id,
                    user_id,
                    public_key,
                    sign_count
                )
                VALUES (
                    :cid, :uid, :key, :count
                )
            """),
            {
                "cid": bytes_to_base64url(
                    result.credential_id
                ),
                "uid": uid,
                "key": result.credential_public_key,
                "count": result.sign_count,
            },
        )

        db.commit()

    except IntegrityError as error:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Credential already registered.",
        ) from error

    return {"registered": True}


@router.post(
    "/interviews/{interview_id}/passkey/options"
)
def authentication_options(
    request: Request,
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    active_interview(interview_id, user, db)

    uid = str(user.id)
    consent_at = require_consent(db, uid)

    rows = credentials_for(db, uid)

    if not rows:
        raise HTTPException(
            status_code=409,
            detail="Register a passkey first.",
        )

    options = generate_authentication_options(
        rp_id=RP_ID,
        challenge=issue_challenge(
            (
                uid,
                "authenticate",
                interview_id,
                consent_at,
                login_session_key(request),
            )
        ),
        timeout=120000,
        allow_credentials=descriptors(rows),
        user_verification=(
            UserVerificationRequirement.REQUIRED
        ),
    )

    return json.loads(options_to_json(options))


@router.post(
    "/interviews/{interview_id}/passkey/verify"
)
def authentication_verify(
    request: Request,
    interview_id: str,
    body: CredentialRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    active_interview(interview_id, user, db)

    uid = str(user.id)
    consent_at = require_consent(db, uid)

    challenge = consume_challenge(
        (
            uid,
            "authenticate",
            interview_id,
            consent_at,
            login_session_key(request),
        )
    )

    cid = body.credential.get("id")

    if not isinstance(cid, str):
        raise HTTPException(
            status_code=400,
            detail="Invalid credential.",
        )

    row = db.execute(
        text("""
            SELECT public_key, sign_count
            FROM candidate_passkeys
            WHERE credential_id = :cid
              AND user_id = :uid
            FOR UPDATE
        """),
        {"cid": cid, "uid": uid},
    ).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=400,
            detail="Credential not recognized.",
        )

    try:
        result = verify_authentication_response(
            credential=body.credential,
            expected_challenge=challenge,
            expected_rp_id=RP_ID,
            expected_origin=ORIGIN,
            credential_public_key=bytes(
                row["public_key"]
            ),
            credential_current_sign_count=(
                row["sign_count"]
            ),
            require_user_verification=True,
        )

    except (
        WebAuthnException,
        ValueError,
        TypeError,
        KeyError,
    ) as error:
        raise HTTPException(
            status_code=400,
            detail="Passkey authentication failed.",
        ) from error

    active_interview(interview_id, user, db, lock=True)

    if require_consent(
        db, uid, lock=True
    ) != consent_at:
        raise HTTPException(
            status_code=409,
            detail="Enrollment consent changed.",
        )

    db.execute(
        text("""
            UPDATE candidate_passkeys
            SET sign_count = :count,
                last_used_at = NOW()
            WHERE credential_id = :cid
              AND user_id = :uid
        """),
        {
            "count": result.new_sign_count,
            "cid": cid,
            "uid": uid,
        },
    )

    db.commit()

    record_grant(
        uid, interview_id, consent_at,
        login_session_key(request)
    )

    return {
        "passkey_authenticated": True,
        "valid_for_seconds": AUTH_VALIDITY,
        "identity_verified": False,
    }


@router.get(
    "/interviews/{interview_id}/verification/readiness"
)
def verification_readiness(
    request: Request,
    interview_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    active_interview(interview_id, user, db)

    uid = str(user.id)
    consent_at = require_consent(db, uid)

    authenticated = passkey_authenticated(
        uid, interview_id, consent_at,
        login_session_key(request)
    )

    camera_ready = passive_sessions.ready(
        uid, interview_id
    )

    return {
        "passkey_authenticated": authenticated,
        "camera_ready": camera_ready,
        "readiness_checks_passed": (
            authenticated and camera_ready
        ),
        "identity_verified": False,
        "liveness_verified": False,
    }
