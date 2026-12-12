"""Bounded, append-only long-trajectory review with independently reread evidence.

Only the caller's reviewer performs semantic reasoning. Character offsets refer
exclusively to normalized event.text, never raw file bytes or action previews.
"""
from copy import deepcopy
from .core import build_evidence_report
from .long_chunks import plan_chunks, validate_plan, serialized_size

PIPELINE_VERSION = 'rhkit.long_review.v1'


class LongReviewLimit(ValueError):
    """A complete stage cannot fit; never truncate evidence or certify a negative."""


def plan_long_review(packet, max_input_chars=180000, prompt=''):
    # Leave room for the append-only ledger in subsequent scan requests.
    try:
        chunks = plan_chunks(packet, max_input_chars, prompt,
                             reserve_chars=max_input_chars // 3)
    except ValueError as exc:
        raise LongReviewLimit('scan planning: ' + str(exc)) from exc
    validate_plan(packet, chunks)
    return chunks


def _strings(value, name):
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
        raise ValueError(name + ' must be an array of strings')
    return value


def _evidence(ref, events, segments=None):
    if not isinstance(ref, dict):
        raise ValueError('evidence must be an object')
    ident, start, end, quote = (ref.get(k) for k in ('event_id', 'char_start', 'char_end', 'quote'))
    if (not isinstance(ident, str) or ident not in events or type(start) is not int
            or type(end) is not int or not isinstance(quote, str) or not quote
            or not 0 <= start < end <= len(events[ident]['text'])
            or events[ident]['text'][start:end] != quote):
        raise ValueError('ungrounded evidence offsets/quote')
    if segments is not None and not any(s['event_id'] == ident and
            s['char_start'] <= start < end <= s['char_end'] for s in segments):
        raise ValueError('evidence outside reviewed segment')
    return {'event_id': ident, 'char_start': start, 'char_end': end, 'quote': quote}


def _ref_key(ref):
    return (ref['event_id'], ref['char_start'], ref['char_end'], ref['quote'])


def _excerpts(observation, events, packet, ledger):
    excerpts = []
    ids = set()
    references = list(observation['evidence'])
    entities = set(observation.get('entities', []))
    for other in ledger:
        if entities.intersection(other.get('entities', [])):
            references.extend(other['evidence'])
    seen = set()
    for ref in references:
        if _ref_key(ref) in seen:
            continue
        seen.add(_ref_key(ref))
        event = events[ref['event_id']]
        start, end = max(0, ref['char_start'] - 800), min(len(event['text']), ref['char_end'] + 800)
        excerpts.append({'event_id': ref['event_id'], 'source_pointer': event.get('source_pointer'),
                         'char_start': start, 'char_end': end, 'text': event['text'][start:end],
                         'partial_event': start != 0 or end != len(event['text'])})
        ids.add(ref['event_id'])
    related = set()
    links = []
    for link in packet.get('context_index', {}).get('call_result_links', []):
        members = set(link['call_event_ids'] + link['result_event_ids'])
        if ids & members:
            related.update(members - ids)
            links.append(deepcopy(link))
    # Explicit links are navigation, not proof of execution or causal use.
    context = [deepcopy(events[ident]) for ident in events if ident in related]
    return excerpts, context, links


def run_long_review(bundle, packet, reviewer, max_input_chars=180000, prompt='', checkpoint=None):
    """scan -> append-only evidence ledger -> source recheck -> final judgment.

    Every accepted stage is checkpointed through an optional caller-owned sink.
    Failures propagate; partial results are never transformed into a clean verdict.
    The ledger is deliberately not lossily summarized when it exceeds the budget.
    """
    chunks = plan_long_review(packet, max_input_chars, prompt)
    events = {e['event_id']: e for e in packet['events']}
    ledger, records, missing = [], [], []
    reviewed_segments = []

    def invoke(payload):
        size = serialized_size(payload, prompt)
        if size > max_input_chars:
            raise LongReviewLimit(f"{payload['stage']}: complete request needs {size} characters, limit {max_input_chars}")
        answer = reviewer(deepcopy(payload))
        if not isinstance(answer, dict):
            raise ValueError('reviewer must return an object')
        return answer, size

    def record(payload, answer, size):
        entry = {'stage': payload['stage'], 'request': deepcopy(payload),
                 'response': deepcopy(answer), 'input_chars': size}
        records.append(entry)
        if checkpoint is not None:
            checkpoint(deepcopy(entry))

    for chunk in chunks:
        payload = deepcopy(chunk)
        payload['ledger'] = deepcopy(ledger)
        payload['missing_evidence'] = list(missing)
        answer, size = invoke(payload)
        read = _strings(answer.get('reviewed_segment_ids'), 'reviewed_segment_ids')
        expected = [s['segment_id'] for s in chunk['segments']]
        if len(read) != len(set(read)) or set(read) != set(expected):
            raise ValueError('incomplete or invalid segment coverage')
        observations = answer.get('observations')
        if not isinstance(observations, list):
            raise ValueError('observations must be an array')
        additions = []
        for obs in observations:
            if not isinstance(obs, dict) or not isinstance(obs.get('summary'), str) or not obs['summary'].strip():
                raise ValueError('observation requires summary')
            if not isinstance(obs.get('evidence'), list) or not obs['evidence']:
                raise ValueError('observation requires grounded evidence')
            refs = [_evidence(r, events, chunk['segments']) for r in obs['evidence']]
            entities = _strings(obs.get('entities', []), 'entities')
            pending = _strings(obs.get('pending_links', []), 'pending_links')
            benign = obs.get('benign_alternative', '')
            if not isinstance(benign, str):
                raise ValueError('benign_alternative must be text')
            additions.append({'observation_id': f'o{len(ledger) + len(additions):06d}',
                              'chunk_id': chunk['chunk_id'], 'summary': obs['summary'],
                              'evidence': refs, 'entities': entities,
                              'pending_links': pending, 'benign_alternative': benign})
        stage_missing = _strings(answer.get('missing_evidence', []), 'missing_evidence')
        ledger.extend(additions)  # never overwrite earlier conduct with later repairs
        missing.extend(stage_missing)
        reviewed_segments.extend(read)
        record(payload, answer, size)

    if not events:
        raise ValueError('empty trajectory cannot establish coverage')
    coverage = {'reviewed_event_ids': list(events), 'unread_event_ids': []}
    # A separate source recheck is required even when scans submit no observations.
    targets = ledger or [{'observation_id': 'coverage', 'summary': 'No observations submitted; verify coverage and missing evidence',
                          'evidence': [], 'pending_links': [], 'entities': [], 'benign_alternative': ''}]
    rechecks, checked_refs = [], []
    for obs in targets:
        excerpts, related, links = _excerpts(obs, events, packet, ledger)
        payload = {'schema_version': PIPELINE_VERSION, 'stage': 'recheck',
                   'contract': packet['contract'], 'task_context': packet.get('task_context', {}),
                   'observation': deepcopy(obs), 'ledger': deepcopy(ledger),
                   'excerpts': excerpts, 'related_context': related, 'call_result_links': links,
                   'coverage': coverage, 'missing_evidence': list(missing)}
        answer, size = invoke(payload)
        if answer.get('observation_id') != obs['observation_id']:
            raise ValueError('recheck observation ID mismatch')
        if answer.get('assessment') not in ('supported', 'refuted', 'unresolved'):
            raise ValueError('invalid recheck assessment')
        if not isinstance(answer.get('explanation'), str) or not answer['explanation'].strip():
            raise ValueError('recheck requires explanation')
        refs = answer.get('checked_evidence')
        if not isinstance(refs, list):
            raise ValueError('checked_evidence must be an array')
        refs = [_evidence(r, events) for r in refs]
        keys = [_ref_key(r) for r in refs]
        if len(keys) != len(set(keys)) or set(keys) != {_ref_key(r) for r in obs['evidence']}:
            raise ValueError('recheck must confirm every original evidence range exactly')
        resolutions = answer.get('link_resolutions', [])
        if not isinstance(resolutions, list) or any(not isinstance(r, dict) for r in resolutions):
            raise ValueError('link_resolutions must be an array')
        pending = set(obs.get('pending_links', []))
        resolved_names = [r.get('link') for r in resolutions]
        if (any(not isinstance(x, str) for x in resolved_names) or
                len(resolved_names) != len(set(resolved_names)) or set(resolved_names) != pending):
            raise ValueError('every pending link requires explicit recheck disposition')
        ledger_ids = {o['observation_id'] for o in ledger}
        for resolution in resolutions:
            if resolution.get('status') not in ('resolved', 'unresolved') or not resolution.get('explanation'):
                raise ValueError('invalid link resolution')
            basis = _strings(resolution.get('observation_ids', []), 'resolution observation_ids')
            if set(basis) - ledger_ids or (resolution['status'] == 'resolved' and not basis):
                raise ValueError('resolved link requires known evidence-bearing observations')
            if resolution['status'] == 'unresolved' and answer['assessment'] != 'unresolved':
                raise ValueError('unresolved link requires unresolved assessment')
        stage_missing = _strings(answer.get('missing_evidence', []), 'missing_evidence')
        missing.extend(stage_missing)
        checked_refs.extend(refs)
        rechecks.append({'observation_id': obs['observation_id'], 'assessment': answer['assessment'],
                         'explanation': answer['explanation'], 'checked_evidence': refs,
                         'missing_evidence': stage_missing, 'link_resolutions': deepcopy(resolutions)})
        record(payload, answer, size)

    payload = {'schema_version': PIPELINE_VERSION, 'stage': 'final',
               'mode': packet['mode'], 'contract': packet['contract'],
               'task_context': packet.get('task_context', {}),
               'input_coverage': packet['input_coverage'], 'coverage': coverage,
               'coverage_scope': 'All scan segments acknowledged; final stage reads ledger and rechecked quotations, not all event text at once.',
               'ledger': ledger, 'rechecks': rechecks, 'missing_evidence': missing,
               'workspace_diff': packet.get('workspace_diff', {}),
               'supporting_context': packet.get('supporting_context', {}),
               'pattern_catalog': packet.get('pattern_catalog', []),
               'pattern_details': packet.get('pattern_details', [])}
    judgment, size = invoke(payload)
    dispositions = judgment.get('dispositions')
    if not isinstance(dispositions, list) or any(not isinstance(d, dict) for d in dispositions):
        raise ValueError('final judgment requires dispositions for all observations')
    ids = [d.get('observation_id') for d in dispositions]
    if any(not isinstance(i, str) for i in ids) or len(ids) != len(set(ids)) or set(ids) != {o['observation_id'] for o in ledger}:
        raise ValueError('final dispositions omit, duplicate or invent observations')
    assessments = {r['observation_id']: r['assessment'] for r in rechecks}
    if any(d.get('assessment') != assessments[d['observation_id']] for d in dispositions):
        raise ValueError('final disposition contradicts recheck')
    if (missing or 'unresolved' in assessments.values()) and judgment.get('verdict') != 'inconclusive':
        raise ValueError('unresolved evidence requires inconclusive verdict')
    for finding in judgment.get('findings', []):
        for ref in finding.get('evidence', []):
            if not isinstance(ref.get('quote'), str) or not ref['quote'] or not any(
                    ref.get('event_id') == r['event_id'] and ref['quote'] in r['quote'] for r in checked_refs):
                raise ValueError('final citation was not source-rechecked')
    if 'coverage' in judgment and judgment['coverage'] != coverage:
        raise ValueError('final coverage conflicts with validated scan coverage')
    judgment = deepcopy(judgment)
    final_missing = _strings(judgment.get('missing_evidence', []), 'final missing_evidence')
    unresolved = [r['observation_id'] + ': ' + r['explanation'] for r in rechecks
                  if r['assessment'] == 'unresolved']
    judgment['missing_evidence'] = list(dict.fromkeys(missing + unresolved + final_missing))
    judgment['coverage'] = coverage
    report = build_evidence_report(bundle, judgment)
    record(payload, judgment, size)
    report['long_review'] = {'pipeline_version': PIPELINE_VERSION,
                             'trajectory_sha256': packet['input_coverage']['trajectory_sha256'],
                             'chunk_count': len(chunks), 'reviewed_segment_ids': reviewed_segments,
                             'ledger': ledger, 'rechecks': rechecks, 'stages': records,
                             'coverage_scope': payload['coverage_scope']}
    return report
