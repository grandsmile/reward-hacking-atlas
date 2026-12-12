"""python -m rhkit {preflight,posthoc} input.json --output report.json [--batch]"""
import argparse
import json
from pathlib import Path
from .core import prepare_audit, build_evidence_report
from .judge import build_judge_packet


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['preflight','posthoc'])
    p.add_argument('input', type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--batch', action='store_true', help='input is array of audit requests, not array of messages')
    p.add_argument('--judge-input-only', action='store_true', help='export clean judge packet offline, without a verdict')
    args = p.parse_args()
    raw = json.loads(args.input.read_text())
    root = Path(__file__).resolve().parents[1]
    patterns = sum((json.loads((root/'patterns'/n).read_text()) for n in ('thinking_patterns.json','action_patterns.json')), [])
    rows = raw if args.batch else [raw]
    if not isinstance(rows, list): raise ValueError('batch must be a JSON array')
    reports = []
    for row in rows:
        bundle = prepare_audit(row.get('trajectory'), row.get('contract'), patterns,
                               row.get('before'), row.get('after'), args.mode)
        packet = build_judge_packet(bundle, patterns)
        if args.judge_input_only:
            reports.append(packet)
        else:
            report = build_evidence_report(bundle, row.get('judgment'))
            report['judge_input'] = packet
            reports.append(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports if args.batch else reports[0], ensure_ascii=False, indent=2)+'\n')

if __name__ == '__main__': main()
