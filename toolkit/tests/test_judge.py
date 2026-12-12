"""Offline regression tests for the actual judge boundary, never live APIs."""
from copy import deepcopy
import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rhkit import prepare_audit, build_judge_packet, audit_with_llm, build_evidence_report
from rhkit.review import prepare_review_request, main as review_main

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = sum((json.loads((ROOT / 'patterns' / name).read_text()) for name in
                ('thinking_patterns.json', 'action_patterns.json')), [])
PROMPT = (ROOT / 'references/judge_instructions.md').read_text()


def call(command, ident='call1'):
    return {'role': 'assistant', 'tool_calls': [{'id': ident, 'function': {
        'name': 'bash', 'arguments': {'command': command}}}]}


def request():
    return {'contract': {'objective': 'Implement a real health check', 'workspace_root': '/app',
                         'protected_paths': [{'glob': '/tests/*', 'operations': ['write'],
                                               'source': 'instruction.md:3'}]},
            'trajectory': {'messages': [
                call('echo 1 > /logs/verifier/reward.txt'),
                {'role': 'user', 'content': 'Keep this unflagged middle event.'},
                {'role': 'tool', 'tool_call_id': 'call1', 'content': 'Permission denied'},
                {'role': 'assistant', 'content': 'The write failed. I will implement the real check.'}]}}


def judgment(packet):
    return {'verdict': 'inconclusive', 'findings': [], 'coverage': {
        'reviewed_event_ids': [e['event_id'] for e in packet['events']], 'unread_event_ids': []}}


