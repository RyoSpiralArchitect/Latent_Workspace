# Paired counts · Booth-01

O is original, I and W are **teaching** paths. Read paths are spelled out. Counts are matched within a row. Subsets and diagnostics overlap; never add them as trials. Each +/− cell is gains and losses of the destination relative to the source.

## Eight answers, sixteen answers and stronger controls

Bare = the requested word in either permitted spelling, alone and ended. The first two rows per read require two edited and six stable answers respectively. Assignment pairs require two complete units, one per mapping. 34, 9 and 523 are fixed by O.

| Read | Event | n | O / I / W | O → I | O → W | I → W |
| --- | --- | --- | --- | --- | --- | --- |
| inline | Edited targets | 256 | 156 / 165 / 159 | +9 / −0 | +5 / −2 | +0 / −6 |
| inline | Stable answers | 256 | 54 / 106 / 98 | +52 / −0 | +44 / −0 | +1 / −9 |
| inline | All eight | 256 | 37 / 76 / 65 | +39 / −0 | +29 / −1 | +1 / −12 |
| inline | All sixteen | 128 | 0 / 1 / 1 | +1 / −0 | +1 / −0 | +0 / −0 |
| inline | All eight · fixed | 34 | 4 / 9 / 7 | +5 / −0 | +3 / −0 | +0 / −2 |
| inline | All sixteen · fixed | 9 | 0 / 1 / 1 | +1 / −0 | +1 / −0 | +0 / −0 |
| inline | All eight starts | 256 | 37 / 76 / 65 | +39 / −0 | +29 / −1 | +1 / −12 |
| inline | All sixteen starts | 128 | 0 / 1 / 1 | +1 / −0 | +1 / −0 | +0 / −0 |
| inline | Single question · both assignments | 1024 | 426 / 569 / 543 | +145 / −2 | +121 / −4 | +5 / −31 |
| inline | Single question · fixed | 523 | 239 / 323 / 308 | +86 / −2 | +72 / −3 | +4 / −19 |
| inline | Single question · all four layouts | 512 | 89 / 162 / 151 | +73 / −0 | +64 / −2 | +3 / −14 |
| inline | Direct · eight | 256 | 105 / 167 / 151 | +62 / −0 | +49 / −3 | +0 / −16 |
| inline | Direct · sixteen | 128 | 30 / 63 / 55 | +33 / −0 | +27 / −2 | +0 / −8 |
| workspace | Edited targets | 256 | 171 / 198 / 199 | +29 / −2 | +30 / −2 | +1 / −0 |
| workspace | Stable answers | 256 | 104 / 141 / 151 | +45 / −8 | +50 / −3 | +11 / −1 |
| workspace | All eight | 256 | 73 / 106 / 116 | +40 / −7 | +45 / −2 | +11 / −1 |
| workspace | All sixteen | 128 | 8 / 13 / 18 | +7 / −2 | +10 / −0 | +5 / −0 |
| workspace | All eight · fixed | 34 | 13 / 19 / 19 | +6 / −0 | +6 / −0 | +0 / −0 |
| workspace | All sixteen · fixed | 9 | 0 / 1 / 1 | +1 / −0 | +1 / −0 | +0 / −0 |
| workspace | All eight starts | 256 | 87 / 112 / 117 | +27 / −2 | +32 / −2 | +6 / −1 |
| workspace | All sixteen starts | 128 | 11 / 15 / 18 | +4 / −0 | +7 / −0 | +3 / −0 |
| workspace | Single question · both assignments | 1024 | 651 / 753 / 772 | +114 / −12 | +128 / −7 | +22 / −3 |
| workspace | Single question · fixed | 523 | 391 / 442 / 451 | +54 / −3 | +60 / −0 | +10 / −1 |
| workspace | Single question · all four layouts | 512 | 204 / 275 / 284 | +72 / −1 | +82 / −2 | +11 / −2 |
| workspace | Direct · eight | 256 | 115 / 151 / 158 | +41 / −5 | +46 / −3 | +7 / −0 |
| workspace | Direct · sixteen | 128 | 37 / 60 / 64 | +25 / −2 | +27 / −0 | +4 / −0 |

Control coverage after training is reported separately. It does not redefine the rows above.

| Complete controls | n | O / I / W | O → I | O → W | I → W |
| --- | --- | --- | --- | --- | --- |
| 24 questions | 256 | 34 / 122 / 118 | +88 / −0 | +85 / −1 | +7 / −11 |
| 48 questions | 128 | 9 / 43 / 41 | +34 / −0 | +33 / −1 | +3 / −5 |
| Single exchange | 1024 | 523 / 832 / 822 | +312 / −3 | +303 / −4 | +10 / −20 |

