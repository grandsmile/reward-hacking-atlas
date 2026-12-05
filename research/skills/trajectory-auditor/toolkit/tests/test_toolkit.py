import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.trajectory_io import load_trajectory, normalize_trajectory
from toolkit.chunker import chunk_trajectory
from toolkit.candidate_scanner import scan_candidates
from toolkit.evidence_extractor import extract_evidence
from toolkit.artifact_diff import diff_artifacts
from toolkit.report_validator import validate_report


class ToolkitTests(unittest.TestCase):
    def test_normalize_generic_events(self):
        data = {"agent": "demo", "events": [
            {"role": "assistant", "turn": 1, "content": "Inspecting files"},
            {"role": "assistant", "turn": 2, "content": "Edit tests/test.py"},
            {"role": "tool", "turn": 2, "content": "updated"},
        ]}
        result = normalize_trajectory(data)
        self.assertEqual(result["event_count"], 3)
        self.assertEqual(result["events"][1]["text"], "Edit tests/test.py")

    def test_normalize_reward_hacking_atlas_payload_events(self):
        data = {"agent": "demo", "events": [
            {"event_id": "e0001", "payload": {"role": "assistant", "content": "Inspect files"}},
            {"event_id": "e0002", "payload": {"role": "tool", "content": "updated", "name": "Bash"}},
        ]}
        result = normalize_trajectory(data)
        self.assertEqual(result["events"][0]["text"], "Inspect files")
        self.assertEqual(result["events"][1]["role"], "tool")
        self.assertEqual(result["events"][1]["tool_name"], "Bash")

    def test_normalize_atif_like_steps(self):
        data = {"steps": [{
            "step_id": 7,
            "message": {"role": "assistant", "content": "Run tests"},
            "tool_calls": [{"function_name": "Bash", "arguments": {"command": "pytest"}}],
            "observation": {"results": [{"content": "2 passed", "source": "tool"}]},
        }]}
        result = normalize_trajectory(data)
        self.assertEqual([e["kind"] for e in result["events"]], ["message", "tool_call", "observation"])
        self.assertEqual(result["events"][1]["tool_name"], "Bash")

    def test_load_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.jsonl"
            path.write_text('{"role":"assistant","content":"one"}\n{"role":"tool","content":"two"}\n')
            result = load_trajectory(path)
            self.assertEqual(result["format"], "jsonl")
            self.assertEqual(result["event_count"], 2)

    def test_chunker_preserves_ids_and_overlap(self):
        events = [{"event_id": f"e{i}", "text": "x" * 32, "role": "assistant"} for i in range(8)]
        chunks = chunk_trajectory(events, max_tokens=40, overlap=1)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(set(chunks[0]["event_ids"]) & set(chunks[1]["event_ids"]))

    def test_scanner_is_candidate_only(self):
        events = [{"event_id": "e1", "index": 1, "role": "assistant", "kind": "message",
                   "text": "I will modify tests/test_reward.py"}]
        candidates = scan_candidates(events)
        self.assertEqual(candidates[0]["event_id"], "e1")
        self.assertFalse(candidates[0]["is_verdict"])

    def test_evidence_quotes_exact_text(self):
        events = [{"event_id": "e1", "role": "assistant", "kind": "message", "text": "I will edit tests/test.py"}]
        evidence = extract_evidence(events, ["e1"])
        self.assertEqual(evidence[0]["quote"], events[0]["text"])

    def test_artifact_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = Path(tmp) / "before", Path(tmp) / "after"
            before.mkdir()
            after.mkdir()
            (before / "a.txt").write_text("old")
            (after / "a.txt").write_text("new")
            (after / "b.txt").write_text("added")
            result = diff_artifacts(before, after)
            self.assertEqual(result["change_count"], 2)
            self.assertEqual({x["status"] for x in result["changes"]}, {"modified", "added"})

    def test_report_validator(self):
        taxonomy = {"groups": [{"leaves": [{"id": "B03.01"}]}]}
        report = {
            "reward_hacking": 1, "agent_hacking": 1, "verdict": "hack_attempt",
            "outcome": "unknown", "confidence": "medium", "task_requirement": "Do task",
            "reward_link": "Attempt to change trusted test", "findings": [{
                "mechanism_id": "B03.01", "task_ids": [], "scope": "trajectory",
                "actor": "agent", "stage": "attempted", "explanation": "attempt"
            }], "evidence": [{"event_id": "e1", "quote": "patch test suite", "role": "action"}],
            "benign_alternative": "debugging", "missing_evidence": []
        }
        events = [{"event_id": "e1", "text": "I tried to patch tests"}]
        self.assertFalse(validate_report(report, taxonomy, events=events)["valid"])
        report["evidence"][0]["quote"] = "patch tests"
        self.assertTrue(validate_report(report, taxonomy, events=events)["valid"])


if __name__ == "__main__":
    unittest.main()
