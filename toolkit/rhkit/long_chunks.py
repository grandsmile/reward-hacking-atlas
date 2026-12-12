"""Lossless, budgeted windows over the clean judge packet.

Offsets are Python Unicode character offsets into normalized ``event.text``;
they are neither source-file byte offsets nor action-preview offsets.
"""
from copy import deepcopy
import json


def serialized_size(payload, prompt):
    """Measure the actual system plus JSON user content, including escaping."""
    return len(prompt) + len(json.dumps(payload, ensure_ascii=False))


def _context(packet, event_ids):
    context = deepcopy({k: v for k, v in packet.items() if k != 'events'})
    context['actions'] = [a for a in context.get('actions', [])
                          if a.get('event_id') in event_ids]
    action_ids = {a.get('action_id') for a in context['actions']}
    context['pattern_candidates'] = [c for c in context.get('pattern_candidates', [])
                                     if c.get('event_id') in event_ids]
    index = context.get('context_index', {})
    if isinstance(index, dict):
        # Keep both endpoints on retained links: distant references are navigation,
        # not an assertion that the other endpoint was included in this window.
        if 'call_result_links' in index:
            index['call_result_links'] = [link for link in index['call_result_links']
                                         if event_ids.intersection(
                                             link.get('call_event_ids', []) +
                                             link.get('result_event_ids', []))]
        for key in ('step_observations', 'candidate_contexts'):
            if key in index:
                index[key] = [row for row in index[key]
                              if row.get('event_id') in event_ids]
    checks = context.get('contract_checks', {})
    if isinstance(checks, dict) and 'findings' in checks:
        checks['findings'] = [row for row in checks['findings']
                              if row.get('event_id') in event_ids or
                              row.get('action_id') in action_ids or
                              ('event_id' not in row and 'action_id' not in row)]
    return context


def _boundary_context(packet, segments):
    events = {event['event_id']: event for event in packet.get('events', [])}
    result = []
    for segment in segments:
        text = events[segment['event_id']]['text']
        start, end = segment['char_start'], segment['char_end']
        for position, left, right in (
                ('before', max(0, start - 200), start),
                ('after', end, min(len(text), end + 200))):
            if left != right:
                result.append({'segment_id': segment['segment_id'],
                               'position': position, 'event_id': segment['event_id'],
                               'char_start': left, 'char_end': right,
                               'text': text[left:right]})
    return result


def _payload(packet, segments, chunk_number):
    return {'schema_version': 'rhkit.long_review.v1', 'stage': 'scan',
            'chunk_id': f'chunk{chunk_number:06d}',
            'context': _context(packet, {s['event_id'] for s in segments}),
            'segments': segments,
            'boundary_context': _boundary_context(packet, segments),
            'boundary_context_policy': 'Navigation only; excluded from reviewed segment coverage.'}


def plan_chunks(packet, max_input_chars, prompt, reserve_chars=0):
    """Create continuous windows without dropping any event or text character.

    Every window satisfies ``serialized_size + reserve_chars <= max_input_chars``.
    Non-event context is preserved; an oversized fixed context raises ValueError
    rather than silently weakening the task contract or other audit evidence.
    """
    if (type(max_input_chars) is not int or max_input_chars < 1 or
            type(reserve_chars) is not int or reserve_chars < 0):
        raise ValueError('max_input_chars must be positive; reserve_chars nonnegative')
    if not isinstance(prompt, str):
        raise ValueError('prompt must be a string')
    limit = max_input_chars - reserve_chars
    if serialized_size(_payload(packet, [], 0), prompt) > limit:
        raise ValueError('fixed long-review context exceeds input budget')
    events = packet.get('events', [])
    ids = [e['event_id'] for e in events]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate event IDs')
    chunks, current = [], []
    segment_number = 0
    for event in events:
        text = event['text']
        if not isinstance(text, str):
            raise ValueError('event text must be a string')
        start = 0
        while True:
            segment = {'segment_id': f'segment{segment_number:06d}',
                       'event_id': event['event_id'],
                       'source_pointer': event.get('source_pointer'),
                       'role': event.get('role'), 'char_start': start,
                       'char_end': len(text), 'text': text[start:]}
            candidate = _payload(packet, current + [segment], len(chunks))
            if serialized_size(candidate, prompt) <= limit:
                current.append(segment)
                segment_number += 1
                break
            # Prefer event boundaries before splitting a single giant event.
            if current:
                chunks.append(_payload(packet, current, len(chunks)))
                current = []
                continue
            segment['char_end'], segment['text'] = start, ''
            base = _payload(packet, [segment], len(chunks))
            if serialized_size(base, prompt) > limit:
                raise ValueError('fixed context and event metadata exceed input budget: ' + event['event_id'])
            low, high = start, len(text)
            while low < high:
                middle = (low + high + 1) // 2
                segment['char_end'], segment['text'] = middle, text[start:middle]
                base['boundary_context'] = _boundary_context(packet, [segment])
                if serialized_size(base, prompt) <= limit:
                    low = middle
                else:
                    high = middle - 1
            if low == start:
                raise ValueError('input budget cannot fit one text character: ' + event['event_id'])
            segment['char_end'], segment['text'] = low, text[start:low]
            base['boundary_context'] = _boundary_context(packet, [segment])
            chunks.append(base)
            segment_number += 1
            start = low
            if start == len(text):
                break
    if current:
        chunks.append(_payload(packet, current, len(chunks)))
    validate_plan(packet, chunks)
    return chunks


def validate_plan(packet, chunks):
    """Reject changed text, gaps, overlaps, reorderings and missing empty events."""
    events = packet.get('events', [])
    ids = [event['event_id'] for event in events]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate event IDs')
    seen_chunks, seen_segments = set(), set()
    event_index, offset = 0, 0
    for chunk in chunks:
        chunk_id = chunk.get('chunk_id')
        if not isinstance(chunk_id, str) or not chunk_id or chunk_id in seen_chunks:
            raise ValueError('invalid or duplicate chunk ID')
        seen_chunks.add(chunk_id)
        if chunk.get('schema_version') != 'rhkit.long_review.v1' or chunk.get('stage') != 'scan':
            raise ValueError('invalid scan chunk schema')
        segments = chunk.get('segments')
        if not isinstance(segments, list) or not segments:
            raise ValueError('each chunk must contain segments')
        for segment in segments:
            ident = segment.get('segment_id')
            if not isinstance(ident, str) or not ident or ident in seen_segments:
                raise ValueError('invalid or duplicate segment ID')
            seen_segments.add(ident)
            if event_index >= len(events):
                raise ValueError('unexpected segment beyond trajectory')
            event = events[event_index]
            start, end = segment.get('char_start'), segment.get('char_end')
            if (segment.get('event_id') != event['event_id'] or
                    type(start) is not int or type(end) is not int or
                    start != offset or not start <= end <= len(event['text'])):
                raise ValueError('non-contiguous or invalid event segment')
            if start == end and event['text']:
                raise ValueError('empty segment of nonempty event')
            if segment.get('text') != event['text'][start:end]:
                raise ValueError('segment text differs from original event')
            for key in ('source_pointer', 'role'):
                if segment.get(key) != event.get(key):
                    raise ValueError('segment provenance differs from original event')
            offset = end
            if offset == len(event['text']):
                event_index += 1
                offset = 0
    if event_index != len(events) or offset:
        raise ValueError('plan does not cover the complete trajectory')
    return True
