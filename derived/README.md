# Derived answer sets

The data behind this study's published figures, in the smallest form that lets a reader recompute them. 3 CSVs and this README, about 240KB.

**What these are.** Derived answer sets, not run artifacts. The raw run outputs, 99 files and roughly 2MB of model text, stay out: they carry judge reasoning and per-run prose that nothing in the piece depends on. What is here is the set membership those outputs reduce to.

| file | rows | what it is |
|---|---|---|
| `good_answer_set.csv` | 186 | the denominator. Venue-query pairs judged 4 or 5 under the baseline arm by majority rule over ten runs. |
| `arm_reachability.csv` | 1,674 | the arm table. For each of the 9 arms, whether each of the 186 pairs is still reachable. |
| `a0_appearance_counts.csv` | 611 | the convergence finding. For every venue-query pair the baseline returned at all, how many of the ten runs returned it. |
| `venue ids` | | `conflated_id`, the engine's own stable identifier. Names are carried inline so no join is needed. |

## Recomputing the figures

```
python3 ../specs/verify_published.py
```

That script reads only these CSVs. No engine, no database, no network. It recomputes the 186-pair denominator, all 8 reported arm percentages, the 611-pair appearance distribution, the union series and single-run capture, and it exits non-zero if any of them disagrees with what the piece publishes.

**On its first run it failed 3 assertions, 2 of them real defects in the piece**, which is the reason it exists rather than a README paragraph claiming the same thing. The union series had been computed by taking runs in file order, making it depend on which run was first; it is now averaged over every subset of a given size. And the denominator covers 28 of the 40 benchmark queries rather than all 40, which the piece had not stated.

## What is not here

- **The split-half stability table.** It needs the per-run answer sets for every arm, which is the 1.6MB membership matrix, and that is closer to the raw outputs than to a derived set. The stability figures in the piece are therefore not recomputable here, and the piece says so rather than implying otherwise.
- **The judge quality column**, for the same reason: it needs per-run scores.
- **The engine.** Not published. So nothing here can be re-run, only re-checked.

## Venue names

Real names of publicly listed businesses, included as a decision rather than an oversight, for the reason given in the repository README. No individuals appear. Event records, which carry performer names, are excluded from all four files: the primary metric is venues only.
