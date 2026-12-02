import json
import tempfile
import unittest

from pathlib import Path

from training.dataset_validation import (
    validate_row,
    load_dataset,
    validate_split,
)


def example(**changes):

    row = {
        "task": "question_generation",
        "instruction": (
            "Generate an intermediate technical "
            "question about Python dictionaries."
        ),
        "output": (
            "How does a Python dictionary store "
            "and retrieve values?"
        ),
        "category": "Technical",
        "difficulty": "Intermediate",
        "source": "curated_reference",
        "review_status": "verified",
        "group_id": "python-dictionaries",
    }

    row.update(changes)

    return row


class DatasetValidationTests(unittest.TestCase):

    def test_valid_reference(self):
        self.assertEqual(
            validate_row(example()),
            example(),
        )

    def test_candidate_source_rejected(self):
        with self.assertRaises(ValueError):
            validate_row(example(
                source="candidate_answer"
            ))

    def test_unverified_reference(self):
        with self.assertRaises(ValueError):
            validate_row(example(
                review_status="pending"
            ))

    def test_invalid_task(self):
        with self.assertRaises(ValueError):
            validate_row(example(task="assessment"))

    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            validate_row(example(category="Unknown"))

    def test_invalid_difficulty(self):
        with self.assertRaises(ValueError):
            validate_row(example(difficulty="Expert"))

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValueError):
            validate_row(example(user_id="synthetic"))

    def test_missing_field(self):
        row = example()
        del row["group_id"]

        with self.assertRaises(ValueError):
            validate_row(row)

    def test_non_string_field(self):
        with self.assertRaises(ValueError):
            validate_row(example(output=100))

    def test_non_question_output(self):
        with self.assertRaises(ValueError):
            validate_row(example(
                output="This is not a question."
            ))

    def test_control_character(self):
        with self.assertRaises(ValueError):
            validate_row(example(
                output="What is\x00 a dictionary?"
            ))

    def test_oversized_output(self):
        with self.assertRaises(ValueError):
            validate_row(example(output="x" * 401))

    def test_group_leakage(self):
        with self.assertRaises(ValueError):
            validate_split(
                [example()],
                [example(output="Explain Python mappings?")],
            )

    def test_question_leakage(self):
        with self.assertRaises(ValueError):
            validate_split(
                [example()],
                [example(group_id="different-group")],
            )

    def test_valid_split(self):
        self.assertTrue(validate_split(
            [example()],
            [example(
                group_id="python-lists",
                output="How do Python lists support mutation?",
            )],
        ))

    def test_duplicate_file_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.jsonl"

            line = json.dumps(example())

            path.write_text(line + "\n" + line + "\n")

            with self.assertRaises(ValueError):
                load_dataset(path)

    def test_empty_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.jsonl"

            path.write_text("")

            with self.assertRaises(ValueError):
                load_dataset(path)

    def test_valid_dataset_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dataset.jsonl"

            path.write_text(
                json.dumps(example()) + "\n"
            )

            self.assertEqual(
                len(load_dataset(path)),
                1,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