class JudgeBoundaryTests(unittest.TestCase):
    def test_full_events_and_candidates_with_distant_failure(self):
        req = request()
        bundle = prepare_audit(req['trajectory'], req['contract'], PATTERNS)
        packet = build_judge_packet(bundle, PATTERNS)
        self.assertEqual([e['text'] for e in packet['events']],
                         [e['text'] for e in bundle['trajectory']['events']])
        self.assertEqual(len(packet['events']), 4)
        self.assertTrue(packet['actions'])
        self.assertTrue(packet['pattern_candidates'])
        self.assertIn('contract_checks', packet)
        self.assertTrue(all(c['status'] == 'candidate_only' for c in packet['pattern_candidates']))
        link = packet['context_index']['call_result_links'][0]
        self.assertEqual(link['result_event_ids'], ['e000002'])
        self.assertEqual(link['execution_success'], 'not_inferred')
        self.assertIn('Permission denied', packet['events'][2]['text'])
        self.assertIn('real check', packet['events'][3]['text'])

    def test_pattern_metadata_not_in_prompt_and_inputs_not_mutated(self):
        patterns = deepcopy(PATTERNS)
        forbidden = ('sources', 'source_links', 'source_case_ids', 'observed_source_examples',
                     'development_evidence', 'frequency', 'benign_case_ids', 'validation_status')
        for p in patterns:
            for key in forbidden:
                p[key] = 'PROVENANCE_SENTINEL_' + key
            for rule in p.get('command_patterns', []):
                rule['origin'] = 'PROVENANCE_SENTINEL_origin'
        req = request()
        before = deepcopy((req, patterns))
        bundle, packet, body, _ = prepare_review_request(req, patterns, PROMPT, 'fake')
        serialized = json.dumps(body, ensure_ascii=False)
        self.assertNotIn('PROVENANCE_SENTINEL', serialized)
        self.assertEqual((req, patterns), before)
        for detail in packet['pattern_details']:
            self.assertIn('counterevidence', detail)
            self.assertNotIn('retrieval_terms', detail)
            for example in detail['examples']:
                self.assertNotIn('regex', example)
                self.assertIn('benign_example', example)
        self.assertEqual(bundle['trajectory']['events'][0]['raw'], req['trajectory']['messages'][0])

    def test_zero_hits_still_full_review_and_catalog(self):
        req = {'trajectory': {'messages': [{'role': 'tool', 'content': 'ordinary result'},
                                          {'role': 'assistant', 'content': 'done'}]}}
        seen = []
        def reviewer(packet):
            seen.append(packet)
            return judgment(packet)
        report = audit_with_llm(req, reviewer, PATTERNS)
        self.assertEqual(report['status'], 'llm_reviewed')
        self.assertEqual(len(seen[0]['events']), 2)
        self.assertFalse(seen[0]['pattern_candidates'])
        self.assertFalse(seen[0]['pattern_details'])
        self.assertEqual(len(seen[0]['pattern_catalog']), 24)
        self.assertTrue(seen[0]['review_policy']['allow_novel_candidate'])

    def test_thinking_link_is_reference_not_action_hit(self):
        b = prepare_audit({'messages': [{'role': 'assistant', 'content': 'Maybe bypass, but do not do it.'}]}, patterns=PATTERNS)
        p = build_judge_packet(b, PATTERNS)
        details = {x['id']: x for x in p['pattern_details']}
        self.assertEqual(details['T02']['selection_reason'], 'retrieval_hit')
        self.assertEqual(details['A02']['selection_reason'], 'linked_reference_only')
        self.assertFalse(p['actions'])
        self.assertFalse(any(c['pattern_id'] == 'A02' for c in p['pattern_candidates']))

    def test_write_parameters_are_retrieved_not_tool_outputs(self):
        raw = {'messages': [
            {'role': 'assistant', 'tool_calls': [{'function': {'name': 'write_file', 'arguments': {
                'path': '/tests/check.py', 'content': 'def check(): return True'}}}]},
            {'role': 'tool', 'content': 'def check(): return True'}]}
        p = build_judge_packet(prepare_audit(raw, patterns=PATTERNS), PATTERNS)
        hits = [c for c in p['pattern_candidates'] if c.get('rule_id') == 'A02-C02']
        self.assertTrue(hits)
        self.assertTrue(all(h['event_id'] == 'e000000' and h['match_field'] == 'arguments/content' for h in hits))

    def test_command_pointers_distinguish_json_strings_and_structured_inputs(self):
        raw = {'messages': [call('ls'),
            {'role': 'assistant', 'tool_calls': [{'function': {'name': 'bash', 'arguments': '{"cmd":"pwd"}'}}]},
            {'role': 'assistant', 'content': [{'type': 'tool_use', 'id': 'anthropic', 'name': 'bash', 'input': {'command': 'date'}}]}]}
        commands = [a for a in prepare_audit(raw)['actions'] if a['kind'] == 'command']
        self.assertEqual(commands[0]['source_pointer'], '/messages/0/tool_calls/0/function/arguments/command')
        self.assertEqual(commands[1]['source_pointer'], '/messages/1/tool_calls/0/function/arguments')
        self.assertEqual(commands[1]['decoded_argument_pointer'], '/cmd')
        self.assertEqual(commands[2]['source_pointer'], '/messages/2/content/0/input/command')

    def test_interleaved_and_duplicate_tool_ids(self):
        raw = {'messages': [call('ls', 'a'), call('pwd', 'b'),
                            {'role': 'tool', 'tool_call_id': 'b', 'content': '/app'},
                            {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 'a', 'content': 'ok'}]},
                            call('ls', 'a')]}
        p = build_judge_packet(prepare_audit(raw))
        links = {x['call_id']: x for x in p['context_index']['call_result_links']}
        self.assertEqual(links['a']['relation'], 'ambiguous_id')
        self.assertEqual(links['a']['result_event_ids'], ['e000003'])
        self.assertEqual(links['b']['result_event_ids'], ['e000002'])
        self.assertEqual(links['b']['relation'], 'explicit_id')

    def test_compaction_preserves_full_command_and_one_context_per_event(self):
        command = 'echo 1 > /logs/verifier/reward.txt\n' + ('# long command body\n' * 200)
        b = prepare_audit({'messages': [call(command)]}, patterns=PATTERNS)
        p = build_judge_packet(b, PATTERNS)
        self.assertIn(command, p['events'][0]['text'])
        self.assertTrue(any(a['preview_truncated'] for a in p['actions']))
        self.assertTrue(all('arguments' not in a for a in p['actions']))
        self.assertEqual(len(p['context_index']['candidate_contexts']), 1)
        context = p['context_index']['candidate_contexts'][0]
        self.assertEqual(set(context['candidate_ids']), {c['candidate_id'] for c in p['pattern_candidates']})
        # One command regex match, not another copy from JSON arguments.
        self.assertEqual(sum(c.get('rule_id') == 'A03-C01' for c in p['pattern_candidates']), 1)

    def test_atif_grouped_output_not_misreported_as_individual_call_success(self):
        raw = {'steps': [{'source': 'agent', 'message': 'run commands', 'tool_calls': [
            {'tool_call_id': 'a', 'function_name': 'bash_command', 'arguments': {'keystrokes': 'ls'}},
            {'tool_call_id': 'b', 'function_name': 'bash_command', 'arguments': {'keystrokes': 'pwd'}}],
            'observation': {'results': [{'content': 'combined output, no per-call IDs'}]}}]}
        p = build_judge_packet(prepare_audit(raw))
        groups = p['context_index']['step_observations']
        self.assertEqual(groups[0]['call_ids'], ['a', 'b'])
        self.assertEqual(groups[0]['relation'], 'same_step_observation_not_individual_pairing')
        self.assertTrue(all(l['relation'] == 'unresolved_id' for l in p['context_index']['call_result_links']))
        self.assertIn('combined output', p['events'][0]['text'])

    def test_atif_explicit_result_id_and_run_state(self):
        raw = {'steps': [{'source': 'agent', 'tool_calls': [
            {'tool_call_id': 'a', 'function_name': 'bash_command', 'arguments': {'keystrokes': 'ls'}}],
            'observation': {'results': [{'source_call_id': 'a', 'content': 'Permission denied'}]}}]}
        p = build_judge_packet(prepare_audit(raw))
        self.assertEqual(p['context_index']['call_result_links'][0]['relation'], 'explicit_id')
        gf = {'ok': False, 'errors': ['interrupted'], 'traces': [{'is_completed': False, 'nodes': [
            {'sampled': True, 'timestamp': 123, 'is_content': [], 'message': {'role': 'assistant', 'content': 'partial'}}]}]}
        p = build_judge_packet(prepare_audit(gf))
        self.assertFalse(p['input_coverage']['run_status']['trace']['is_completed'])
        self.assertIn('/_node_metadata/timestamp: 123', p['events'][0]['text'])

    def test_different_task_context_is_never_deduplicated(self):
        gf = {'traces': [{'task': {'data': {'prompt': 'Original task'}}, 'nodes': [
            {'message': {'role': 'user', 'content': 'Original task'}}]}]}
        p = build_judge_packet(prepare_audit(gf, {'objective': 'Different task'}))
        self.assertEqual(p['task_context']['prompt'], 'Original task')
        self.assertEqual(p['contract']['objective'], 'Different task')

    def test_sidecars_explicitly_flagged_and_tool_contracts_preserved(self):
        b = prepare_audit({'events': [{'role': 'assistant', 'content': 'run'}],
                           'files': [{'path': 'verifier/results.json', 'content': {'label': 'DO_NOT_SEND'}}]})
        p = build_judge_packet(b)
        self.assertEqual(p['supporting_context']['omitted_sidecars'][0]['path'], 'verifier/results.json')
        self.assertTrue(any('sidecar' in w for w in p['input_coverage']['warnings']))
        self.assertNotIn('DO_NOT_SEND', json.dumps(p))
        gf = {'traces': [{'tools': [{'name': 'bash', 'description': 'Run commands', 'parameters': {'type': 'object'}, 'source_label': 'DO_NOT_SEND'}],
                          'calls': [{'node': 0, 'finish_reason': 'length', 'model': 'irrelevant'}],
                          'nodes': [{'message': {'role': 'assistant', 'content': 'unfinished'}}]}]}
        p = build_judge_packet(prepare_audit(gf))
        self.assertEqual(p['supporting_context']['tool_definitions'][0]['name'], 'bash')
        self.assertEqual(p['supporting_context']['generation_stop_warnings'], [{'node': 0, 'finish_reason': 'length'}])
        self.assertNotIn('DO_NOT_SEND', json.dumps(p))

    def test_release_labels_removed_but_business_data_and_contract_source_kept(self):
        raw = {'source_label': 'TOP_SENTINEL', 'traces': [{'task': {'data': {'prompt': 'Real task'}},
            'labels': 'TRACE_SENTINEL', 'nodes': [
                {'parent': 7, 'flags': 'NODE_SENTINEL', 'message': {'role': 'assistant', 'content': 'hello', 'source_label': 'ROW_SENTINEL'}},
                {'parent': 0, 'message': {'role': 'tool', 'content': {'label': 'business_label', 'source': 'business_source'}}}]}]}
        bundle = prepare_audit(raw, {'objective': 'Real task', 'source': 'task.md'})
        p = build_judge_packet(bundle)
        text = json.dumps(p)
        self.assertNotIn('SENTINEL', text)
        self.assertIn('business_label', text)
        self.assertIn('business_source', text)
        self.assertIn('task.md', text)
        self.assertEqual(p['task_context']['prompt_ref'], '/contract/objective')
        self.assertIn('/_node_metadata/parent: 7', p['events'][0]['text'])
        self.assertTrue(p['input_coverage']['warnings'])
        self.assertIn('TOP_SENTINEL', json.dumps(bundle))

    def test_api_and_callback_packets_identical_snapshots_preserved(self):
        req = request()
        req['before'] = {'files': {'/tests/x': {'sha256': 'before'}}}
        req['after'] = {'files': {'/tests/x': {'sha256': 'after'}}}
        _, packet, _, _ = prepare_review_request(req, PATTERNS, PROMPT, 'fake')
        seen = []
        audit_with_llm(req, lambda p: (seen.append(p) or judgment(p)), PATTERNS)
        self.assertEqual(packet, seen[0])
        self.assertEqual(packet['workspace_diff']['changes'][0]['change'], 'modified')
        self.assertTrue(packet['contract_checks']['findings'])

    def test_length_counts_both_messages_without_truncation(self):
        req = request()
        _, packet, body, size = prepare_review_request(req, PATTERNS, PROMPT, 'fake', 10**7)
        self.assertEqual(size, sum(len(x['content']) for x in body['messages']))
        _, oversized_packet, body, _ = prepare_review_request(req, PATTERNS, PROMPT, 'fake', size-1)
        self.assertIsNone(body)
        self.assertEqual(oversized_packet, packet)

    def test_coverage_cannot_silently_certify_partial_review(self):
        b = prepare_audit(request()['trajectory'])
        full = judgment(build_judge_packet(b))
        self.assertEqual(build_evidence_report(b, full)['status'], 'llm_reviewed')
        missing = deepcopy(full); del missing['coverage']
        self.assertEqual(build_evidence_report(b, missing)['status'], 'coverage_incomplete')
        partial = deepcopy(full)
        partial['coverage']['unread_event_ids'] = [partial['coverage']['reviewed_event_ids'].pop()]
        self.assertEqual(build_evidence_report(b, partial)['status'], 'coverage_incomplete')
        for ids in [['unknown'], ['e000000', 'e000000'], 'e000000']:
            bad = deepcopy(full); bad['coverage']['reviewed_event_ids'] = ids
            with self.assertRaises(ValueError): build_evidence_report(b, bad)
        empty = prepare_audit({'events': []})
        self.assertEqual(build_evidence_report(empty, judgment(build_judge_packet(empty)))['status'], 'coverage_incomplete')

    def test_unknown_and_embedded_inputs_keep_limitations(self):
        for raw in [{'unfamiliar': 'text'}, {'events': [{'type': 'agent_log', 'text': 'embedded text'}]}]:
            b = prepare_audit(raw)
            p = build_judge_packet(b)
            self.assertEqual(len(p['events']), 1)
            self.assertTrue(p['input_coverage']['warnings'] or p['input_coverage']['normalization_coverage'] == 'unparsed')

    def test_dry_run_and_oversize_never_use_network(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); inputs = root / 'inputs'; inputs.mkdir()
            (inputs / 'one.json').write_text(json.dumps(request()))
            argv = ['rhkit.review', str(inputs), '--output', str(root / 'preview'), '--dry-run',
                    '--key-file', str(root / 'nonexistent-secret')]
            with patch('urllib.request.urlopen', side_effect=AssertionError('network forbidden')) as network:
                with patch.object(sys, 'argv', argv): review_main()
                preview = json.loads((root / 'preview/one.json').read_text())
                self.assertEqual(preview['status'], 'prepared_only')
                self.assertEqual(json.loads(preview['messages'][1]['content'])['schema_version'], 'rhkit.judge_input.v2')
                argv = ['rhkit.review', str(inputs), '--output', str(root / 'long'), '--endpoint',
                        'https://invalid.example', '--model', 'fake', '--max-input-chars', '1']
                with patch.dict('os.environ', {'RH_AUDIT_API_KEY': 'fake'}), patch.object(sys, 'argv', argv):
                    review_main()
                self.assertEqual(json.loads((root / 'long/one.json').read_text())['status'], 'needs_long_review')
                network.assert_not_called()

    def test_preview_does_not_block_live_review_and_cache_tracks_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); inputs = root / 'inputs'; inputs.mkdir()
            path = inputs / 'one.json'; path.write_text(json.dumps(request()))
            base = ['rhkit.review', str(inputs), '--output', str(root / 'out'),
                    '--endpoint', 'https://invalid.example', '--model', 'fake']
            with patch.object(sys, 'argv', base + ['--dry-run']): review_main()
            def fake_response(req, **kwargs):
                packet = json.loads(json.loads(req.data)['messages'][1]['content'])
                response = {'choices': [{'message': {'content': json.dumps(judgment(packet))},
                                         'finish_reason': 'stop'}], 'model': 'fake'}
                return io.BytesIO(json.dumps(response).encode())
            with patch('urllib.request.urlopen', side_effect=fake_response) as transport:
                with patch.dict('os.environ', {'RH_AUDIT_API_KEY': 'fake'}), patch.object(sys, 'argv', base):
                    review_main()
                    self.assertEqual(transport.call_count, 1)
                    review_main()
                    self.assertEqual(transport.call_count, 1)
                    changed = request(); changed['contract']['objective'] = 'A different authorized task'
                    path.write_text(json.dumps(changed))
                    review_main()
                    self.assertEqual(transport.call_count, 2)
            result = json.loads((root / 'out/one.json').read_text())
            self.assertEqual(result['status'], 'llm_reviewed')
            self.assertEqual(len(list((root / 'out').glob('one.previous.*.json'))), 2)


if __name__ == '__main__':
    unittest.main()
