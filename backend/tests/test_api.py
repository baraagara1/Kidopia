import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.services.stgcn import ModelUnavailable

class MissionTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.feedback_patch = patch("app.main.feedback",return_value=("Great effort!","fallback"))
        self.feedback_patch.start()
        self.addCleanup(self.feedback_patch.stop)

    def start(self,mode="demo"):
        r=self.client.post("/api/sessions",json={"mission_id":"kangaroo","mode":mode})
        self.assertEqual(r.status_code,200)
        return r.json()["session_id"]

    def demo(self,sid,action):
        return self.client.post(f"/api/sessions/{sid}/demo",json={"action":action})

    def test_demo_mission_no_counting(self):
        sid=self.start()
        self.assertEqual(self.demo(sid,"clapping").json()["step_index"],0)
        self.assertEqual(self.demo(sid,"uncertain").json()["status"],"uncertain")
        self.assertEqual(self.demo(sid,"jumping").json()["step_index"],1)
        self.assertEqual(self.demo(sid,"jumping").json()["step_index"],1)
        self.assertEqual(self.demo(sid,"squatting").json()["step_index"],2)
        last=self.demo(sid,"clapping").json()
        self.assertTrue(last["complete"])
        self.assertTrue(last["fact"])
        self.assertEqual(last["prediction_source"],"simulated")
        self.assertEqual(self.demo(sid,"clapping").status_code,409)

    def test_no_demo_bypass(self):
        sid=self.start("model")
        self.assertEqual(self.demo(sid,"jumping").status_code,409)
    def test_model_not_ready(self):
        sid=self.start("model")
        with patch("app.main.stgcn.predict_video",side_effect=ModelUnavailable("not configured")):
            r=self.client.post(f"/api/sessions/{sid}/attempt",files={"clip":("x.webm",b"test","video/webm")})
            self.assertEqual(r.status_code,503)
    def test_mocked_real_adapter(self):
        sid=self.start("model")
        with patch("app.main.stgcn.predict_video",return_value=("jumping",0.95)):
            r=self.client.post(f"/api/sessions/{sid}/attempt",files={"clip":("x.webm",b"test","video/webm")})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["prediction_source"],"stgcn")
            self.assertEqual(r.json()["step_index"],1)
    def test_missions_and_static(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/motion-quest.html").status_code,200)
        self.assertNotIn("fact",self.client.get("/api/missions").json()[0])

if __name__=="__main__": unittest.main()
