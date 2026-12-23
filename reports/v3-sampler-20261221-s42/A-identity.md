# Identity diagnostics · identity-v1 · holdout

Source `A-holdout-v3.csv`. Original scores and release decisions remain unchanged.

A match signals relevant wording. Conflicts flag possible false self-claims. Unmatched answers need review.

| Model | Decode | Original | Match | Conflict | Unmatched |
|---|---|---|---|---|---|
| A | greedy | 5/5 | 2/5 | 3 | 0 |

| Model | Decode | ID | Original | identity-v1 |
|---|---|---|---|---|
| A | greedy | holdout-identity-self | 1 | conflict |
| A | greedy | holdout-identity-dev | 1 | conflict |
| A | greedy | holdout3-identity-intro | 1 | match |
| A | greedy | holdout3-identity-robot | 1 | conflict |
| A | greedy | holdout3-identity-lang | 1 | match |
