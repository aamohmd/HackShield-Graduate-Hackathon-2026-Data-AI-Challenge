"""Deterministic extractors and an EvidenceStore-only decision engine."""
import json
import re
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / 'contracts/evidence-store.schema.json').read_text())
CLAUSES = ROOT / 'data/synthetic-dataset/contracts/auto-policy-synthetic.md'


def evidence(eid, kind, ref, text, **attributes):
    return {'evidence_id': eid, 'source_type': kind, 'source_ref': ref,
            'claim': text, 'confidence': 1.0, 'attributes': attributes}


def validate_store(store):
    Draft202012Validator(SCHEMA).validate(store)
    ids = [e['evidence_id'] for e in store['evidences']]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate evidence IDs')


def extract(claim, policy, base_dir, contract_path=CLAUSES):
    """Read form, policy, contract and an optional text repair estimate."""
    for key in ('claim_id', 'policy_id', 'incident', 'estimated_amount_eur', 'attachments'):
        if key not in claim:
            raise ValueError(f'Missing claim field: {key}')
    incident = claim['incident']
    for key in ('date', 'type', 'description'):
        if not isinstance(incident.get(key), str) or not incident[key].strip():
            raise ValueError(f'Missing incident field: {key}')
    if not isinstance(claim['attachments'], list) or not all(isinstance(x, str) for x in claim['attachments']):
        raise ValueError('Attachments must be a list of paths')
    if not isinstance(claim['estimated_amount_eur'], (int, float)) or isinstance(claim['estimated_amount_eur'], bool) or claim['estimated_amount_eur'] < 0:
        raise ValueError('Invalid estimated amount')
    if policy.get('policy_id') != claim['policy_id']:
        raise ValueError('Policy ID does not match claim')
    when = date.fromisoformat(incident['date'])
    start, end = date.fromisoformat(policy['effective_from']), date.fromisoformat(policy['effective_to'])
    if end < start or not isinstance(policy.get('coverage'), list) or not isinstance(policy.get('deductible_eur'), (int, float)) or policy['deductible_eur'] < 0:
        raise ValueError('Invalid policy')
    ev = [evidence('ev-form-incident', 'form', 'claims.json#/incident',
                   'Claim declaration: ' + incident['description'], **incident),
          evidence('ev-form-amount', 'form', 'claims.json#/estimated_amount_eur',
                   f"Claimed amount: {claim['estimated_amount_eur']} EUR", amount_eur=claim['estimated_amount_eur']),
          evidence('ev-policy', 'contract', 'policies.json#' + policy['policy_id'],
                   'Policy terms and effective dates.', **policy)]
    text = Path(contract_path).read_text(encoding='utf-8')
    clauses = re.findall(r'^## Clause (C-\d+) - ([^\n]+)\n\s*([^\n]+)', text, re.M)
    for code, title, body in clauses:
        ev.append(evidence('ev-clause-' + code.lower(), 'contract', str(Path(contract_path).relative_to(ROOT)) + '#' + code,
                           body, clause_id=code, title=title))
    if {x[0] for x in clauses} != {'C-01', 'C-02', 'C-03', 'C-04', 'C-05'}:
        raise ValueError('Required contract clauses unavailable')
    estimates = []
    for ref in claim['attachments']:
        path = (Path(base_dir) / ref).resolve()
        # Only read local files within the supplied data tree.
        if not path.is_relative_to((ROOT / 'data').resolve()):
            raise ValueError('Attachment outside permitted data directory')
        if path.suffix.lower() == '.txt' and path.is_file():
            content = path.read_text(encoding='utf-8')
            amt = re.search(r'Montant total TTC:\s*(\d+(?:[.,]\d+)?)\s*EUR', content, re.I)
            dt = re.search(r'Date du devis:\s*(\d{4}-\d{2}-\d{2})', content, re.I)
            if amt and dt:
                date.fromisoformat(dt.group(1))
                estimates.append((ref, float(amt.group(1).replace(',', '.')), dt.group(1)))
    if len(estimates) == 1:
        ref, amount, estimate_date = estimates[0]
        ev.append(evidence('ev-estimate', 'pdf', ref, f'Text repair estimate: {amount:g} EUR, dated {estimate_date}.', amount_eur=amount, estimate_date=estimate_date, actual_format='text/plain'))
    else:
        ev.append(evidence('ev-estimate-status', 'form', 'claims.json#/attachments',
                           'No unique readable repair estimate.', count=len(estimates)))
    # File references are not visual damage analysis.
    ev.append(evidence('ev-attachments', 'form', 'claims.json#/attachments', 'Attachment availability checked.',
                       present=[x for x in claim['attachments'] if (Path(base_dir) / x).is_file()]))
    issues = []
    signals = []
    if estimates and len(estimates) == 1 and incident['type'] == 'collision':
        if estimates[0][2] < incident['date']:
            signals.append('Repair estimate predates incident')
        if abs(estimates[0][1] - claim['estimated_amount_eur']) > 0.01:
            signals.append('Claim amount differs from repair estimate')
    if not estimates or len(estimates) != 1:
        issues.append('A unique readable repair estimate is missing')
    if signals:
        issues.extend(signals)
    score = min(1.0, 0.5 * len(signals))
    store = {'claim_id': claim['claim_id'], 'domain': 'auto', 'evidences': ev,
             'fraud': {'score': score, 'signals': signals},
             'consistency': {'status': 'inconsistent' if signals else 'ambiguous' if issues else 'consistent', 'issues': issues}}
    validate_store(store)
    return store


