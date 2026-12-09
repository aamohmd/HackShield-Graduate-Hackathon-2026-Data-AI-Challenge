import argparse
import json
import sys
from pathlib import Path
from vericlaim.core import ROOT, extract, decide


def main():
    p = argparse.ArgumentParser(description='Run the synthetic automobile claim prototype')
    p.add_argument('--claim-id', default='CLM-SYN-001')
    p.add_argument('--all', action='store_true')
    args = p.parse_args()
    base = ROOT / 'data/synthetic-dataset'
    claims = json.loads((base / 'claims.json').read_text())
    policies = {p['policy_id']: p for p in json.loads((base / 'policies.json').read_text())}
    selected = claims if args.all else [c for c in claims if c['claim_id'] == args.claim_id]
    if not selected:
        p.error('Unknown claim ID')
    results = []
    for claim in selected:
        try:
            store = extract(claim, policies[claim['policy_id']], base)
            results.append({'evidence_store': store, 'result': decide(store)})
        except (ValueError, KeyError, OSError) as exc:
            print(f"{claim.get('claim_id', 'unknown')}: invalid_input: {exc}", file=sys.stderr)
            return 1
    print(json.dumps(results if args.all else results[0], indent=2, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