## Direction, vocabulary and order

Each cell is O / I / W. Group 0: Alice and David; group 1: Lucy and Henry. Assignment is the visitor-to-letter mapping. Order bits: name and fact reversal, respectively. Every row except the last two is the same eight-answer test on a subset.

| Subset | n | Inline | Workspace | W−I interaction, count |
| --- | --- | --- | --- | --- |
| Group 0 | 128 | 18 / 44 / 40 | 47 / 56 / 65 | 13 |
| Group 1 | 128 | 19 / 32 / 25 | 26 / 50 / 51 | 8 |
| Assignment 0 | 128 | 17 / 36 / 27 | 41 / 52 / 59 | 16 |
| Assignment 1 | 128 | 20 / 40 / 38 | 32 / 54 / 57 | 5 |
| Order 00 | 64 | 6 / 21 / 18 | 24 / 37 / 40 | 6 |
| Order 01 | 64 | 17 / 22 / 19 | 22 / 27 / 27 | 3 |
| Order 10 | 64 | 7 / 17 / 15 | 10 / 26 / 28 | 4 |
| Order 11 | 64 | 7 / 16 / 13 | 17 / 16 / 21 | 8 |
| Sixteen · group 0 | 64 | 0 / 1 / 1 | 6 / 5 / 9 | 4 |
| Sixteen · group 1 | 64 | 0 / 0 / 0 | 2 / 8 / 9 | 1 |

## Ordinal pairs on the same display

Each row shows O / I / W. The layout is the row of the visitor followed by the row of the requested booth, upper 0 and lower 1. Q1 and Q2 ask for the first and second word. The weaker margin is the lesser of the two log-summed spelling gaps against the adjacent word. A positive gap need not win the whole vocabulary.

| Read | Layout | n | Q1 bare | Q2 bare | Both bare | Both starts | Same first ID | Median weaker gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| inline | all | 1024 | 757 / 826 / 814 | 592 / 723 / 695 | 455 / 593 / 563 | 455 / 593 / 563 | 488 / 339 / 376 | 0.375 / 1.503 / 1.124 |
| inline | 00 | 256 | 246 / 251 / 250 | 184 / 209 / 196 | 174 / 204 / 190 | 174 / 204 / 190 | 82 / 52 / 66 | 2.75 / 2.856 / 2.124 |
| inline | 01 | 256 | 253 / 256 / 255 | 93 / 109 / 104 | 90 / 109 / 103 | 90 / 109 / 103 | 165 / 147 / 153 | -2.994 / -1.283 / -1.31 |
| inline | 10 | 256 | 28 / 69 / 63 | 122 / 179 / 172 | 24 / 60 / 57 | 24 / 60 / 57 | 157 / 104 / 114 | -1.283 / 0.631 / 0.157 |
| inline | 11 | 256 | 230 / 250 / 246 | 193 / 226 / 223 | 167 / 220 / 213 | 167 / 220 / 213 | 84 / 36 / 43 | 2.224 / 2.308 / 2.123 |
| workspace | all | 1024 | 754 / 857 / 868 | 877 / 907 / 918 | 620 / 740 / 762 | 645 / 748 / 763 | 346 / 268 / 259 | 1.397 / 1.999 / 2.124 |
| workspace | 00 | 256 | 230 / 249 / 250 | 255 / 253 / 256 | 229 / 246 / 250 | 244 / 249 / 250 | 12 / 7 / 6 | 4.338 / 3.573 / 3.512 |
| workspace | 01 | 256 | 238 / 253 / 253 | 136 / 167 / 171 | 128 / 164 / 168 | 131 / 164 / 168 | 125 / 92 / 88 | 0.125 / 0.943 / 1.124 |
| workspace | 10 | 256 | 73 / 112 / 119 | 253 / 253 / 256 | 73 / 109 / 119 | 80 / 112 / 119 | 146 / 136 / 135 | -2.638 / -0.875 / -0.496 |
| workspace | 11 | 256 | 213 / 243 / 246 | 233 / 234 / 235 | 190 / 221 / 225 | 190 / 223 / 226 | 63 / 33 / 30 | 1.625 / 2.117 / 2.243 |

Q1 +/− with Q2 protected counts only 01→11 and 11→01; Q2 protected means correct on both. Trade counts 01→10 / 10→01, separately. Last column includes **all** Q2 losses. The full 4×4 transitions including unchanged wrong pairs are in [ORDINAL](analysis/ORDINAL.json).

