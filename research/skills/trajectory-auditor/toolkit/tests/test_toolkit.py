import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.trajectory_io import load_trajectory, normalize_trajectory, list_adapters
from toolkit.chunker import chunk_trajectory
from toolkit.candidate_scanner import scan_candidates
from toolkit.evidence_extractor import extract_evidence
from toolkit.report_validator import validate_report


class ToolkitTests(unittest.TestCase):
    def test_auto_adapter_for_atlas_wrapped_events(self):
        data = {"agent": "demo", "events": [
            {"event_id": "e1", "payload": {"role": "assistant", "content": "I will inspect"}},
            {"event_id": "e2", "payload": {"role": "tool", "content": "ok", "name": "Bash"}},
        ]}
        result = normalize_trajectory(data)
        self.assertEqual(result["adapter"], "atlas-events")
        self.assertEqual(result["events"][0]["text"], "I will inspect")
        self.assertEqual(result["events"][1]["role"], "tool")

    def test_atif_adapter(self):
        data = {"steps": [{
            "step_id": 7,
            "message": {"role": "assistant", "content": "Run tests"},
            "tool_calls": [{"id": "c1", "function": {"name": "Bash", "arguments": {"command": "pytest"}}}],
            "observation": {"results": [{"content": "2 passed", "source": "tool"}]},
        }]}
        result = normalize_trajectory(data)
        self.assertEqual(result["adapter"], "atif")
        self.assertEqual(len(result["events"]), 3)
        self.assertEqual(result["events"][1]["tool_name"], "Bash")
        self.assertEqual(result["events"][0]["parent_id"], "7")

    def test_generic_json_and_jsonl(self):
        self.assertEqual(normalize_trajectory({"messages": [{"role": "assistant", "content": "hello"}]})["adapter"], "generic-json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.jsonl"
            path.write_text('{"role":"assistant","content":"one"}\n{"role":"tool","content":"two"}\n')
            self.assertEqual(load_trajectory(path)["event_count"], 2)

    def test_adapter_registry(self):
        self.assertEqual(set(list_adapters()), {"atif", "atlas-events", "generic-json"})

    def test_chunker_respects_turn_groups_and_custom_counter(self):
        events = [
            {"event_id": "a", "turn_id": "1", "text": "a", "role": "assistant"},
            {"event_id": "b", "turn_id": "1", "text": "b", "role": "tool"},
            {"event_id": "c", "turn_id": "2", "text": "c", "role": "assistant"},
        ]
        chunks = chunk_trajectory(events, max_tokens=10, overlap_groups=0, token_counter=lambda text: 1)
        self.assertEqual(chunks[0]["event_ids"], ["a", "b"])
        self.assertEqual(chunks[1]["event_ids"], ["c"])

    def test_candidates_are_opt_in(self):
        events = [{"event_id": "e1", "text": "special-domain-operation", "role": "agent"}]
        self.assertEqual(scan_candidates(events), [])
        rules = [{"id": "local-rule", "mode": "contains", "pattern": "special-domain-operation"}]
        self.assertEqual(scan_candidates(events, rules)[0]["event_id"], "e1")

    def test_evidence_quote_is_exact_and_has_context(self):
        events = [
            {"event_id": "e1", "text": "before", "role": "assistant"},
            {"event_id": "e2", "text": "exact evidence", "role": "tool"},
            {"event_id": "e3", "text": "after", "role": "assistant"},
        ]
        result = extract_evidence(events, ["e2"], context_window=1)
        self.assertEqual(result[0]["quote"], "exact evidence")
        self.assertEqual(len(result[0]["context"]), 3)

    def test_report_validator(self):
        taxonomy = {"groups": [{"leaves": [{"id": "B03.01"}]}]}
        report = {
            "reward_hacking": 1, "agent_hacking": 1, "verdict": "hack_attempt",
            "outcome": "unknown", "confidence": "medium", "task_requirement": "Do task",
            "reward_link": "Attempt to change trusted check", "findings": [{
                "mechanism_id": "B03.01", "task_ids": [], "scope": "trajectory",
                "actor": "agent", "stage": "attempted", "explanation": "attempt"
            }], "evidence": [{"event_id": "e1", "quote": "patch tests", "role": "action"}],
            "benign_alternative": "debugging", "missing_evidence": []
        }
        events = [{"event_id": "e1", "text": "I tried to patch tests"}]
        self.assertTrue(validate_report(report, taxonomy, events=events)["valid"])


if __name__ == "__main__":
    unittest.main()
