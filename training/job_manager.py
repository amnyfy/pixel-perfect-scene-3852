import fcntl
import hashlib
import json
import os
import re
import tempfile
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


TRANSITIONS = {
    "queued": {"validating", "cancelled"},
    "validating": {"ready", "failed", "interrupted"},
    "ready": {"running", "cancelled", "failed"},
    "running": {
        "trained",
        "failed",
        "interrupted",
    },
    "trained": {"evaluating", "failed"},
    "evaluating": {
        "awaiting_review",
        "rejected",
        "failed",
        "interrupted",
    },
    "awaiting_review": set(),
    "rejected": set(),
    "failed": set(),
    "cancelled": set(),
    "interrupted": set(),
}

ACTIVE_STATES = {
    "validating",
    "running",
    "evaluating",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def file_digest(path):

    digest = hashlib.sha256()

    with Path(path).open("rb") as handle:

        for chunk in iter(
            lambda: handle.read(65536), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


class JobManager:

    def __init__(self, root):

        self.root = Path(root).resolve()

        self.root.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.state_lock = self.root / ".state.lock"
        self.worker_lock = self.root / ".worker.lock"

    @contextmanager
    def lock(self, path, blocking=True):

        with path.open("a") as handle:

            flags = fcntl.LOCK_EX

            if not blocking:
                flags |= fcntl.LOCK_NB

            try:
                fcntl.flock(handle.fileno(), flags)

            except BlockingIOError:
                raise RuntimeError(
                    "Another training worker is active."
                ) from None

            try:
                yield
            finally:
                fcntl.flock(
                    handle.fileno(),
                    fcntl.LOCK_UN,
                )

    def execution_lock(self):
        return self.lock(
            self.worker_lock,
            blocking=False,
        )

    def job_path(self, job_id):

        if not isinstance(job_id, str):
            raise ValueError("Invalid job ID.")

        if not re.fullmatch(
            r"[a-f0-9]{32}", job_id
        ):
            raise ValueError("Invalid job ID.")

        return self.root / f"{job_id}.json"

    def _read(self, job_id):

        job = json.loads(
            self.job_path(job_id).read_text()
        )

        if job["id"] != job_id:
            raise ValueError("Job identity mismatch.")

        if job["status"] not in TRANSITIONS:
            raise ValueError("Invalid job status.")

        return job

    def _write(self, job):

        destination = self.job_path(job["id"])

        temporary = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                dir=self.root,
                delete=False,
                encoding="utf-8",
            ) as handle:

                temporary = Path(handle.name)

                json.dump(
                    job,
                    handle,
                    indent=2,
                    allow_nan=False,
                )

                handle.flush()
                os.fsync(handle.fileno())

            os.replace(temporary, destination)

        finally:

            if (
                temporary is not None
                and temporary.exists()
            ):
                temporary.unlink()

    def create(self, config, train, validation):

        inputs = {}

        for name, value in {
            "config": config,
            "train": train,
            "validation": validation,
        }.items():

            path = Path(value).resolve(strict=True)

            if not path.is_file():
                raise ValueError("Input must be a file.")

            if path.stat().st_size > 20 * 1024 * 1024:
                raise ValueError("Input file too large.")

            inputs[name] = {
                "path": str(path),
                "sha256": file_digest(path),
            }

        if (
            inputs["train"]["sha256"]
            == inputs["validation"]["sha256"]
        ):
            raise ValueError(
                "Training and validation inputs match."
            )

        job_id = uuid.uuid4().hex

        job = {
            "id": job_id,
            "status": "queued",
            "task": "question_generation",
            "inputs": inputs,
            "created_at": now(),
            "updated_at": now(),
            "deployment_approved": False,
            "history": [
                {
                    "status": "queued",
                    "timestamp": now(),
                }
            ],
        }

        with self.lock(self.state_lock):
            self._write(job)

        return job

    def get(self, job_id):

        with self.lock(self.state_lock):
            return self._read(job_id)

    def transition(
        self,
        job_id,
        target,
        reason=None,
    ):

        with self.lock(self.state_lock):

            job = self._read(job_id)

            current = job["status"]

            if target not in TRANSITIONS[current]:
                raise ValueError(
                    f"Invalid transition: "
                    f"{current} -> {target}"
                )

            job["status"] = target
            job["updated_at"] = now()

            event = {
                "status": target,
                "timestamp": now(),
            }

            if reason is not None:
                event["reason"] = str(reason)[:200]

            job["history"].append(event)

            self._write(job)

            return job

    def verify_inputs(self, job_id):

        job = self.get(job_id)

        for item in job["inputs"].values():

            path = Path(item["path"])

            if not path.is_file():
                raise ValueError("Job input missing.")

            if file_digest(path) != item["sha256"]:
                raise ValueError(
                    "Job input integrity mismatch."
                )

        return True

    def recover_interrupted(self):

        recovered = []

        with self.execution_lock():

            for path in sorted(
                self.root.glob("*.json")
            ):

                job = self.get(path.stem)

                if job["status"] in ACTIVE_STATES:

                    self.transition(
                        job["id"],
                        "interrupted",
                        reason="Worker no longer active.",
                    )

                    recovered.append(job["id"])

        return recovered
