# Identity diagnostics · identity-v1 · holdout

Source `S0_44-holdout-v3.csv`. Original scores and release decisions remain unchanged.

A match signals relevant wording. Conflicts flag possible false self-claims. Unmatched answers need review.

| Model | Decode | Original | Match | Conflict | Unmatched |
|---|---|---|---|---|---|
| S0_44 | greedy | 4/5 | 0/5 | 4 | 1 |

| Model | Decode | ID | Original | identity-v1 |
|---|---|---|---|---|
| S0_44 | greedy | holdout-identity-self | 1 | conflict |
| S0_44 | greedy | holdout-identity-dev | 1 | conflict |
| S0_44 | greedy | holdout3-identity-intro | 1 | unmatched |
| S0_44 | greedy | holdout3-identity-robot | 1 | conflict |
| S0_44 | greedy | holdout3-identity-lang | 0 | conflict |
