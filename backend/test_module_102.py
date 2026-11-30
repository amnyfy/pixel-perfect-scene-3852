import ast
import unittest
from pathlib import Path

from competency_policy import (
    canonical_skill,
    normalize_skills,
    remaining_competencies,
    select_technical_skills,
    resolve_competency,
    mentions_competency,
)

from adaptive_policy import is_unknown_answer
from question_quality import valid_question
from interview_policy import get_question_category


class IntelligenceTests(unittest.TestCase):

    def test_python_alias(self):
        self.assertEqual(
            canonical_skill("Python Programming"),
            "python"
        )

    def test_postgresql_alias(self):
        self.assertEqual(
            canonical_skill("Postgres"),
            "postgresql"
        )

    def test_duplicate_competencies(self):
        self.assertEqual(
            normalize_skills([
                "Python",
                "Python Programming",
                "Postgres",
                "PostgreSQL",
            ]),
            ["Python", "PostgreSQL"]
        )

    def test_unknown_skill_preserved(self):
        self.assertEqual(
            normalize_skills(["Financial modelling"]),
            ["Financial modelling"]
        )

    def test_skill_limit(self):
        self.assertEqual(
            len(normalize_skills([
                f"Skill {i}" for i in range(20)
            ])),
            12
        )

    def test_remaining_skills(self):
        self.assertEqual(
            remaining_competencies(
                ["Python", "PostgreSQL", "Git"],
                ["Postgres"]
            ),
            ["Python", "Git"]
        )

    def test_soft_skill_filter(self):
        self.assertEqual(
            select_technical_skills([
                "Python",
                "Communication skills",
                "Teamwork"
            ]),
            ["Python"]
        )

    def test_resolve_competency(self):
        self.assertEqual(
            resolve_competency(
                "Postgres",
                ["Python", "PostgreSQL"]
            ),
            "PostgreSQL"
        )

    def test_relevance_alias(self):
        self.assertTrue(
            mentions_competency(
                "How would you configure a Postgres index?",
                "PostgreSQL"
            )
        )

    def test_unrelated_skill(self):
        self.assertFalse(
            mentions_competency(
                "How do you manage React state?",
                "Python"
            )
        )

    def test_word_boundary(self):
        self.assertFalse(
            mentions_competency(
                "How would you use a JavaScript framework?",
                "Java"
            )
        )

    def test_unanswered_variations(self):
        for answer in [
            "I don't know.",
            "I don’t know.",
            "Skip this question",
            "Next question",
            "No answer",
        ]:
            with self.subTest(answer=answer):
                self.assertTrue(
                    is_unknown_answer(answer)
                )

    def test_valid_technical_question(self):
        self.assertTrue(
            valid_question(
                "How would you handle exceptions in Python?"
            )
        )

    def test_valid_behavioral_question(self):
        self.assertTrue(
            valid_question(
                "Describe a situation where you resolved a conflict."
            )
        )

    def test_invalid_statement(self):
        self.assertFalse(
            valid_question(
                "Python is a popular programming language."
            )
        )

    def test_answer_leakage(self):
        self.assertFalse(
            valid_question(
                "What is SQL? Answer: Structured Query Language."
            )
        )

    def test_multiple_questions(self):
        self.assertFalse(
            valid_question(
                "What is SQL? What is Python?"
            )
        )

    def test_mixed_sequence(self):
        self.assertEqual(
            [
                get_question_category("Mixed", i)
                for i in range(5)
            ],
            [
                "Technical",
                "Technical",
                "Behavioral",
                "Technical",
                "HR"
            ]
        )

    def test_hr_sequence(self):
        self.assertEqual(
            [
                get_question_category("HR", i)
                for i in range(5)
            ],
            ["HR"] * 5
        )

    def test_session_type_propagation(self):
        path = Path(__file__).with_name(
            "interview_sessions.py"
        )

        tree = ast.parse(path.read_text())

        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "AISession"
        ]

        self.assertEqual(len(calls), 3)

        for call in calls:
            self.assertIn(
                "interview_type",
                {kw.arg for kw in call.keywords}
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
