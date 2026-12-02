from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from database import engine, Base
from training_models import (
    TrainingConsent,
    TrainingConsentEvent,
)


def migrate():
    Base.metadata.create_all(
        bind=engine,
        tables=[
            TrainingConsent.__table__,
            TrainingConsentEvent.__table__,
        ],
        checkfirst=True,
    )

    print("Training consent tables ready.")


if __name__ == "__main__":
    migrate()
