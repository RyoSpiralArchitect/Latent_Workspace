# A human reading sheet for the two closed V26 comparison roles

For an unlabelled reading, open **only the [reading sheet](matched_reading/READING_SHEET.md)**.
Each of the 12 ordinary prompts appears at two common seeds. Each of the 24 groups contains
three literal answers, including truncated and unchanged answers if present. No model judged
the responses and no human ratings have been collected. A response's length and stopping
condition are observations, not judgements of prose, code correctness, or reasoning quality.

The order is chosen using only the prompt IDs and seeds; each of the six source orders is
used four times. The [position key](matched_reading/READING_KEY.json) is separate. This is
source masking for a reader, not a secret randomization or a registered human evaluation.
The [descriptive report](matched_reading/DESCRIPTIVE.json) provides all cap/EOS transitions
for original→A, original→B and A→B, plus minimum, median, maximum and total generated
tokens per category. The [manifest](matched_reading/MANIFEST.json) binds those three files.

## What changed on the matched inputs?

| Ordinary category (four prompts × two seeds) | EOS stops / 8: original / A / B | Generated tokens: original / A / B |
| --- | --- | --- |
| Code | 1 / 2 / 4 | 2,012 / 1,948 / 1,947 |
| Reasoning | 5 / 3 / 2 | 1,731 / 1,708 / 1,745 |
| Writing | 8 / 8 / 8 | 1,144 / 1,134 / 1,124 |

B and the original both stopped at EOS on 14/24 responses, but not the same 14:
four original EOS responses reached the cap in B and four original capped responses
stopped at EOS in B. All 24 prompts/seeds are retained. The cap is 256 generated tokens.

| Scored panel | Original correct | A (cut 4): correct; gained / lost | B (cut 8): correct; gained / lost |
| --- | ---: | ---: | ---: |
| Direct MMLU | 356/570 | 354; 2 / 4 | 355; 1 / 2 |
| World latent route | 47/96 | 82; 37 / 2 | 59; 25 / 13 |
| World inline route | 75/96 | 86; 13 / 2 | 81; 12 / 6 |

Gained and lost are paired against the original on the same item. World outputs use the
frozen exact-match score. The routes reuse the same 96 questions, not 192 independent
questions. The original model's latent-route replies come from V23 comparison01, read at
cut 4 only; no original outputs at cut 8 exist. Original-versus-cut-8 latent
comparisons therefore mix the effect of training with a change in read depth
(4 → 8). No G0 decision or general model ranking follows from these two roles.

## Rebuild locally

The [builder](read_triplets.py) verifies both closed role directories through the unmodified
[canonical reader](read_role.py). It requires separate terminal pins from the canonical
output host, verifies the historical original and common primary, checks the full matched
population, and only then creates the exclusive output directory. A missing or contradictory
role is an error, not a smaller sheet. Work from the repository root; `local_raw` contains
the two recovered raw role directories (not their derived reports), and `new_output` must
not already exist:

```sh
python3 -B provenance/engineering/v26_preservation_outcomes_20261203/read_triplets.py \
  "$local_raw/comparison_A" "$local_raw/comparison_B" \
  --role-a-sha256 16bed8365e36e3c652c5ad8f11be12a92966bd475a55338c7b0e4525cdf7ee5e \
  --role-b-sha256 b0fd3693e3487f22d26492f30b805d4f2661d87a0748326f0a4c63de095e4105 \
  --primary-sha256 fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218 \
  --out "$new_output"
python3 -B provenance/engineering/v26_preservation_outcomes_20261203/test_read_triplets.py -v
```

The tests use temporary synthetic role terminals, not model inference. The published sheet
is from the real closed comparison roles; SHA-256:
`4023832d205ac41105b6a9e1a79c9b46f30165a92b21c7e5483923ea90825375`.
