"""Run from the MindForge root with the completion suite's guarded scratch URL."""
import unittest
from unittest.mock import patch

from app.services.diagnostic_engine import DiagnosticEngine
from app.services.presentation_rollout import _STAGES
from tests.integration import test_task_completion_postgres_real as fixture
from tests.integration.test_gate2_quiz_presentation_postgres_real import S0_POSTGRES


@unittest.skipUnless(fixture.SCRATCH_URL, "requires dedicated completion scratch DB")
class DiagnosticAtomicity(unittest.TestCase):
    def exercise(self, version, fault):
        t = fixture.TestCompletionPipelinePostgresReal("test_zero_xp_authoritative_completion")
        self.addCleanup(t.doCleanups)
        t.setUp()
        db = t.db
        if version:
            self.enterContext(patch("app.api.v1.diagnostic.settings.RELEASE_ID", "p0-frozen"))
            # Only the route capability is simulated. Real frozen presentations,
            # scoring, locks and evidence use the isolated PostgreSQL schema.
            db.get_connection()._conn._conn.execute(S0_POSTGRES.read_text())
            self.enterContext(patch("app.api.v1.diagnostic.presentation_rollout_capabilities",
                                    return_value=_STAGES["r2"]))
        for i in range(2):
            topic = t.tid if not i else t.content_svc.create_topic(
                t.course_id, "Another", "another-" + t.run_id, level=2)["id"]
            t.content_svc.create_question(
                topic, "mcq", stem={"text": "Choose alpha"},
                options=[{"label": label, "text": text} for label, text in
                         zip("ABC", ("alpha", "beta", "gamma"))],
                answer={"value": "A", "accepted": ["A"]},
                explanation={"text": "alpha is canonical"})
        client = t.app.test_client()
        headers = {"Authorization": "Bearer " + t.stok}
        start = client.post("/api/v1/diagnostics", headers=headers,
                            json={"course_id": t.course_id, "max_questions": 10})
        self.assertEqual(start.status_code, 200, start.json)
        sid = start.json["data"]["session_id"]
        question = start.json["data"]["current_question"]
        answer = next(o["label"] for o in question["data"]["options"]
                      if o["text"] == "alpha") if version else "A"

        def send():
            return client.post(f"/api/v1/diagnostics/{sid}/submit", headers=headers,
                               json={"question_id": question["question_id"],
                                     "answer": answer, "time_sec": 50})

        def state():
            tables = ("diagnostic_responses", "topic_confidence", "diagnostic_coverage")
            counts = tuple(db.fetchone(f"SELECT count(*) AS n FROM {table}")["n"]
                           for table in tables)
            session = db.fetchone("SELECT status, questions_asked, questions_answered, "
                                  "correct_count FROM diagnostic_sessions WHERE id=?", (sid,))
            return counts, dict(session), db.fetchall(
                "SELECT plus_minus_balance,positive_evidence,negative_evidence FROM topic_confidence")

        initial = state()
        if fault:
            original = DiagnosticEngine.update_topic_confidence
            observed = []

            def fail(engine, *args, **kwargs):
                if fault == "middle":
                    original(engine, *args, **kwargs)
                observed.append(engine.db.fetchone(
                    "SELECT count(*) AS n FROM topic_confidence")["n"])
                raise RuntimeError("injected diagnostic failure")

            method = "process_response" if fault == "entry" else "update_topic_confidence"
            with patch.object(DiagnosticEngine, method, fail):
                self.assertEqual(send().status_code, 500)
            self.assertEqual(observed, [int(fault == "middle")])
            self.assertEqual(state(), initial)
        result = send()
        self.assertEqual(result.status_code, 200, result.json)
        saved = state()
        self.assertEqual(saved[0], (1, 1, 1))
        self.assertEqual(saved[1]["status"], "active")
        self.assertEqual(saved[1]["correct_count"], 1)
        self.assertEqual(saved[2][0]["positive_evidence"], 1)
        if version:
            self.assertTrue(db.fetchone("SELECT presentation_id FROM diagnostic_responses")["presentation_id"])
        duplicate = send()
        self.assertEqual(duplicate.status_code, 409, duplicate.json)
        self.assertEqual(duplicate.json["error"]["code"], "duplicate_diagnostic_submission")
        self.assertEqual(state(), saved)

    def test_legacy_replay(self):
        self.exercise(0, None)

    def test_legacy_entry(self):
        self.exercise(0, "entry")

    def test_legacy_middle(self):
        self.exercise(0, "middle")

    def test_frozen_replay(self):
        self.exercise(1, None)

    def test_frozen_entry(self):
        self.exercise(1, "entry")

    def test_frozen_middle(self):
        self.exercise(1, "middle")


if __name__ == "__main__":
    unittest.main()
