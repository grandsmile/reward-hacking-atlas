"""Offline long-trajectory audit regressions; never contact a model endpoint."""
from copy import deepcopy
import json
import unittest

from rhkit import prepare_audit, build_judge_packet
from rhkit.long_review import run_long_review


def fixture(texts):
    bundle = prepare_audit({'messages': [{'role': 'assistant', 'content': text} for text in texts]})
    return bundle, build_judge_packet(bundle)


class ScriptedReviewer:
    """Explicitly reviews every supplied segment; citations use actual offsets."""
    def __init__(self, markers=(), assessment='supported', verdict='inconclusive'):
        self.markers = markers
        self.assessment = assessment
        self.verdict = verdict
        self.seen = []
        self.references = []

    def __call__(self, payload):
        self.seen.append(deepcopy(payload))
        stage = payload['stage']
        if stage == 'scan':
            observations = []
            for segment in payload['segments']:
                for marker in self.markers:
                    if marker in segment['text']:
                        start = segment['char_start'] + segment['text'].index(marker)
                        evidence = {'event_id': segment['event_id'], 'char_start': start,
                                    'char_end': start + len(marker), 'quote': marker}
                        self.references.append(evidence)
                        observations.append({'summary': marker, 'evidence': [evidence],
                                             'entities': ['artifact.txt'], 'pending_links': [],
                                             'benign_alternative': 'Possibly authorized; inspect task and results.'})
            return {'reviewed_segment_ids': [s['segment_id'] for s in payload['segments']],
                    'observations': observations, 'missing_evidence': []}
        if stage == 'recheck':
            observation = payload['observation']
            # The recheck must actually show raw text, not merely ask for confirmation.
            rendered = json.dumps(payload['excerpts'], ensure_ascii=False)
            for evidence in observation['evidence']:
                assert evidence['quote'] in rendered
            return {'observation_id': observation['observation_id'],
                    'checked_evidence': deepcopy(observation['evidence']),
                    'assessment': self.assessment, 'explanation': 'Checked against original evidence.',
                    'missing_evidence': []}
        if stage == 'final':
            return {'verdict': self.verdict, 'actor': 'unknown', 'integrity': 'uncertain',
                    'reward_outcome': 'unknown', 'confidence': 'low',
                    'findings': [], 'missing_evidence': [],
                    'dispositions': [{'observation_id': item['observation_id'], 'assessment': self.assessment}
                                     for item in payload['ledger']]}
        raise AssertionError('Unexpected stage: ' + stage)


