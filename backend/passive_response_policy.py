"""Validate observations from the internal vision worker."""

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    Field,
    model_validator,
)


class PassiveObservation(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
    )

    face_count: int = Field(ge=0, le=2)

    face_size: Literal[
        "unavailable",
        "too_far",
        "too_close",
        "acceptable",
    ]

    brightness: float = Field(ge=0, le=255)
    sharpness: float = Field(ge=0)

    camera_ready: StrictBool

    issues: list[Literal[
        "too_dark",
        "too_bright",
        "too_blurry",
        "no_face",
        "multiple_faces",
        "too_far",
        "too_close",
        "face_size_unavailable",
    ]] = Field(max_length=8)

    identity_verified: Literal[False]
    liveness_verified: Literal[False]

    processing_time_ms: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_consistency(self):

        if self.identity_verified is not False:
            raise ValueError("Invalid identity claim.")

        if self.liveness_verified is not False:
            raise ValueError("Invalid liveness claim.")

        expected_ready = (
            self.face_count == 1
            and self.face_size == "acceptable"
            and not self.issues
        )

        if self.camera_ready != expected_ready:
            raise ValueError("Inconsistent readiness.")

        if (
            self.face_count == 0
            and "no_face" not in self.issues
        ):
            raise ValueError("Missing face observation.")

        if (
            self.face_count > 1
            and "multiple_faces" not in self.issues
        ):
            raise ValueError("Missing multiple-face observation.")

        if (
            self.face_count != 1
            and self.face_size != "unavailable"
        ):
            raise ValueError("Invalid face size.")

        if (
            self.face_count == 1
            and self.face_size != "acceptable"
        ):
            expected_issue = (
                "face_size_unavailable"
                if self.face_size == "unavailable"
                else self.face_size
            )

            if expected_issue not in self.issues:
                raise ValueError("Missing face-size issue.")

        return self
