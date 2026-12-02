import fcntl
import json
import os
import re
import tempfile

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


VERSION_PATTERN = re.compile(
    r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$"
)

DIGEST_PATTERN = re.compile(
    r"^[a-f0-9]{64}$"
)


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_version(version):

    if (
        not isinstance(version, str)
        or not VERSION_PATTERN.fullmatch(version)
    ):
        raise ValueError("Invalid model version.")


def validate_digest(digest):

    if (
        not isinstance(digest, str)
        or not DIGEST_PATTERN.fullmatch(digest)
    ):
        raise ValueError("Invalid model digest.")


class ModelRegistry:

    def __init__(self, path):

        self.path = Path(path)
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.lock_path = self.path.with_suffix(
            ".lock"
        )

    @contextmanager
    def locked(self):

        with self.lock_path.open("a") as lock:

            fcntl.flock(
                lock.fileno(),
                fcntl.LOCK_EX,
            )

            try:
                yield
            finally:
                fcntl.flock(
                    lock.fileno(),
                    fcntl.LOCK_UN,
                )

    def _read(self):

        if not self.path.exists():

            return {
                "schema_version": 1,
                "models": {},
                "active_version": None,
                "history": [],
            }

        state = json.loads(
            self.path.read_text()
        )

        if state.get("schema_version") != 1:
            raise ValueError(
                "Unsupported registry schema."
            )

        if not isinstance(
            state.get("models"), dict
        ):
            raise ValueError(
                "Invalid model registry."
            )

        if not isinstance(
            state.get("history"), list
        ):
            raise ValueError(
                "Invalid registry history."
            )

        active = state.get("active_version")

        if active is not None:

            if active not in state["models"]:
                raise ValueError(
                    "Unknown active model."
                )

            if (
                state["models"][active]["status"]
                != "approved"
            ):
                raise ValueError(
                    "Active model is not approved."
                )

        return state

    def _write(self, state):

        temporary = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=self.path.parent,
                delete=False,
                encoding="utf-8",
            ) as handle:

                temporary = Path(handle.name)

                json.dump(
                    state,
                    handle,
                    indent=2,
                    allow_nan=False,
                )

                handle.flush()
                os.fsync(handle.fileno())

            os.replace(
                temporary,
                self.path,
            )

        finally:

            if (
                temporary is not None
                and temporary.exists()
            ):
                temporary.unlink()

    def snapshot(self):

        with self.locked():
            return self._read()

    def _event(self, state, action, **details):

        state["history"].append({
            "action": action,
            "timestamp": now(),
            **details,
        })

    def register(
        self,
        version,
        model_name,
        digest,
        baseline=False,
    ):

        validate_version(version)
        validate_digest(digest)

        if (
            not isinstance(model_name, str)
            or not 1 <= len(model_name) <= 200
            or any(
                ord(char) < 32
                for char in model_name
            )
        ):
            raise ValueError("Invalid model name.")

        if type(baseline) is not bool:
            raise ValueError("Invalid baseline flag.")

        with self.locked():

            state = self._read()

            if version in state["models"]:
                raise ValueError(
                    "Model version already exists."
                )

            if any(
                item["digest"] == digest
                for item in state["models"].values()
            ):
                raise ValueError(
                    "Model digest already registered."
                )

            if baseline and state["models"]:
                raise ValueError(
                    "Baseline must be registered first."
                )

            if not baseline and not state["models"]:
                raise ValueError(
                    "Register a baseline first."
                )

            state["models"][version] = {
                "version": version,
                "model_name": model_name,
                "digest": digest,
                "baseline": baseline,
                "status": (
                    "approved"
                    if baseline
                    else "registered"
                ),
                "created_at": now(),
                "evaluation": None,
                "review": None,
            }

            if baseline:
                state["active_version"] = version

            self._event(
                state,
                "registered",
                version=version,
                baseline=baseline,
            )

            self._write(state)

    def record_evaluation(
        self,
        version,
        baseline_version,
        report_digest,
        screening_passed,
    ):

        validate_digest(report_digest)

        if type(screening_passed) is not bool:
            raise ValueError(
                "Invalid evaluation decision."
            )

        with self.locked():

            state = self._read()

            model = state["models"][version]
            baseline = state["models"][baseline_version]

            if version == baseline_version:
                raise ValueError(
                    "Cannot evaluate against itself."
                )

            if baseline["status"] != "approved":
                raise ValueError(
                    "Comparison model is not approved."
                )

            if model["status"] != "registered":
                raise ValueError(
                    "Model is not awaiting evaluation."
                )

            model["evaluation"] = {
                "baseline_version": baseline_version,
                "report_digest": report_digest,
                "screening_passed": screening_passed,
                "recorded_at": now(),
            }

            model["status"] = (
                "evaluated"
                if screening_passed
                else "rejected"
            )

            self._event(
                state,
                "evaluated",
                version=version,
                screening_passed=screening_passed,
            )

            self._write(state)

    def approve(
        self,
        version,
        reviewer,
        review_digest,
    ):

        validate_digest(review_digest)

        if (
            not isinstance(reviewer, str)
            or not 1 <= len(reviewer.strip()) <= 100
        ):
            raise ValueError("Reviewer required.")

        with self.locked():

            state = self._read()
            model = state["models"][version]

            if model["status"] != "evaluated":
                raise ValueError(
                    "Model has not passed evaluation."
                )

            if not model["evaluation"]["screening_passed"]:
                raise ValueError(
                    "Evaluation screening failed."
                )

            model["status"] = "approved"

            model["review"] = {
                "reviewer": reviewer.strip(),
                "review_digest": review_digest,
                "approved_at": now(),
            }

            self._event(
                state,
                "approved",
                version=version,
            )

            self._write(state)

    def activate(
        self,
        version,
        confirmed=False,
    ):

        if confirmed is not True:
            raise ValueError(
                "Explicit activation confirmation required."
            )

        with self.locked():

            state = self._read()
            model = state["models"][version]

            if model["status"] != "approved":
                raise ValueError(
                    "Model is not approved."
                )

            previous = state["active_version"]

            if previous == version:
                return False

            state["active_version"] = version

            self._event(
                state,
                "activated",
                previous=previous,
                version=version,
            )

            self._write(state)

            return True

    def rollback(self, confirmed=False):

        if confirmed is not True:
            raise ValueError(
                "Explicit rollback confirmation required."
            )

        with self.locked():

            state = self._read()
            current = state["active_version"]

            target = None

            for event in reversed(state["history"]):

                if (
                    event["action"] in {
                        "activated",
                        "rolled_back",
                    }
                    and event["version"] == current
                ):

                    target = event["previous"]
                    break

            if not target or target == current:
                raise ValueError(
                    "No previous model available."
                )

            if (
                state["models"][target]["status"]
                != "approved"
            ):
                raise ValueError(
                    "Rollback target is not approved."
                )

            state["active_version"] = target

            self._event(
                state,
                "rolled_back",
                previous=current,
                version=target,
            )

            self._write(state)

            return target