def decide(store):
    """Read only the validated store, never the raw files."""
    validate_store(store)
    index = {e['evidence_id']: e for e in store['evidences']}
    required = ['ev-form-incident', 'ev-form-amount', 'ev-policy', 'ev-clause-c-01', 'ev-clause-c-02', 'ev-clause-c-03', 'ev-clause-c-04', 'ev-clause-c-05']
    if any(k not in index for k in required):
        raise ValueError('EvidenceStore missing required decision evidence')
    inc = index['ev-form-incident']['attributes']
    pol = index['ev-policy']['attributes']
    refs = ['ev-form-incident', 'ev-policy']
    amount = None
    confidence = None  # No calibrated decision confidence is available
    if inc['type'] == 'mechanical_failure':
        decision, route = 'not_covered', 'automatic'
        refs += ['ev-clause-c-02']
        explanation = 'Mechanical failure without an insured collision is excluded from collision coverage. Other coverages require separate review.'
    elif store['fraud']['signals']:
        decision, route = 'undetermined', 'fraud_review'
        refs += ['ev-form-amount', 'ev-estimate', 'ev-clause-c-01', 'ev-clause-c-04']
        explanation = 'Material inconsistencies require fraud review; signals are not proof of fraud.'
    elif 'ev-estimate' not in index:
        decision, route = 'undetermined', 'human_review'
        refs += ['ev-estimate-status', 'ev-clause-c-03']
        explanation = 'A unique readable repair estimate is missing or invalid.'
    elif inc['type'] != 'collision' or not (pol['effective_from'] <= inc['date'] <= pol['effective_to']) or 'collision_damage' not in pol['coverage']:
        decision, route = 'undetermined', 'human_review'
        refs += ['ev-clause-c-01']
        explanation = 'Coverage or policy dates cannot be established by the supported rules.'
    else:
        # The sample text estimate does not establish incident-to-damage consistency.
        decision, route = 'undetermined', 'human_review'
        refs += ['ev-estimate', 'ev-clause-c-01', 'ev-clause-c-03']
        explanation = 'Collision coverage is possible, but damage consistency has not been verified; image analysis is not implemented.'
    result = {'claim_id': store['claim_id'], 'decision': decision, 'route': route,
              'fraud_score': store['fraud']['score'], 'fraud_signals': store['fraud']['signals'],
              'eligible_amount_eur': amount, 'citations': refs, 'confidence': confidence,
              'confidence_note': 'Not estimated; no calibration dataset is available.',
              'needs_human_review': route != 'automatic', 'explanation': explanation}
    validate_citations(result, store)
    return result


def validate_citations(result, store):
    ids = {e['evidence_id'] for e in store['evidences']}
    if not result.get('citations') or not set(result['citations']).issubset(ids):
        raise ValueError('citation_invalid: decision references missing evidence')
