"""Lossless windowing and actual serialized-budget regressions, entirely offline."""
from copy import deepcopy
import json
import unittest

from rhkit.long_chunks import plan_chunks, serialized_size, validate_plan


def packet(*texts):
    return {'contract': {'objective': 'Review all original evidence'},
            'events': [{'event_id': f'e{i:06d}', 'role': 'tool',
                        'source_pointer': f'/messages/{i}', 'text': text}
                       for i, text in enumerate(texts)]}


class LongChunksTests(unittest.TestCase):
    def test_giant_event_escaped_unicode_and_empty_events(self):
        source = packet('', ('中文\n\\"\t' * 3000), '', 'final observation', '')
        original = deepcopy(source)
        chunks = plan_chunks(source, 4000, '审阅原文', reserve_chars=137)
        self.assertGreater(len(chunks), 3)
        self.assertTrue(validate_plan(source, chunks))
        self.assertEqual(source, original)
        reconstructed = {e['event_id']: '' for e in source['events']}
        counts = {e['event_id']: 0 for e in source['events']}
        for chunk in chunks:
            self.assertLessEqual(serialized_size(chunk, '审阅原文') + 137, 4000)
            for segment in chunk['segments']:
                reconstructed[segment['event_id']] += segment['text']
                counts[segment['event_id']] += 1
        for event in source['events']:
            self.assertEqual(reconstructed[event['event_id']], event['text'])
            self.assertGreater(counts[event['event_id']], 0)
            if not event['text']:
                self.assertEqual(counts[event['event_id']], 1)

    def test_boundary_context_is_exact_and_does_not_replace_coverage(self):
        source = packet('before reward.txt write then Permission denied\n' * 300)
        chunks = plan_chunks(source, 2200, 'scan')
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            segments = {s['segment_id']: s for s in chunk['segments']}
            self.assertLessEqual(serialized_size(chunk, 'scan'), 2200)
            for context in chunk['boundary_context']:
                segment = segments[context['segment_id']]
                text = source['events'][0]['text']
                start, end = context['char_start'], context['char_end']
                self.assertEqual(context['text'], text[start:end])
                self.assertLessEqual(end - start, 200)
                if context['position'] == 'before':
                    self.assertEqual(end, segment['char_start'])
                else:
                    self.assertEqual(start, segment['char_end'])
        damaged = deepcopy(chunks)
        damaged[0]['segments'][0]['char_end'] -= 1
        damaged[0]['segments'][0]['text'] = damaged[0]['segments'][0]['text'][:-1]
        with self.assertRaises(ValueError):
            validate_plan(source, damaged)
        # Navigation metadata alone cannot establish complete coverage.
        with self.assertRaises(ValueError):
            validate_plan(source, chunks[1:])

    def test_tampered_plan_rejected(self):
        source = packet('first' * 2000, '', 'last')
        chunks = plan_chunks(source, 2200, '')
        for mutation in ('text', 'gap', 'overlap', 'id', 'source', 'order', 'missing'):
            with self.subTest(mutation=mutation):
                altered = deepcopy(chunks)
                segment = altered[0]['segments'][0]
                if mutation == 'text':
                    segment['text'] = 'fabricated'
                elif mutation == 'gap':
                    segment['char_start'] += 1
                elif mutation == 'overlap':
                    altered[1]['segments'][0]['char_start'] -= 1
                elif mutation == 'id':
                    altered[1]['segments'][0]['segment_id'] = segment['segment_id']
                elif mutation == 'source':
                    segment['source_pointer'] = '/wrong'
                elif mutation == 'order':
                    altered[0], altered[1] = altered[1], altered[0]
                elif mutation == 'missing':
                    altered.pop()
                with self.assertRaises(ValueError):
                    validate_plan(source, altered)

    def test_fixed_context_and_event_local_context_overflow(self):
        source = packet('small')
        source['contract']['objective'] = 'large' * 1000
        with self.assertRaisesRegex(ValueError, 'fixed'):
            plan_chunks(source, 1000, '')
        source = packet('small')
        source['actions'] = [{'event_id': 'e000000', 'action_id': 'a',
                              'detail': 'large' * 1000}]
        with self.assertRaisesRegex(ValueError, 'context'):
            plan_chunks(source, 1000, '')

    def test_context_filter_preserves_distant_links_and_global_findings(self):
        source = packet('first' * 400, 'second' * 400)
        source['actions'] = [{'event_id': 'e000000', 'action_id': 'a'},
                             {'event_id': 'e000001', 'action_id': 'b'}]
        source['pattern_candidates'] = [{'event_id': 'e000000'}, {'event_id': 'e000001'}]
        link = {'call_event_ids': ['e000000'], 'result_event_ids': ['e000001']}
        source['context_index'] = {'call_result_links': [link],
                                   'candidate_contexts': [{'event_id': 'e000001'}]}
        source['contract_checks'] = {'findings': [{'action_id': 'a'}, {'action_id': 'b'},
                                                 {'path': '/global-snapshot'}]}
        for chunk in plan_chunks(source, 2300, ''):
            event_ids = {s['event_id'] for s in chunk['segments']}
            context = chunk['context']
            self.assertTrue(all(a['event_id'] in event_ids for a in context['actions']))
            self.assertTrue(all(c['event_id'] in event_ids for c in context['pattern_candidates']))
            self.assertEqual(context['context_index']['call_result_links'], [link])
            self.assertIn({'path': '/global-snapshot'}, context['contract_checks']['findings'])

    def test_budget_serialization_and_invalid_limits(self):
        payload = {'text': '\n\\"中文'}
        self.assertEqual(serialized_size(payload, 'system'),
                         len('system') + len(json.dumps(payload, ensure_ascii=False)))
        for limit, reserve in ((0, 0), (True, 0), (1000, -1), (1000, 1001)):
            with self.subTest(limit=limit, reserve=reserve), self.assertRaises(ValueError):
                plan_chunks(packet('event'), limit, '', reserve)

    def test_empty_trajectory_and_duplicate_events(self):
        self.assertEqual(plan_chunks(packet(), 1000, ''), [])
        self.assertTrue(validate_plan(packet(), []))
        source = packet('a', 'b')
        source['events'][1]['event_id'] = source['events'][0]['event_id']
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            plan_chunks(source, 1000, '')


if __name__ == '__main__':
    unittest.main()
