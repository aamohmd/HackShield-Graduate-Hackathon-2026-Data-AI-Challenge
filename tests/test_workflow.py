import copy
import json
import unittest
from pathlib import Path
from jsonschema.exceptions import ValidationError
from vericlaim.core import ROOT, extract, decide, validate_citations, validate_store

BASE = ROOT / 'data/synthetic-dataset'
CLAIMS = json.loads((BASE / 'claims.json').read_text())
POLICIES = json.loads((BASE / 'policies.json').read_text())

class WorkflowTests(unittest.TestCase):
    def process(self, index):
        return extract(copy.deepcopy(CLAIMS[index]), copy.deepcopy(POLICIES[index]), BASE)

    def test_four_development_cases(self):
        expected = [('undetermined', 'human_review'), ('undetermined', 'human_review'),
                    ('undetermined', 'fraud_review'), ('not_covered', 'automatic')]
        for n, target in enumerate(expected):
            with self.subTest(case=n):
                store = self.process(n)
                output = decide(store)
                self.assertEqual((output['decision'], output['route']), target)
                validate_citations(output, store)
        self.assertEqual(len(self.process(2)['fraud']['signals']), 2)

    def test_missing_estimate_is_not_fraud(self):
        result = decide(self.process(1))
        self.assertEqual(result['fraud_score'], 0)
        self.assertEqual(result['fraud_signals'], [])

    def test_unavailable_attachment_is_reviewed(self):
        claim = copy.deepcopy(CLAIMS[0])
        claim['attachments'] = ['../sample-claim/nonexistent.txt']
        self.assertEqual(decide(extract(claim, POLICIES[0], BASE))['route'], 'human_review')

    def test_policy_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            extract(CLAIMS[0], POLICIES[1], BASE)

    def test_schema_and_citation_failures(self):
        store = self.process(0)
        broken = copy.deepcopy(store)
        broken['fraud']['score'] = 2
        with self.assertRaises(ValidationError):
            validate_store(broken)
        result = decide(store)
        result['citations'].append('ev-invented')
        with self.assertRaises(ValueError):
            validate_citations(result, store)

    def test_decision_does_not_read_raw_files(self):
        store = self.process(0)
        # Its only argument is the evidence store; no filesystem or claim needed.
        self.assertEqual(decide(store)['claim_id'], CLAIMS[0]['claim_id'])

    def test_directory_traversal_rejected(self):
        claim = copy.deepcopy(CLAIMS[0])
        claim['attachments'] = ['../../../../etc/passwd']
        with self.assertRaises(ValueError):
            extract(claim, POLICIES[0], BASE)

if __name__ == '__main__':
    unittest.main()
