import unittest

from speech_policy import prepare_spoken_text


class SpeechPolicyTests(unittest.TestCase):

    def test_http(self):
        self.assertEqual(
            prepare_spoken_text("Explain HTTP."),
            "Explain H T T P.",
        )

    def test_https(self):
        self.assertEqual(
            prepare_spoken_text("Explain HTTPS."),
            "Explain H T T P S.",
        )

    def test_rest_api(self):
        self.assertEqual(
            prepare_spoken_text("Explain REST APIs."),
            "Explain rest A P I's.",
        )

    def test_postgresql(self):
        self.assertEqual(
            prepare_spoken_text("Explain PostgreSQL."),
            "Explain Postgres Q L.",
        )

    def test_sql(self):
        self.assertEqual(
            prepare_spoken_text("Explain SQL."),
            "Explain S Q L.",
        )

    def test_topic_label(self):
        self.assertEqual(
            prepare_spoken_text(
                "[Python] Explain encapsulation."
            ),
            "Explain encapsulation.",
        )

    def test_markdown(self):
        self.assertEqual(
            prepare_spoken_text("Explain **SQL**."),
            "Explain S Q L.",
        )

    def test_inline_code(self):
        self.assertEqual(
            prepare_spoken_text("Explain `JWT`."),
            "Explain J W T.",
        )

    def test_word_boundary(self):
        self.assertEqual(
            prepare_spoken_text("RESTful architecture"),
            "RESTful architecture",
        )

    def test_cpp(self):
        self.assertEqual(
            prepare_spoken_text("Compare C++ and C#."),
            "Compare C plus plus and C sharp.",
        )

    def test_whitespace(self):
        self.assertEqual(
            prepare_spoken_text("Explain   Python.\n"),
            "Explain Python.",
        )

    def test_normal_question(self):
        question = "What is encapsulation?"

        self.assertEqual(
            prepare_spoken_text(question),
            question,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
