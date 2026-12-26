"""Seek & Learn + Creature Lab API tests. The AI models are replaced by mocks (fast, no GPU, no Ollama)."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class SeekLearnTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_lessons(self):
        r = self.client.get("/api/seek-learn/lessons")
        self.assertEqual(r.status_code, 200)
        self.assertGreater(len(r.json()), 5)
        r = self.client.get("/api/seek-learn/lessons/float")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("conds", r.json()["missions"][0])   # the answers stay on the server

    @patch("app.seek_learn.seek_judge.check", return_value=(True, "A wooden spoon floats."))
    def test_judge_correct(self, _):
        r = self.client.post("/api/seek-learn/judge", json={"lesson": "float", "mission": 0, "label": "spoon", "material": "wood"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "correct")

    @patch("app.seek_learn.seek_judge.hint", return_value="Think about air inside.")
    @patch("app.seek_learn.seek_judge.check", return_value=(False, "A stone sinks."))
    def test_judge_wrong_gives_hint(self, *_):
        r = self.client.post("/api/seek-learn/judge", json={"lesson": "float", "mission": 0, "label": "rock", "material": "stone"})
        self.assertEqual(r.json()["status"], "wrong")
        self.assertEqual(r.json()["hint"], "Think about air inside.")
        self.assertEqual(len(r.json()["tried"]), 1)

    def test_unknown_lesson(self):
        self.assertEqual(self.client.get("/api/seek-learn/lessons/nope").status_code, 404)

    def test_bad_photo_type(self):
        r = self.client.post("/api/seek-learn/analyze", files={"photo": ("a.txt", b"hello", "text/plain")})
        self.assertEqual(r.status_code, 415)


class CreatureLabTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_start(self):
        r = self.client.post("/api/creature-lab/start", json={"habitat": "desert"})
        self.assertEqual(r.json()["habitat"], "desert")
        self.assertEqual(len(r.json()["parts"]), 4)

    @patch("app.creature_lab.teacher.judge", return_value={"helps": True, "explanation": "Wide feet do not sink in sand.", "drawing": "wide camel feet"})
    @patch("app.creature_lab.teacher.understand", return_value=("camel", "Tunisian Arabic"))
    def test_answer_correct(self, *_):
        r = self.client.post("/api/creature-lab/answer", json={"habitat": "desert", "part": "feet", "answer": "jmal"})
        self.assertEqual(r.json()["status"], "correct")
        self.assertEqual(r.json()["choice"]["animal"], "camel")

    @patch("app.creature_lab.teacher.solution", return_value={"animal": "camel", "explanation": "Wide feet.", "drawing": "wide camel feet"})
    @patch("app.creature_lab.teacher.judge", return_value={"helps": False, "explanation": "Fins cannot walk on sand."})
    @patch("app.creature_lab.teacher.understand", return_value=("fish", "English"))
    def test_solution_after_three_tries(self, *_):
        r = self.client.post("/api/creature-lab/answer",
                             json={"habitat": "desert", "part": "feet", "answer": "fish", "tried": ["penguin", "seal"]})
        self.assertEqual(r.json()["status"], "wrong")
        self.assertEqual(r.json()["solution"]["animal"], "camel")


if __name__ == "__main__":
    unittest.main()