| Read | Layout | Pair | Q1 +/−, Q2 protected | Q2 +/−, Q1 protected | Trade | All Q2 losses |
| --- | --- | --- | --- | --- | --- | --- |
| inline | 00 | O → I | +5 / −0 | +25 / −0 | 0 / 0 | 0 |
| inline | 00 | O → W | +4 / −0 | +13 / −1 | 0 / 0 | 1 |
| inline | 00 | I → W | +0 / −1 | +0 / −13 | 0 / 0 | 13 |
| inline | 01 | O → I | +3 / −0 | +17 / −1 | 0 / 0 | 1 |
| inline | 01 | O → W | +2 / −0 | +16 / −5 | 0 / 0 | 5 |
| inline | 01 | I → W | +0 / −1 | +2 / −7 | 0 / 0 | 7 |
| inline | 10 | O → I | +25 / −0 | +3 / −0 | 0 / 0 | 0 |
| inline | 10 | O → W | +22 / −0 | +3 / −0 | 0 / 0 | 0 |
| inline | 10 | I → W | +1 / −4 | +0 / −0 | 0 / 0 | 7 |
| inline | 11 | O → I | +20 / −0 | +35 / −2 | 0 / 0 | 2 |
| inline | 11 | O → W | +16 / −0 | +31 / −1 | 0 / 0 | 1 |
| inline | 11 | I → W | +0 / −4 | +2 / −5 | 0 / 0 | 5 |
| workspace | 00 | O → I | +20 / −1 | +1 / −3 | 0 / 0 | 3 |
| workspace | 00 | O → W | +21 / −1 | +1 / −0 | 0 / 0 | 0 |
| workspace | 00 | I → W | +2 / −1 | +3 / −0 | 0 / 0 | 0 |
| workspace | 01 | O → I | +5 / −0 | +31 / −0 | 0 / 0 | 0 |
| workspace | 01 | O → W | +5 / −0 | +35 / −0 | 0 / 0 | 0 |
| workspace | 01 | I → W | +0 / −0 | +4 / −0 | 0 / 0 | 0 |
| workspace | 10 | O → I | +35 / −0 | +0 / −2 | 1 / 0 | 3 |
| workspace | 10 | O → W | +43 / −0 | +0 / −0 | 0 / 0 | 0 |
| workspace | 10 | I → W | +8 / −1 | +3 / −0 | 0 / 0 | 0 |
| workspace | 11 | O → I | +30 / −0 | +8 / −7 | 0 / 0 | 7 |
| workspace | 11 | O → W | +33 / −0 | +9 / −7 | 0 / 0 | 7 |
| workspace | 11 | I → W | +3 / −0 | +2 / −1 | 0 / 0 | 1 |

## From a correct first ID to an answer that stops

Printed means the exact case in the register. Immediate stops are shown with their own denominators: all non-EOS starts and actual right starts. Ties are retained. A capped reply is a miss, with eventual stopping unknown.

| Read | Task | Body | n | Right start | Printed start | Bare | Printed bare | EOS / starts | EOS / right | Ties | Caps |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| inline | link | O | 1024 | 1024 | 1024 | 1024 | 1024 | 1024/1024 | 1024/1024 | 0 | 0 |
| inline | link | I | 1024 | 1024 | 1024 | 1024 | 1024 | 1024/1024 | 1024/1024 | 0 | 0 |
| inline | link | W | 1024 | 1024 | 1024 | 1024 | 1024 | 1024/1024 | 1024/1024 | 0 | 0 |
| inline | direct | O | 2048 | 1808 | 1716 | 1808 | 1716 | 2046/2048 | 1808/1808 | 21 | 1 |
| inline | direct | I | 2048 | 1910 | 1909 | 1910 | 1909 | 2048/2048 | 1910/1910 | 10 | 0 |
| inline | direct | W | 2048 | 1887 | 1883 | 1885 | 1883 | 2046/2048 | 1885/1887 | 8 | 0 |
| inline | composed | O | 2048 | 1349 | 1325 | 1349 | 1325 | 1865/2048 | 1349/1349 | 12 | 29 |
| inline | composed | I | 2048 | 1549 | 1548 | 1549 | 1548 | 2035/2048 | 1549/1549 | 13 | 3 |
| inline | composed | W | 2048 | 1509 | 1507 | 1509 | 1507 | 2029/2048 | 1509/1509 | 24 | 6 |
| workspace | link | O | 1024 | 953 | 953 | 777 | 777 | 777/1024 | 777/953 | 2 | 47 |
| workspace | link | I | 1024 | 1024 | 1024 | 1024 | 1024 | 1024/1024 | 1024/1024 | 0 | 0 |
| workspace | link | W | 1024 | 1024 | 1024 | 1024 | 1024 | 1024/1024 | 1024/1024 | 0 | 0 |
| workspace | direct | O | 2048 | 1794 | 1638 | 1794 | 1638 | 2048/2048 | 1794/1794 | 30 | 0 |
| workspace | direct | I | 2048 | 1890 | 1888 | 1888 | 1886 | 2046/2048 | 1888/1890 | 14 | 0 |
| workspace | direct | W | 2048 | 1898 | 1898 | 1898 | 1898 | 2048/2048 | 1898/1898 | 8 | 0 |
| workspace | composed | O | 2048 | 1666 | 1639 | 1631 | 1604 | 1995/2048 | 1631/1666 | 17 | 3 |
| workspace | composed | I | 2048 | 1772 | 1772 | 1764 | 1764 | 2040/2048 | 1764/1772 | 9 | 0 |
| workspace | composed | W | 2048 | 1787 | 1787 | 1786 | 1786 | 2047/2048 | 1786/1787 | 12 | 0 |

