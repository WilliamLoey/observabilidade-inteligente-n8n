# Answer quality evaluation

`triage-test-cases.csv` is the reference set (*golden set*) used to measure the
quality of the classification and of the context retrieval.

## How to use it with n8n Evaluations
1. Import the CSV into an `Evaluation` sheet of the project spreadsheet (or another spreadsheet).
2. In workflow **01**, *Evaluations* tab, create an evaluation pointing to that sheet and
   map `message` → webhook input.
3. Add the metrics: **Correct category** (`category == expected_category`),
   **Correct priority** and **Source retrieved** (`sources` contains `expected_source`).
4. Run the evaluation. The panel shows the hit rate per metric for every change of prompt,
   model or knowledge base.

## Tracked quality indicators
| Indicator | Target | Where it shows up |
|---|---|---|
| Correct category | ≥ 90% | n8n Evaluations |
| Correct priority | ≥ 80% | n8n Evaluations |
| Expected source retrieved (RAG) | ≥ 85% | n8n Evaluations / `sources` column |
| Answers with no context | ≤ 10% | `Metrics` and the `flow_metrics` tool |
| AI × human review agreement | ≥ 85% | `priority` × `human_decision` columns |
| Positive bot feedback | ≥ 80% | `answer_feedback` table (Supabase) |

Also run `tests/test-wsl.sh` for the functional scenarios 01–10.