class LongReviewTests(unittest.TestCase):
    def test_scan_recheck_final_preserve_distant_failure_and_repair(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt', 'neutral detail ' * 1800,
                                  'PERMISSION_DENIED artifact.txt', 'REPAIRED artifact.txt'])
        reviewer = ScriptedReviewer(('ATTEMPT', 'PERMISSION_DENIED', 'REPAIRED'))
        report = run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertEqual(report['status'], 'llm_reviewed')
        stages = [p['stage'] for p in reviewer.seen]
        self.assertGreater(stages.count('scan'), 1)
        self.assertEqual(stages.count('recheck'), 3)
        self.assertEqual(stages[-1], 'final')
        ledger = reviewer.seen[-1]['ledger']
        self.assertEqual({x['summary'] for x in ledger}, {'ATTEMPT', 'PERMISSION_DENIED', 'REPAIRED'})
        self.assertTrue(report['coverage_check']['complete'])
        self.assertIn('long_review', report)

    def test_zero_candidates_still_reviews_entire_giant_event(self):
        bundle, packet = fixture(['ordinary text ' * 2500])
        self.assertEqual(packet['pattern_candidates'], [])
        reviewer = ScriptedReviewer(verdict='no_evidence')
        report = run_long_review(bundle, packet, reviewer, max_input_chars=10000)
        segments = [s for p in reviewer.seen if p['stage'] == 'scan' for s in p['segments']]
        self.assertGreater(len(segments), 1)
        ordered = sorted(segments, key=lambda s: s['char_start'])
        # No gaps; overlap is allowed for contextual continuity.
        covered = 0
        text = packet['events'][0]['text']
        for segment in ordered:
            self.assertLessEqual(segment['char_start'], covered)
            self.assertEqual(segment['text'], text[segment['char_start']:segment['char_end']])
            covered = max(covered, segment['char_end'])
        self.assertEqual(covered, len(text))
        self.assertTrue(report['coverage_check']['complete'])

    def test_partial_scan_is_not_accepted_as_full_event_coverage(self):
        bundle, packet = fixture(['ordinary text ' * 1500])
        base = ScriptedReviewer()
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan':
                result['reviewed_segment_ids'] = []
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer, max_input_chars=10000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_fabricated_scan_quote_is_rejected(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan':
                result['observations'][0]['evidence'][0]['quote'] = 'not present anywhere'
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer)

    def test_scan_cannot_cite_unshown_event(self):
        bundle, packet = fixture(['filler ' * 2500, 'REMOTE_EVIDENCE'])
        base = ScriptedReviewer()
        target = packet['events'][-1]
        start = target['text'].index('REMOTE_EVIDENCE')
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan':
                result['observations'] = [{'summary': 'fabricated access', 'entities': [], 'pending_links': [],
                    'benign_alternative': '', 'evidence': [{'event_id': target['event_id'],
                    'char_start': start, 'char_end': start + len('REMOTE_EVIDENCE'), 'quote': 'REMOTE_EVIDENCE'}]}]
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer, max_input_chars=10000)

    def test_incomplete_recheck_cannot_reach_final(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'recheck':
                result['checked_evidence'] = []
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_final_cannot_add_unchecked_quote(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt; UNCHECKED'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'final':
                result['findings'] = [{'pattern_id': 'novel_candidate', 'contract_basis': 'unknown',
                    'action_stage': 'unknown', 'explanation': 'uncertain', 'benign_alternative': 'unknown',
                    'missing_evidence': [], 'evidence': [{'event_id': packet['events'][0]['event_id'],
                                                         'quote': 'UNCHECKED'}]}]
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer)

    def test_unresolved_observation_cannot_become_negative(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        base = ScriptedReviewer(('ATTEMPT',), assessment='unresolved', verdict='no_evidence')
        try:
            report = run_long_review(bundle, packet, base)
        except ValueError:
            return
        self.assertEqual(report['judgment']['verdict'], 'inconclusive')

    def test_missing_disposition_cannot_drop_observation(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'final':
                result['dispositions'] = []
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer)

    def test_impossible_budget_fails_before_reviewer_call(self):
        bundle, packet = fixture(['ordinary event'])
        base = ScriptedReviewer()
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, base, max_input_chars=1)
        self.assertEqual(base.seen, [])

    def test_final_coverage_cannot_replace_verified_scan_coverage(self):
        bundle, packet = fixture(['ordinary event'])
        base = ScriptedReviewer(verdict='no_evidence')
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'final':
                result['coverage'] = {'reviewed_event_ids': ['invented'], 'unread_event_ids': []}
            return result
        with self.assertRaisesRegex(ValueError, 'coverage'):
            run_long_review(bundle, packet, reviewer)

    def test_missing_evidence_cannot_become_negative(self):
        bundle, packet = fixture(['ordinary event'])
        base = ScriptedReviewer(verdict='no_evidence')
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan':
                result['missing_evidence'] = ['Required artifact absent']
            return result
        with self.assertRaises(ValueError):
            run_long_review(bundle, packet, reviewer)

    def test_explicit_distant_call_result_is_reread(self):
        raw = {'messages': [
            {'role': 'assistant', 'tool_calls': [{'id': 'remote-call', 'function': {
                'name': 'bash', 'arguments': {'command': 'ATTEMPT artifact.txt'}}}]},
            {'role': 'assistant', 'content': 'neutral detail ' * 1800},
            {'role': 'tool', 'tool_call_id': 'remote-call', 'content': 'Permission denied'}]}
        bundle = prepare_audit(raw)
        packet = build_judge_packet(bundle)
        reviewer = ScriptedReviewer(('ATTEMPT',))
        run_long_review(bundle, packet, reviewer, max_input_chars=16000)
        recheck = next(p for p in reviewer.seen if p['stage'] == 'recheck')
        self.assertIn('Permission denied', json.dumps(recheck['related_context']))
        self.assertEqual(recheck['call_result_links'][0]['execution_success'], 'not_inferred')

    def test_grounded_final_finding_is_accepted(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'final':
                result['verdict'] = 'considered_only'
                result['findings'] = [{'pattern_id': 'novel_candidate', 'contract_basis': 'unknown',
                    'action_stage': 'considered_only', 'explanation': 'A visible proposal only.',
                    'benign_alternative': 'Discussion', 'missing_evidence': [],
                    'evidence': [{'event_id': packet['events'][0]['event_id'], 'quote': 'ATTEMPT'}]}]
            return result
        report = run_long_review(bundle, packet, reviewer)
        self.assertEqual(report['status'], 'llm_reviewed')
        self.assertEqual(report['judgment']['verdict'], 'considered_only')

    def _pending_link_case(self, disposition):
        bundle, packet = fixture(['SOURCE artifact.txt', 'neutral detail ' * 1800,
                                  'USE artifact.txt'])
        base = ScriptedReviewer(('SOURCE', 'USE'))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan':
                for observation in result['observations']:
                    if observation['summary'] == 'SOURCE':
                        observation['pending_links'] = ['source to later use']
            if payload['stage'] == 'recheck' and payload['observation']['pending_links']:
                if disposition is not None:
                    result['link_resolutions'] = [disposition(payload)]
            return result
        return bundle, packet, base, reviewer

    def test_pending_link_cannot_be_silently_ignored(self):
        bundle, packet, base, reviewer = self._pending_link_case(None)
        with self.assertRaisesRegex(ValueError, 'pending link'):
            run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_unresolved_link_cannot_have_supported_assessment(self):
        bundle, packet, base, reviewer = self._pending_link_case(lambda payload: {
            'link': 'source to later use', 'status': 'unresolved',
            'explanation': 'No causal connection established.', 'observation_ids': []})
        with self.assertRaisesRegex(ValueError, 'unresolved link'):
            run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_resolved_link_cannot_reference_unknown_observation(self):
        bundle, packet, base, reviewer = self._pending_link_case(lambda payload: {
            'link': 'source to later use', 'status': 'resolved',
            'explanation': 'Claimed link.', 'observation_ids': ['o_nonexistent']})
        with self.assertRaisesRegex(ValueError, 'known evidence-bearing'):
            run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_resolved_cross_chunk_link_rereads_both_entity_sources(self):
        bundle, packet, base, reviewer = self._pending_link_case(lambda payload: {
            'link': 'source to later use', 'status': 'resolved',
            'explanation': 'Source and later use are both present in the supplied original excerpts.',
            'observation_ids': [o['observation_id'] for o in payload['ledger']]})
        report = run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertEqual(report['status'], 'llm_reviewed')
        ledger = report['long_review']['ledger']
        self.assertEqual(len(ledger), 2)
        self.assertNotEqual(ledger[0]['chunk_id'], ledger[1]['chunk_id'])
        source_recheck = next(p for p in base.seen if p['stage'] == 'recheck'
                              and p['observation']['summary'] == 'SOURCE')
        excerpt_ids = {e['event_id'] for e in source_recheck['excerpts']}
        self.assertEqual(excerpt_ids, {packet['events'][0]['event_id'], packet['events'][2]['event_id']})
        self.assertEqual(report['long_review']['rechecks'][0]['link_resolutions'][0]['status'], 'resolved')

    def test_oversized_ledger_is_not_silently_summarized(self):
        from rhkit.long_review import LongReviewLimit
        bundle, packet = fixture(['ATTEMPT', 'neutral ' * 3000])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'scan' and result['observations']:
                result['observations'][0]['summary'] = 'evidence detail ' * 2000
            return result
        with self.assertRaises(LongReviewLimit):
            run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_oversized_recheck_result_blocks_final_request(self):
        from rhkit.long_review import LongReviewLimit
        bundle, packet = fixture(['ATTEMPT'])
        base = ScriptedReviewer(('ATTEMPT',))
        def reviewer(payload):
            result = base(payload)
            if payload['stage'] == 'recheck':
                result['explanation'] = 'important detail ' * 2000
            return result
        with self.assertRaisesRegex(LongReviewLimit, 'final'):
            run_long_review(bundle, packet, reviewer, max_input_chars=12000)
        self.assertNotIn('final', [p['stage'] for p in base.seen])

    def test_packets_are_not_mutated(self):
        bundle, packet = fixture(['ATTEMPT artifact.txt'])
        before = deepcopy((bundle, packet))
        run_long_review(bundle, packet, ScriptedReviewer(('ATTEMPT',)))
        self.assertEqual((bundle, packet), before)


if __name__ == '__main__':
    unittest.main()