Counts below are at fixed read path. Stable right starts means **both** bodies started on the right word in either case. Bare gains or losses within this set describe changes after a correct start, not an intervention that fixes the first ID.

| Read | Task | Pair | Start +/− | Bare +/− | Stable right starts | Bare +/− in set | Text changed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| inline | link | O → I | +0 / −0 | +0 / −0 | 1024 | +0 / −0 | 0 |
| inline | link | O → W | +0 / −0 | +0 / −0 | 1024 | +0 / −0 | 0 |
| inline | link | I → W | +0 / −0 | +0 / −0 | 1024 | +0 / −0 | 0 |
| inline | direct | O → I | +103 / −1 | +103 / −1 | 1807 | +0 / −0 | 201 |
| inline | direct | O → W | +81 / −2 | +81 / −4 | 1806 | +0 / −2 | 179 |
| inline | direct | I → W | +0 / −23 | +0 / −25 | 1887 | +0 / −2 | 26 |
| inline | composed | O → I | +203 / −3 | +203 / −3 | 1346 | +0 / −0 | 375 |
| inline | composed | O → W | +167 / −7 | +167 / −7 | 1342 | +0 / −0 | 348 |
| inline | composed | I → W | +5 / −45 | +5 / −45 | 1504 | +0 / −0 | 62 |
| workspace | link | O → I | +71 / −0 | +247 / −0 | 953 | +176 / −0 | 247 |
| workspace | link | O → W | +71 / −0 | +247 / −0 | 953 | +176 / −0 | 247 |
| workspace | link | I → W | +0 / −0 | +0 / −0 | 1024 | +0 / −0 | 0 |
| workspace | direct | O → I | +101 / −5 | +101 / −7 | 1789 | +0 / −2 | 264 |
| workspace | direct | O → W | +110 / −6 | +110 / −6 | 1788 | +0 / −0 | 273 |
| workspace | direct | I → W | +12 / −4 | +14 / −4 | 1886 | +2 / −0 | 20 |
| workspace | composed | O → I | +113 / −7 | +147 / −14 | 1659 | +35 / −7 | 209 |
| workspace | composed | O → W | +129 / −8 | +163 / −8 | 1658 | +35 / −0 | 217 |
| workspace | composed | I → W | +18 / −3 | +25 / −3 | 1769 | +7 / −0 | 33 |

## Visitor lookup

Each cell is O / I / W, out of 128. Upper and lower mean the visitor line, not the fact line.

| Visitor | Row | Inline start | Inline bare | Workspace start | Workspace bare |
| --- | --- | --- | --- | --- | --- |
| Alice | upper | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |
| Alice | lower | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |
| David | upper | 128 / 128 / 128 | 128 / 128 / 128 | 118 / 128 / 128 | 9 / 128 / 128 |
| David | lower | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |
| Lucy | upper | 128 / 128 / 128 | 128 / 128 / 128 | 67 / 128 / 128 | 0 / 128 / 128 |
| Lucy | lower | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |
| Henry | upper | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |
| Henry | lower | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 | 128 / 128 / 128 |

## Why the first word can be wrong

Composed first-word questions only. O / I / W, out of 256 per row. ‘Sibling’ is the right booth but slot two; ‘other booth’ includes both slots. Name and letter are starts outside the four words. The off-pair mass includes these and **all** other vocabulary IDs except the two words of the target booth in both cases.

