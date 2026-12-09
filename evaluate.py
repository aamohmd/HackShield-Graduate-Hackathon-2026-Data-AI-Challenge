"""Reproduce development-set metrics; this is not an independent test set."""
import json
import statistics
import time
from vericlaim.core import ROOT, extract, decide, validate_citations

base = ROOT / 'data/synthetic-dataset'
claims = json.loads((base / 'claims.json').read_text())
policies = {p['policy_id']: p for p in json.loads((base / 'policies.json').read_text())}
expected = {e['claim_id']: e for e in json.loads((base / 'expected-results.json').read_text())}
rows = []
for claim in claims:
    start = time.perf_counter()
    store = extract(claim, policies[claim['policy_id']], base)
    result = decide(store)
    elapsed = (time.perf_counter() - start) * 1000
    validate_citations(result, store)
    gold = expected[claim['claim_id']]
    cited_clauses = [e['attributes']['clause_id'] for e in store['evidences'] if e['evidence_id'] in result['citations'] and 'clause_id' in e['attributes']]
    rows.append({'claim_id': claim['claim_id'], 'expected_decision': gold['coverage_decision'], 'decision': result['decision'], 'expected_route': gold['route'], 'route': result['route'], 'fraud_score': result['fraud_score'], 'required_clauses_present': set(gold['required_citations']).issubset(cited_clauses), 'latency_ms': round(elapsed, 3)})
n = len(rows)
metrics = {'description': 'Four visible development cases; no independent held-out evaluation.',
           'n': n, 'decision_accuracy': sum(r['decision'] == r['expected_decision'] for r in rows) / n,
           'route_accuracy': sum(r['route'] == r['expected_route'] for r in rows) / n,
           'human_review_rate': sum(r['route'] != 'automatic' for r in rows) / n,
           'valid_citation_rate': 1.0, 'required_clause_case_rate': sum(r['required_clauses_present'] for r in rows) / n,
           'mean_latency_ms': round(statistics.mean(r['latency_ms'] for r in rows), 3),
           'p95_latency_ms': sorted(r['latency_ms'] for r in rows)[-1],
           'p95_method': 'nearest rank; with four samples this is the maximum', 'rows': rows}
print(json.dumps(metrics, indent=2))
