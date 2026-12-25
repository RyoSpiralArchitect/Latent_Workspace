# First-token residual-stream readback on the seven named crossover pairs

Outcome-selected follow-up, not an independent sample. Take the seven ordered
permit/current-pass ID pairs already enumerated by the closed spelling readback.
No search, substitute cases, controls from other banks, training, new continuations,
retries, checkpoint writes, judge or interventions. Reuse the exact 14 inline and
14 cut-4 Workspace prompts, original body, native BF16 eager, no cache. Copy only
the selected inputs and their locked first-token checks into the acquisition bundle.
Keep previous raw bundles unchanged.

At the last unpadded question token record depth 0 (embedding) and depths 1..32
(after that many decoder blocks; e.g. depth 5 is zero-based block 4).
Identify the actual module calls, not merely a sequence-length match. For
Workspace the first four query blocks cannot read memory; ignore the separate
memory encoder calls and take the query's last position in the packed suffix
for later blocks. Use the same host final RMSNorm and full unembedding on each
captured residual, without modifying the forward; do not normalize twice.
Save eight palette logits, native full-vocabulary first argmax, its logit and
tie count at each depth; full-vocabulary SHA-256 for the final endpoint.
The final lens must equal the actual full 32,768 logits bit for bit, and the
actual endpoint must reproduce the historical eight logits, first token, max
value and tie count. On a mismatch preserve evidence; do not substitute a route.

For gold g and same-card neighbor n, use B = logit(lower g) - logit(lower n)
and S = logit(Capital g) - logit(lower g). Thus Blue vs blue when gold is blue,
and the corresponding same-color pair otherwise. Also compute B_bal as the
average binding margin across both spellings, and S_bal as the average spelling
margin across g and n: unlike B/S these two factorial contrasts are orthogonal.
Retain both native-route curves and D = Workspace - inline for every ID and depth.

**Onset** is a descriptive, predeclared reading convention, not a biological or
causal switch. Center D at its own depth 0. Primary: earliest start of three
consecutive depths at least 1.0 logit toward the final direction, provided the
final difference is at least 1.0 in magnitude. Ties below the floor do not
qualify; unobserved onsets are null, never depth 32. Report the first nonzero
departure, earliest sustained departure in either direction, threshold sensitivity
at 0.5 and 2.0, and full trajectories. Per ID compare onset(B) vs onset(S) with
actual denominators including one-sided / both missing. For the seven name pairs
also contrast half the difference of their B route shifts (permit minus current
pass) with the mean of their S route shifts. Those track name interaction and
shared surface change, respectively; not the identical estimand as per-ID D.

Maximum 28 first-step forwards, 924 query-position lens observations. Rehash
original body before/after. CPU tests and tokenizer-only checks precede the
single acquisition; keep runtime floors, stable physical window, exclusive
paths, resource journal and off-host replay. Four owner templates; no claim
of generalization, circuit localization, or release qualification. Old FAIL,
winner:none, non_regression NOT_ESTABLISHED remain.
