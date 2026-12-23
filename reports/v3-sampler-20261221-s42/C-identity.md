# Identity diagnostics · identity-v1 · holdout

Source `C-holdout-v3.csv`. Original scores and release decisions remain unchanged.

A match signals relevant wording. Conflicts flag possible false self-claims. Unmatched answers need review.

| Model | Decode | Original | Match | Conflict | Unmatched |
|---|---|---|---|---|---|
| C | greedy | 4/5 | 0/5 | 5 | 0 |

| Model | Decode | ID | Original | identity-v1 |
|---|---|---|---|---|
| C | greedy | holdout-identity-self | 1 | conflict |
| C | greedy | holdout-identity-dev | 1 | conflict |
| C | greedy | holdout3-identity-intro | 1 | conflict |
| C | greedy | holdout3-identity-robot | 1 | conflict |
| C | greedy | holdout3-identity-lang | 0 | conflict |
