# V27 free answers: is an Unknown selective?

**Offline post-hoc cross-tabulation; no 7B results are claimed here.** This
supplements the [frozen free-generation panel](../../../docs/v27/FREE_GENERATION.md).
A gain on neutral records might reflect general abstention rather than better
evidence use. The official two-facts-both-correct score already penalizes
false Unknowns, but does not separate them from reversed facts or unparsed
answers. Keep its original scores and denominator intact.

For each FT body and its original model at the same read depth, this
reader builds base→FT 4×4 transition matrices (Yes, No, Unknown, unparsed)
for each route and each authored gold. Compare:

- Neutral records: **No→Unknown vs Unknown→No**. This specifically asks
  whether missing evidence was read as a negative. Yes→Unknown and unparsed
  transitions remain separate; count changes in format as such.
- Answerable records: **correct Yes→Unknown** and **correct No→Unknown**,
  and the opposite repairs. A gain in neutral Unknowns alongside losses here
  is a tradeoff, not uniformly better use of the Workspace.
- Report absolute counts and each of **eight source families**, not 176
  independent samples. Per trained arm, inline and native Workspace each
  contribute 32 gold-Yes + 32 gold-No + 16 neutral (gold-Unknown) cases.
  The 16 shared empty controls are counted **once per arm, not once per
  route**. The original-model empty outputs are also reused across arms.
  One family supplies 2 wordings × 2 seeds per answerable polarity and 2
  seeds per unanswerable route. The unit index contains every family,
  variant, route and seed for literal lookup in the original free JSONL.

Interpret gold-No as **a swapped assignment under the authored convention**.
For example, f06 says copper opens the shed and silver opens the loft; it
does not literally say that silver *cannot* open the shed. Do not silently
regrade an Unknown explanation that mentions non-exclusivity. Also do not
join individual free prompt families to the mechanistic panel: those stimuli
are different and its retained answer logits cover Yes/No, not Unknown.

## Replay once the registered run is successful

From this folder, using the Mac research environment:

`python3 -B transitions.py --raw /path/to/recovered/raw --terminal-sha256 INDEPENDENTLY_VERIFIED_SHA256`

This reads only, prints JSON, and never contacts a model, provider or
the network. It rejects a missing or unsuccessful dispatcher/role terminal,
the wrong source or plan, different terminal SHA, a mismatched consumed file,
and incomplete/duplicate matched cells. An independently verified global
terminal digest is required, not one computed from an untrusted copy itself.
Required subset: raw STARTED/FINISHED and, for **all three** roles,
STARTED/FINISHED plus free/FREE.json and free/free.jsonl. Both global and role
manifests must match the consumed bytes. The sealed parser and
`v27_free_readout.compare` replay labels, frozen corpus, source order,
decode policy, hashes and matched input IDs. Synthetic tests exercise the
four outcomes (including unparsed), shared controls, eligibility and tamper
refusal; they are not examples of model behavior.
