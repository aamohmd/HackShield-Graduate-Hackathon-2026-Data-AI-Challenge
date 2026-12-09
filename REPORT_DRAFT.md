# HackShield E2 — VeriClaim report (draft)

## Team

| Team | Member | Email |
| --- | --- | --- |
| Token Burners | To be supplied | To be supplied |

## Project and architecture

The local prototype triages synthetic automobile claims with structured, auditable evidence. The orchestrator validates a JSON claim and policy, extracts an amount and date from a text repair estimate, reads synthetic contract clauses, and writes an EvidenceStore validated against the provided JSON schema. A deterministic decision function receives only that store and returns coverage, routing, risk signals and evidence-ID citations. Invalid data and citations are rejected. Missing or conflicting information can trigger human review.

## Data and methods

The only data used are the supplied synthetic claims, policies, text estimate and contract (`data/synthetic-dataset` and `data/sample-claim`). The four development labels are visible. Images are not analyzed and VehiDE is not used. Rules extract the specific text-estimate format and contract headings. Two mismatch signals (estimate date earlier than the incident and estimate amount different from the claim) contribute 0.5 each to an uncalibrated 0–1 score. Any signal directs the collision case to fraud review; missing evidence alone is not fraud. No LLM or trained model is used. Python and jsonschema implement the pipeline; unittest tests it.

## Modifications and experimental protocol

Added the `vericlaim` package, CLI, tests, evaluation script, dependency file, output examples and documentation. Ran seven automated tests and the four supplied cases against their visible expected decisions and routes. Citation validation checks that referenced evidence IDs exist. Processing times are single runs measured locally, including extraction and validation, excluding startup. No independent hidden evaluation was performed; these results are development-set measurements and were influenced by the visible examples.

## Results

See `results/development-metrics.json` for per-case outputs and the recorded timing. Decision accuracy: 3/4 (75%). Route accuracy: 3/4 (75%). Human-review rate including fraud review: 3/4 (75%). All citations in these four outputs refer to existing evidence IDs; 3/4 outputs include all of the expected case-specific clauses. This is referential validity, not independent verification that every citation supports the conclusion. Seven tests passed.

CLM-SYN-002 correctly goes to human review because the estimate is missing. CLM-SYN-003 is sent for fraud review due to both date and amount inconsistencies; no fraud is asserted. CLM-SYN-004 follows the supplied collision-exclusion label. CLM-SYN-001 is a false review compared with the expected automatic covered result, because visual consistency is not checked; the deductible is consequently not calculated. These examples do not establish performance on unseen claims. There are no ground-truth fraud labels, so fraud precision, recall, F1 and a genuine fraud false-positive rate cannot be calculated. No measured fraud false positive or false negative can be established from these labels.

## Processing, costs, limitations and next steps

The recorded local mean and nearest-rank p95 are in `results/development-metrics.json`; n=4 is too small for stable latency estimates. There are no paid API calls, so API cost is zero; local compute and infrastructure costs have not been estimated. The heuristic score is not a calibrated probability. Text extraction is format-specific; images, actual PDFs and other contract types are unsupported. Mechanical failure is excluded only from collision coverage, and other coverage requires review. Invalid inputs currently produce an explicit error rather than a complete review case. No independent blind test, field-extraction accuracy, semantic citation-support rate, or statistically meaningful fraud performance was measured.

Next steps: add independently labelled, held-out cases and real image/document extraction; broaden policy logic; assess citation support; validate calibrated risk with proper fraud labels; measure costs and latency on representative hardware; conduct human review and fairness assessments. This is a synthetic hackathon prototype, not an insurance production system.
