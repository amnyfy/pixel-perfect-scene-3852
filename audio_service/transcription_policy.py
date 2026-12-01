import os


TECHNICAL_CONTEXT = (
    "Technical software engineering interview. "
    "Python, PostgreSQL, SQL, REST APIs, HTTP, "
    "FastAPI, JWT, React, TypeScript, Git, "
    "encapsulation and inheritance."
)


def transcription_options(profile=None):
    if profile is None:
        profile = os.getenv(
            "WHISPER_PROFILE",
            "current",
        )

    options = {
        "language": "en",
        "beam_size": 5,
        "vad_filter": True,
        "condition_on_previous_text": False,
    }

    if profile == "current":
        return options

    if profile == "technical_context":
        options["initial_prompt"] = TECHNICAL_CONTEXT
        return options

    raise ValueError(
        f"Unsupported Whisper profile: {profile}"
    )
