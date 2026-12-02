from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from database import engine, Base
from dataset_models import TrainingExample


if __name__ == "__main__":
    Base.metadata.create_all(
        bind=engine,
        tables=[TrainingExample.__table__],
        checkfirst=True,
    )

    print("Training example table ready.")
