# V27: read one closed diagnostic role

Which families followed both opposing facts, and did an irrelevant record also move
the answer? This offline reader answers those questions for **one** completed V27
diagnostic body. It requires neither another body nor a completed dispatcher. This
directory contains a reader and synthetic tests, **not a 7B observation**.

From this directory, point at an unmodified copy of the **whole role directory**:

```sh
python3 -B read.py --role-dir /path/to/raw/base --role base \
  --role-terminal-sha256 "$INDEPENDENT_ROLE_SHA256"
```

Use the SHA-256 of that role's `FINISHED.json` confirmed independently at its
source (or in an independently authenticated dispatcher manifest). Computing the
pin from the same untrusted copy does not establish custody. For the trained
roles use `raw/arm_A` or `raw/arm_B` and the corresponding role and pin.
Missing or unclosed roles are **unavailable**; do not run on a live prefix.
The default prints tables; `--format json` prints lossless values and file identities.
Both use stdout only. Use the repository's existing Python environment. Imports
expose historical scoring functions, but this command never loads parameters,
starts a model, evaluates a forward, accesses a provider, or dispatches a run.

## How to read the tables

- **Untreated, restricted-choice endpoint.** For each of eight mechanistic
  families, both opposing relevant cases must give the correct candidate answer.
  The margin is yes minus no; the historical scorer chooses yes only for a strictly
  positive margin, so a tie maps to no. Inline and workspace have separate results.
  Wrong-record workspace shows two margins and their signed difference
  (yes-like minus no-like). It has **no gold answer** and no right/wrong grade.
  A positive gap alone need not flip either candidate prediction. These logits
  do not measure the probability of saying Unknown.
- **Actual residual interchange.** For each registered boundary the official
  replay aggregates eight family-level effects: half the difference of the
  opposing fact-direction shifts, plus the two right-donor → wrong-recipient
  shifts. Every shift is the patched minus untreated recipient's margin at the
  same cut/family. An intermediate patch is causal only for this target/residual
  intervention. Block 32 is an expected donor-recovery **positive control**;
  it does not localize where selectivity originated. The lens is descriptive,
  not a patch.
- **Sampled free answers.** The display shows absolute Yes/No/Unknown/unparsed
  counts for each authored gold and route, both pooled and separately by free
  family. A free “both” unit is one opposite-fact pair at the same wording and
  seed: four pairs/family/route, 32 across eight families. Gold-No follows the
  frozen assignment-swap convention; it is not a new human grading decision.
  Nonmatching starting labels remain unparsed. The inline and empty routes
  have no cut and are counted once; the base workspace routes at cuts 4 and 8
  never overwrite each other. All ordinary sequences are authenticated and
  replayed, but this report gives them no writing or general-capability score.
  The free and mechanism families are distinct stimulus banks, not pairable IDs.

## Eligibility and limits

The role SHA authenticates the terminal. The reader matches the entire recursive
file manifest before and after replay, rejects links, and checks STARTED's plan and
source proof against `0a1ae6cc3d50de08c039a658f41ad4c83e0d7748`. Two limits: the
manifest walk uses `Path.rglob`, which silently skips directories it cannot list, so
"entire" and "rejects links" hold only for listable directories; and each file is
hashed and then reopened for parsing, so files swapped between the two reads and
restored within about a second could be parsed without being the hashed bytes. Run
it on a role directory no one else can write to. The pinned
871-entry source map is canonical JSON (sorted keys, compact separators) over SHA-256
of each historical source file under the original identity() path set. The
source-map test independently recreates it from the local Git object.

Nested free/mech summaries must agree with their role-level copies. The
[official free reader](../../../scripts/v27_free_readout.py) replays the planned
ordered rows, strict starting-label scorer, sampling and stop/token census.
The [official mech reader](../../../scripts/v27_mech_readout.py) recomputes the
summary after checking all eight untreated conditions, lens boundaries, exact
4-boundary × 6-direction patch cells, shift arithmetic and terminal donor
identity for every family/cut. Budgets are 328 free sequences / 864 mechanistic
forwards for base, or 248 / 432 for each trained body. The reader verifies hashes
and numerical identities in saved observations; it does not independently
rerun tensor identities or reconstruct the tokenizer. The authenticated role's
recorded preservation predecessor hash is displayed as such, not as a new audit
of the entire predecessor or its qualifications.

No cross-model effect, G0 result, winner, transfer, or general non-regression
follows from this snapshot. After all roles close, use the registered paired
assembler and the [paired answerability analysis](../v27_answerability_posthoc_20261203/README.md).
Do not rerun inference to populate a missing table.

To exercise the full synthetic roles and corruption/refusal cases locally:

```sh
python3 -B -m pytest -p no:cacheprovider -q test_read.py
```
