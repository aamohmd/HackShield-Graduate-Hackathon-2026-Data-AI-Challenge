# VeriClaim Hackathon

VeriClaim est un prototype de tri et d'arbitrage de sinistres d'assurance. Le systeme recoit un dossier de sinistre automobile et produit une decision traceable, un score de risque de fraude et un projet de lettre.

Ce depot est le kit de depart des equipes. Il contient le sujet, le perimetre recommande, les contrats d'echange, un dossier de demonstration et la grille d'evaluation.

## Demarrage rapide

1. Lire [BRIEF.md](BRIEF.md), puis choisir un niveau d'ambition.
2. Prendre connaissance du contrat [contracts/evidence-store.schema.json](contracts/evidence-store.schema.json).
3. Executer la chaine sur [data/sample-claim](data/sample-claim/).
4. Mesurer le resultat avec [EVALUATION.md](EVALUATION.md).
5. Pour noter les equipes, suivre [EVALUATOR_GUIDE.md](EVALUATOR_GUIDE.md).
6. Completer [SUBMISSION.md](SUBMISSION.md) avant la soutenance.
7. Pour le workflow des branches et les acces directs, suivre [COLLABORATION.md](COLLABORATION.md).
8. Pour les resultats et metriques a fournir, suivre [RESULTS_EXPECTATIONS.md](RESULTS_EXPECTATIONS.md).

## Travail demande aux equipes

Construire un prototype qui transforme un dossier de sinistre automobile en decision exploitable et verifiable.

Le prototype doit au minimum :

- recevoir et valider un dossier de sinistre ;
- analyser au moins deux modalites, par exemple formulaire + image ou formulaire + document ;
- produire des conclusions structurees dans l'EvidenceStore ;
- rechercher les clauses pertinentes du contrat et citer les preuves utilisees ;
- calculer un score de risque de fraude avec des signaux explicables ;
- prendre une decision ou orienter le dossier vers une revue humaine ;
- gerer au moins un fichier manquant, une information contradictoire ou une sortie invalide ;
- fournir une demonstration, des tests et des mesures ;
- documenter les choix techniques, les limites, la latence et le cout estime.

Les equipes peuvent choisir le niveau de base, intermediaire ou avance decrit dans [BRIEF.md](BRIEF.md). Elles doivent privilegier une chaine complete et mesuree plutot qu'une couverture superficielle de toutes les modalites.

## Dataset principal recommande

Le projet recommande **VehiDE** pour l'analyse des dommages automobiles. Il contient environ 13 945 photos haute resolution et plus de 32 000 instances annotees. La page du dataset indique une licence Apache 2.0. Les instructions de telechargement reproductibles sont dans [data/vehide/README.md](data/vehide/README.md).

Les images ne sont pas incluses dans GitHub en raison de leur taille ; chaque equipe les telecharge localement.

Le pack de cas synthetiques inclut aussi des declarations, polices, clauses de contrat et resultats attendus pour tester le flux complet : [data/synthetic-dataset/README.md](data/synthetic-dataset/README.md).



## Principes non negociables

- Les donnees de demonstration sont synthetiques : ne jamais deposer de donnees personnelles reelles.
- L'arbitre ne lit que l'EvidenceStore, jamais les pieces brutes.
- Toute affirmation de decision doit citer un `evidence_id` existant.
- Une sortie invalide doit etre rejetee explicitement et rester observable.
- Les secrets restent dans un fichier `.env` local et ne sont jamais commites.

## Structure

```text
BRIEF.md                 Sujet et objectifs
ARCHITECTURE.md          Architecture cible et flux de demo
DATASETS.md              Donnees autorisees et regles de confidentialite
EVALUATION.md            Mesures et grille de notation
SUBMISSION.md            Checklist de rendu des equipes
EVALUATOR_GUIDE.md       Procedure de notation commune
contracts/               Contrats JSON de l'interface entre agents
data/sample-claim/       Dossier synthetique de demonstration
data/synthetic-dataset/  Cas, polices et contrat synthetiques
data/vehide/             Instructions pour le dataset image principal
```

## Services optionnels

Une implementation locale est acceptable. Les services suivants sont facultatifs : un fournisseur LLM, Supabase pour la persistance et Langfuse pour la tracabilite. Les equipes doivent documenter leurs choix et les limites de leur prototype.

## Licence des donnees

Chaque equipe doit verifier la licence des jeux de donnees externes utilises et l'indiquer dans sa presentation. Le dossier `data/sample-claim` est synthetique et fourni uniquement pour la demonstration.
---

# Token Burners prototype

This local, deterministic prototype reads synthetic JSON forms and policies, the provided Markdown policy contract, and a plain-text repair estimate. It extracts evidence, verifies the supplied EvidenceStore JSON schema, flags date/amount inconsistencies, and makes a traceable collision-coverage decision or sends the case for human review. No cloud service or API key is needed.

## Install and run

Requires Python 3.9+ and pip. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m vericlaim --claim-id CLM-SYN-001
python -m vericlaim --all
python -m unittest discover -s tests -v
python evaluate.py
```

The CLI expects the supplied synthetic dataset structure. Output includes the structured EvidenceStore, decision, route, fraud signals, score, and citations to evidence IDs. The decision function accepts only the EvidenceStore. Invalid input/schema/citations are rejected; some invalid data currently causes a CLI error instead of a review record. `results/development-outputs.json` and `results/development-metrics.json` record a run. Latency changes across machines.

## Interpretation and limitations

- The four labels are visible development examples, not an independent test. The baseline matches 3/4 decisions and 3/4 routes. The first case is sent to human review because the system does not assess whether image damage matches the event; it therefore does not calculate the deductible.
- This is a form + text document + structured policy + Markdown contract prototype. The repair-estimate text is tagged `pdf` to fit the starter schema, with its true `actual_format` recorded; it is **not a PDF parser**. SVG/image files are not analyzed, and VehiDE is not used. The presence of image paths is not visual evidence.
- The two contradiction signals each add 0.5 to a heuristic 0-1 score; any detected material contradiction routes to fraud review. The score is not a calibrated fraud probability and never proves fraud. Missing evidence is not counted as fraud.
- Mechanical failure routes to `not_covered` for collision damage only. Real policies may contain other coverage; this does not decide all possible coverages.
- The system searches known clause headings and extracts their text; policy interpretation is fixed code, not general-purpose RAG or a language model. Each citation resolves to a store ID; citation validity does not prove the evidence supports the claim.
- The parser supports only the supplied simple French estimate format and fixed synthetic claim schema. Unsupported, ambiguous, or missing information needs review. The prototype is not suitable for real insurance claims and does not use personal data.
- `confidence` is null because it has not been calibrated. Local variable compute cost has not been measured; no paid API calls are used. Reported runtimes are on a tiny development set and should not be extrapolated.

## Submission work still required

Replace the report's member placeholders with real names and emails; confirm the branch naming convention and the deadline/time zone with organizers; add an independently labelled evaluation set; improve modality support and test with novel documents; record a 5–8 minute demonstration; verify the final submission method. Do not commit secrets or personal claim data. The report includes team contact details only if explicitly supplied; assess whether the public fork is appropriate for those details.