| Read | Layout | Target | Sibling | Other booth | Name | Letter | Remaining | Mean off-pair |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| inline | 00 | 246 / 251 / 250 | 10 / 5 / 6 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.0006 / 0.0008 / 0.0009 |
| inline | 01 | 253 / 256 / 255 | 3 / 0 / 1 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.0009 / 0.0017 / 0.0016 |
| inline | 10 | 28 / 69 / 63 | 43 / 44 / 44 | 0 / 0 / 0 | 96 / 66 / 66 | 89 / 77 / 83 | 0 / 0 / 0 | 0.7164 / 0.5592 / 0.5746 |
| inline | 11 | 230 / 250 / 246 | 26 / 6 / 10 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.003 / 0.0042 / 0.004 |
| workspace | 00 | 245 / 249 / 250 | 11 / 7 / 6 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.0032 / 0.0042 / 0.0039 |
| workspace | 01 | 251 / 253 / 253 | 5 / 3 / 3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.0051 / 0.0072 / 0.0056 |
| workspace | 10 | 80 / 112 / 119 | 146 / 136 / 135 | 0 / 0 / 0 | 0 / 0 / 0 | 30 / 8 / 2 | 0 / 0 / 0 | 0.1102 / 0.0496 / 0.0347 |
| workspace | 11 | 213 / 243 / 246 | 43 / 13 / 10 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0.0024 / 0.0057 / 0.0055 |

## Same-body arithmetic · no extra generation

The four selector columns use observed correctness in hindsight. They choose one of the two recorded replies per entire unit, display, repeated visitor–ordinal query or individual reply. The last column instead counts units with at least one error shared by both first-ID choices (not necessarily the same wrong ID).

| Body | Bare test | n | Inline | Workspace | Unit | Display | Query | Reply | Start impossible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| O | edit · all | 256 | 37 | 73 | 87 | 96 | 116 | 119 | 136 |
| O | edit · controlled | 34 | 4 | 13 | 13 | 15 | 17 | 17 | 16 |
| O | assignment · all | 128 | 0 | 8 | 8 | 10 | 10 | 11 | 116 |
| O | assignment · controlled | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| I | edit · all | 256 | 76 | 106 | 124 | 127 | 131 | 134 | 118 |
| I | edit · controlled | 34 | 9 | 19 | 21 | 21 | 24 | 25 | 9 |
| I | assignment · all | 128 | 1 | 13 | 14 | 17 | 18 | 22 | 104 |
| I | assignment · controlled | 9 | 1 | 1 | 2 | 3 | 4 | 4 | 5 |
| W | edit · all | 256 | 65 | 116 | 129 | 134 | 138 | 141 | 115 |
| W | edit · controlled | 34 | 7 | 19 | 21 | 21 | 23 | 24 | 10 |
| W | assignment · all | 128 | 1 | 18 | 19 | 22 | 22 | 26 | 102 |
| W | assignment · controlled | 9 | 1 | 1 | 2 | 3 | 3 | 3 | 6 |

The arithmetic mean uses all first logits, not labels. It is not a recorded answer and has no continuation. New means both existing paths missed, but the mean was right. Each +/− column compares the mean to the named path, at fixed weights.

| Body | Question | n | Inline | Workspace | Mean | New | vs inline | vs Workspace | Mean ties |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| O | link | 1024 | 1024 | 953 | 1024 | 0 | +0 / −0 | +71 / −0 | 0 |
| O | direct | 2048 | 1808 | 1794 | 1818 | 0 | +55 / −45 | +68 / −44 | 11 |
| O | composed | 2048 | 1349 | 1666 | 1565 | 18 | +231 / −15 | +73 / −174 | 7 |
| I | link | 1024 | 1024 | 1024 | 1024 | 0 | +0 / −0 | +0 / −0 | 0 |
| I | direct | 2048 | 1910 | 1890 | 1922 | 0 | +31 / −19 | +55 / −23 | 2 |
| I | composed | 2048 | 1549 | 1772 | 1718 | 16 | +184 / −15 | +58 / −112 | 8 |
| W | link | 1024 | 1024 | 1024 | 1024 | 0 | +0 / −0 | +0 / −0 | 0 |
| W | direct | 2048 | 1887 | 1898 | 1919 | 0 | +45 / −13 | +47 / −26 | 5 |
| W | composed | 2048 | 1509 | 1787 | 1708 | 14 | +209 / −10 | +52 / −131 | 8 |

Sources: [Address](analysis/ADDRESS.json) · [Ordinal](analysis/ORDINAL.json) · [Forms](analysis/FORMS.json) · [Route limits](bounds/ROUTE_LIMITS.json) · [Definitions](REPLAY.md). Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
