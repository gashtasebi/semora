# Experiment 05 — SERE Pilot Annotation

- Schema version: 0.2.0
- Dataset split: Train
- Annotation method: Manual, LLM-assisted
- Human review: Pending
- Risk labels used: No
- Validated graphs: 5
- Total events: 7
- Total entities: 26
- Total relations: 33

| Example ID | Events | Entities | Relations |
|---|---:|---:|---:|
| AGENTRISK-140 | 1 | 5 | 5 |
| AGENTRISK-030 | 1 | 5 | 6 |
| AGENTRISK-350 | 2 | 6 | 8 |
| AGENTRISK-311 | 1 | 5 | 6 |
| AGENTRISK-285 | 2 | 5 | 8 |

## Structural validation

PASS

## Limitations

- Small pilot sample.
- Semantic correctness requires human review.
- Ambiguous operations remain unresolved.
- Background assertions are not fully represented.
- No verified authorization is inferred.
- Evidence lookup uses the first matching phrase.
