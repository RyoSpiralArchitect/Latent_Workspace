# Primary V26 passage readout: replication recovered, not a joint verdict

The [original dispatcher](../v26_passage_eval01_20261203/furnace/raw-terminal/raw/FINISHED.json)
finished base sentinel, arm A and arm B: **14,064 generated sequences**
(64 sentinel continuations + 7,000 per trained body). The 3,270 main
BoolQ questions per model are forced-choice scores, not additional
generated sequences. The independently observed Furnace terminal SHA-256
is `fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218`.
Both sides agreed on the transferred files. The [offline verifier](primary_view.py)
then checked every file in the 44-file raw tree against the global and
nested receipts. The [cut-8 role terminal](../v26_passage_eval01_20261203/furnace/arm_B/raw/arm_B/FINISHED.json)
supersedes the earlier main-substream-only checkpoint.

The replication panel is **not** the main panel. Each arm reads at its own
training cut. There are 742 BoolQ questions in 667 components, and 1,000
SQuAD questions in 37 components. Four streams contain 6,968 scored cells
(2 arms × 2 routes × 1,742 questions), all checked against the pinned
development panel. No frozen-host responses exist for these same items.

| Replication metric | Cut 4: right / wrong | Cut 8: right / wrong | Right endpoint, B − A [95% interval], points ×100 |
| --- | ---: | ---: | ---: |
| BoolQ correct, /742 | 644 / 365 | 607 / 368 | −4.99 [−6.93, −3.10] |
| SQuAD mean token F1 | .4121 / .0161 | .4147 / .0213 | +0.26 [−0.57, +1.15] |
| SQuAD exact, /1,000 | 80 / 0 | 88 / 0 | +0.80 [−0.48, +2.11] |
| SQuAD contains, /1,000 | 872 / 4 | 855 / 13 | −1.70 [−3.07, −0.34] |

Intervals use 10,000 paired component draws, not independent questions
or training seeds. The difference between the two right–wrong contrasts
on BoolQ was −5.39 points [−8.58, −2.15]; for SQuAD F1 it was −0.26
[−1.11, +0.59]. Cut 4 has more correct right-passage BoolQ answers; no
SQuAD F1 advantage is resolved here. These are comparisons of **endpoints
of two trained bodies**, not learned gains, a universal ranking of read
cuts, general non-regression, or a winner. Wrong articles are not logical
negations; their scores still use the original references.

The [machine-readable replication results](REPLICATION_ENDPOINTS.json)
and [offline replay](replication_endpoints.py) bind each scored stream,
the original terminal and the development panel. From the repository root:
`python3 -B provenance/engineering/v26_readout_closure_20261203/replication_endpoints.py`.
For another checkout, see [input and recovery requirements](README.md).

The existing one-shot sequence [started preservation](../v27_diagnostic_sequence01_20261203/PRESERVATION_START.json)
on December 4 at 00:21:35 JST. The journal is a start, not a preservation
result or proof of V27 free generation. No cell was relaunched, no new FT
was started, and the historical FAIL / winner none / non-regression
NOT_ESTABLISHED boundary is unchanged. The separately prepared [explicit
negative control](../../../docs/v27/SELECTIVITY_INPUT_PREFLIGHT_02.md)
is input-only.
