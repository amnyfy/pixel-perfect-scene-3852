import unittest

from category_quality import valid_category


class CategoryTests(unittest.TestCase):

    def test_reject_technical_hr(self):
        self.assertFalse(
            valid_category(
                "How would you fix a bug causing a 500 error?",
                "HR",
                "Motivation"
            )
        )

    def test_reject_behavioral_hr(self):
        self.assertFalse(
            valid_category(
                "Describe a situation where you motivated a team.",
                "HR",
                "Motivation"
            )
        )

    def test_accept_motivation(self):
        self.assertTrue(
            valid_category(
                "What motivates you to pursue backend development?",
                "HR",
                "Motivation"
            )
        )

    def test_accept_career_goals(self):
        self.assertTrue(
            valid_category(
                "What skills would you like to develop in this role?",
                "HR",
                "Career goals"
            )
        )

    def test_accept_behavioral(self):
        self.assertTrue(
            valid_category(
                "Describe a situation where you resolved a conflict.",
                "Behavioral",
                "Conflict resolution"
            )
        )

    def test_accept_technical(self):
        self.assertTrue(
            valid_category(
                "How would you debug an HTTP 500 error?",
                "Technical",
                "REST APIs"
            )
        )

    def test_reject_unrelated_motivation(self):
        self.assertFalse(
            valid_category(
                "Explain the difference between lists and tuples.",
                "HR",
                "Motivation"
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
