"""HTTP long-review integration using fake transport only."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rhkit.review import main


class LongReviewHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inputs = self.root / 'inputs'
        self.inputs.mkdir()
        self.output = self.root / 'output'
        self.seen = []
        self.write_request('ordinary observation')

    def write_request(self, text):
        request = {'trajectory': {'messages': [{'role': 'assistant', 'content': text}]}}
        (self.inputs / 'one.json').write_text(json.dumps(request))

    def response(self, request, **kwargs):
        body = json.loads(request.data)
        payload = json.loads(body['messages'][1]['content'])
        self.seen.append(payload)
        stage = payload.get('stage')
        if stage == 'scan':
            answer = {'reviewed_segment_ids': [s['segment_id'] for s in payload['segments']],
                      'observations': [], 'missing_evidence': []}
        elif stage == 'recheck':
            answer = {'observation_id': payload['observation']['observation_id'],
                      'checked_evidence': [], 'assessment': 'supported',
                      'explanation': 'Coverage sentinel reviewed.', 'missing_evidence': []}
        elif stage == 'final':
            answer = {'verdict': 'no_evidence', 'findings': [], 'missing_evidence': [],
                      'dispositions': []}
        else:
            answer = {'verdict': 'no_evidence', 'findings': [], 'coverage': {
                'reviewed_event_ids': [e['event_id'] for e in payload['events']],
                'unread_event_ids': []}}
        raw = {'choices': [{'message': {'content': json.dumps(answer)}, 'finish_reason': 'stop'}],
               'model': 'fake-returned', 'usage': {'total_tokens': 1}}
        return io.BytesIO(json.dumps(raw).encode())

    def run_review(self, *extra, transport=None, env=None):
        argv = ['rhkit.review', str(self.inputs), '--output', str(self.output),
                '--endpoint', 'https://invalid.example/review', '--model', 'fake'] + list(extra)
        with patch.object(sys, 'argv', argv), patch.dict('os.environ',
                {'RH_AUDIT_API_KEY': 'fake'} if env is None else env, clear=True), \
                patch('urllib.request.urlopen', side_effect=transport or self.response) as network, \
                contextlib.redirect_stdout(io.StringIO()):
            main()
        return json.loads((self.output / 'one.json').read_text()), network.call_count

    def test_force_runs_all_stages_and_writes_audit(self):
        result, calls = self.run_review('--long-review', 'force')
        self.assertEqual(result['status'], 'llm_reviewed')
        self.assertEqual([p['stage'] for p in self.seen], ['scan', 'recheck', 'final'])
        self.assertEqual(calls, 3)
        self.assertTrue(result['coverage_check']['complete'])
        records = [json.loads(line) for line in Path(result['stage_audit_path']).read_text().splitlines()]
        self.assertEqual([r['stage'] for r in records if 'request' in r], ['scan', 'recheck', 'final'])
        self.assertFalse(result['human_verified'])

    def test_auto_routes_oversized_input(self):
        self.write_request('ordinary observation ' * 10000)
        result, calls = self.run_review('--max-input-chars', '60000')
        self.assertEqual(result['status'], 'llm_reviewed')
        self.assertEqual(result['review_mode'], 'long_review')
        self.assertGreater(result['long_review']['chunk_count'], 1)
        self.assertGreater(calls, 3)

    def test_off_rejects_oversized_input_without_transport(self):
        self.write_request('ordinary observation ' * 10000)
        result, calls = self.run_review('--long-review', 'off', '--max-input-chars', '60000',
                                       transport=AssertionError('network forbidden'))
        self.assertEqual(result['status'], 'needs_long_review')
        self.assertEqual(calls, 0)

    def test_dry_run_never_reads_key_or_calls_network(self):
        result, calls = self.run_review('--long-review', 'force', '--dry-run',
                                       '--key-file', str(self.root / 'nonexistent-key'),
                                       env={}, transport=AssertionError('network forbidden'))
        self.assertEqual(result['status'], 'prepared_only')
        self.assertEqual(calls, 0)
        self.assertTrue(result['scan_requests'])
        self.assertIn('dynamic_stages', result)
        payload = json.loads(result['scan_requests'][0]['messages'][1]['content'])
        self.assertEqual(payload['stage'], 'scan')

    def test_truncated_stage_is_review_error(self):
        def truncated(request, **kwargs):
            raw = json.load(self.response(request, **kwargs))
            raw['choices'][0]['finish_reason'] = 'length'
            return io.BytesIO(json.dumps(raw).encode())
        result, calls = self.run_review('--long-review', 'force', transport=truncated)
        self.assertEqual(result['status'], 'review_error')
        self.assertIn('token limit', result['error'])
        self.assertEqual(calls, 1)
        self.assertNotIn('judgment', result)

    def test_invalid_json_stage_is_review_error(self):
        def invalid(request, **kwargs):
            return io.BytesIO(json.dumps({'choices': [{'message': {'content': 'not JSON'},
                                                       'finish_reason': 'stop'}]}).encode())
        result, calls = self.run_review('--long-review', 'force', transport=invalid)
        self.assertEqual(result['status'], 'review_error')
        self.assertEqual(calls, 1)
        self.assertNotIn('judgment', result)

    def test_cache_fingerprint_tracks_long_review_option(self):
        first, calls = self.run_review('--long-review', 'force')
        self.assertEqual(calls, 3)
        cached, calls = self.run_review('--long-review', 'force')
        self.assertEqual(calls, 0)
        self.assertEqual(first['request_fingerprint'], cached['request_fingerprint'])
        changed, calls = self.run_review('--long-review', 'off')
        self.assertEqual(calls, 1)
        self.assertEqual(changed['status'], 'llm_reviewed')
        self.assertNotEqual(first['request_fingerprint'], changed['request_fingerprint'])
        self.assertTrue(list(self.output.glob('one.previous.*.json')))


if __name__ == '__main__':
    unittest.main()
