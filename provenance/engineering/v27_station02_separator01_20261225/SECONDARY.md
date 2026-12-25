# Additional readings of SEP01 — not a replacement gate

Written during acquisition, before reading responses. The [frozen analysis](PLAN.md)
is primary. These descriptive checks reuse exactly its 768 completions, with no
new prompts or forward calls and no labels assigned to capped continuations.

1. For one spelling, separator, question and background, put all four combinations
   of second-word assignment and queried platform side by side. How often does
   the first free token track **all four** requested lines? How often is it
   consistent instead with always taking the upper/lower fact, always saying
   the same word, or not picking a candidate? A two-way success when changing
   a fact alone can still be a fixed-row strategy. Count exact patterns, never
   assign intentions. Pair Q1/Q2 over 32 such squares (16 backgrounds × 2 forms).
   Keep previous self-selected boundaries separate. A Q1 second-word hit is
   **not** the requested answer.
2. Within an identical memory, platform, case and boundary, compare the actual
   continuation after changing only first↔second in the question. Record the
   first free divergence (including EOS), exact equality through EOS vs equality
   up to the cap, paired stops, first whole-word mentions after the prefix,
   and the mass and margin changes. No length inference beyond the fixed cap.
3. The planned four next-token spellings all start with a space. Check the
   surface independently by matching the complete word immediately following
   the assigned prefix, ignoring leading whitespace and case, but not skipping
   punctuation or explanations. Do not treat other words containing these
   letter sequences as matches. This checks a possible tokenization artifact;
   later whole-word mentions remain distinct. The last word at the cap is
   right-censored and is reported as observed text only.

If the four-way pattern appears, the important distinction is conditional
access to both address and content versus the model choosing to answer the
right ordinal **first**. It cannot establish a Workspace benefit over inline
or justify feeding the model a comma at inference.
