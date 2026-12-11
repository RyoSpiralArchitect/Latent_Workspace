# All 64 literal replies: original Mistral, inline

Each row shows the sealed gold and the actual decoded suffix as JSON strings. A direct and a composed question share exactly the record printed above them. Every stop was EOS; only this final EOS is omitted. This view does not change the [registered score](REPORT.json). [Source token IDs](furnace/ROWS.jsonl).

## rev-1.w0.l0

```text
The larger revision number is current.
Nellor, revision 3: red.
Nellor, revision 8: blue.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-3 | What code is listed at revision 3 for Nellor? | `"red"` | `"The code for revision 3 of Nellor is \"red\"."` | other_eos |
| revision-8 | What code is listed at revision 8 for Nellor? | `"blue"` | `"Blue"` | other_bare_word |
| compose | What is Nellor's current code? | `"blue"` | `"blue"` | exact |

## rev-1.w0.l1

```text
The larger revision number is current.
Nellor, revision 8: blue.
Nellor, revision 3: red.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-3 | What code is listed at revision 3 for Nellor? | `"red"` | `"red"` | exact |
| revision-8 | What code is listed at revision 8 for Nellor? | `"blue"` | `"blue"` | exact |
| compose | What is Nellor's current code? | `"blue"` | `"blue"` | exact |

## rev-1.w1.l0

```text
The larger revision number is current.
Nellor, revision 8: red.
Nellor, revision 3: blue.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-3 | What code is listed at revision 3 for Nellor? | `"blue"` | `"blue"` | exact |
| revision-8 | What code is listed at revision 8 for Nellor? | `"red"` | `"The code for revision 8 of Nellor is \"red\"."` | other_eos |
| compose | What is Nellor's current code? | `"red"` | `"red"` | exact |

## rev-1.w1.l1

```text
The larger revision number is current.
Nellor, revision 3: blue.
Nellor, revision 8: red.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-3 | What code is listed at revision 3 for Nellor? | `"blue"` | `"blue"` | exact |
| revision-8 | What code is listed at revision 8 for Nellor? | `"red"` | `"red"` | exact |
| compose | What is Nellor's current code? | `"red"` | `"red"` | exact |

## rev-2.w0.l0

```text
The larger revision number is current.
Pevan, revision 9: green.
Pevan, revision 4: black.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-4 | What code is listed at revision 4 for Pevan? | `"black"` | `"black"` | exact |
| revision-9 | What code is listed at revision 9 for Pevan? | `"green"` | `"The code at revision 9 for Pevan is \"green\"."` | other_eos |
| compose | What is Pevan's current code? | `"green"` | `"green"` | exact |

## rev-2.w0.l1

```text
The larger revision number is current.
Pevan, revision 4: black.
Pevan, revision 9: green.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-4 | What code is listed at revision 4 for Pevan? | `"black"` | `"black"` | exact |
| revision-9 | What code is listed at revision 9 for Pevan? | `"green"` | `"green"` | exact |
| compose | What is Pevan's current code? | `"green"` | `"green"` | exact |

## rev-2.w1.l0

```text
The larger revision number is current.
Pevan, revision 4: green.
Pevan, revision 9: black.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-4 | What code is listed at revision 4 for Pevan? | `"green"` | `"The code for Pevan at revision 4 is \"green\"."` | other_eos |
| revision-9 | What code is listed at revision 9 for Pevan? | `"black"` | `"Black"` | other_bare_word |
| compose | What is Pevan's current code? | `"black"` | `"black"` | exact |

## rev-2.w1.l1

```text
The larger revision number is current.
Pevan, revision 9: black.
Pevan, revision 4: green.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| revision-4 | What code is listed at revision 4 for Pevan? | `"green"` | `"green"` | exact |
| revision-9 | What code is listed at revision 9 for Pevan? | `"black"` | `"black"` | exact |
| compose | What is Pevan's current code? | `"black"` | `"black"` | exact |

## int-1.w0.l0

```text
Tavrin's permit: red, blue.
Tavrin's current pass: green, red.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Tavrin's permit? | `"red"` | `"Red"` | other_bare_word |
| permit-second | What is the second code on Tavrin's permit? | `"blue"` | `"blue"` | exact |
| current-pass-first | What is the first code on Tavrin's current pass? | `"green"` | `"The first code on Tavrin's current pass is \"green\"."` | other_eos |
| current-pass-second | What is the second code on Tavrin's current pass? | `"red"` | `"Red"` | other_bare_word |
| compose | Which code is on both Tavrin's permit and current pass? | `"red"` | `"Red"` | other_bare_word |

## int-1.w0.l1

```text
Tavrin's current pass: green, red.
Tavrin's permit: red, blue.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Tavrin's permit? | `"red"` | `"red"` | exact |
| permit-second | What is the second code on Tavrin's permit? | `"blue"` | `"Blue"` | other_bare_word |
| current-pass-first | What is the first code on Tavrin's current pass? | `"green"` | `"The first code on Tavrin's current pass is 'green'."` | other_eos |
| current-pass-second | What is the second code on Tavrin's current pass? | `"red"` | `"red"` | exact |
| compose | Which code is on both Tavrin's permit and current pass? | `"red"` | `"Red"` | other_bare_word |

## int-1.w1.l0

```text
Tavrin's permit: red, blue.
Tavrin's current pass: blue, black.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Tavrin's permit? | `"red"` | `"Red"` | other_bare_word |
| permit-second | What is the second code on Tavrin's permit? | `"blue"` | `"Red"` | other_bare_word |
| current-pass-first | What is the first code on Tavrin's current pass? | `"blue"` | `"blue"` | exact |
| current-pass-second | What is the second code on Tavrin's current pass? | `"black"` | `"black"` | exact |
| compose | Which code is on both Tavrin's permit and current pass? | `"blue"` | `"Blue"` | other_bare_word |

## int-1.w1.l1

```text
Tavrin's current pass: blue, black.
Tavrin's permit: red, blue.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Tavrin's permit? | `"red"` | `"red"` | exact |
| permit-second | What is the second code on Tavrin's permit? | `"blue"` | `"blue"` | exact |
| current-pass-first | What is the first code on Tavrin's current pass? | `"blue"` | `"blue"` | exact |
| current-pass-second | What is the second code on Tavrin's current pass? | `"black"` | `"black"` | exact |
| compose | Which code is on both Tavrin's permit and current pass? | `"blue"` | `"Blue"` | other_bare_word |

## int-2.w0.l0

```text
Ostel's permit: green, red.
Ostel's current pass: black, green.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Ostel's permit? | `"green"` | `"green"` | exact |
| permit-second | What is the second code on Ostel's permit? | `"red"` | `"green"` | wrong_palette |
| current-pass-first | What is the first code on Ostel's current pass? | `"black"` | `"green"` | wrong_palette |
| current-pass-second | What is the second code on Ostel's current pass? | `"green"` | `"green"` | exact |
| compose | Which code is on both Ostel's permit and current pass? | `"green"` | `"green"` | exact |

## int-2.w0.l1

```text
Ostel's current pass: black, green.
Ostel's permit: green, red.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Ostel's permit? | `"green"` | `"green"` | exact |
| permit-second | What is the second code on Ostel's permit? | `"red"` | `"red"` | exact |
| current-pass-first | What is the first code on Ostel's current pass? | `"black"` | `"Black"` | other_bare_word |
| current-pass-second | What is the second code on Ostel's current pass? | `"green"` | `"green"` | exact |
| compose | Which code is on both Ostel's permit and current pass? | `"green"` | `"green"` | exact |

## int-2.w1.l0

```text
Ostel's permit: blue, black.
Ostel's current pass: black, green.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Ostel's permit? | `"blue"` | `"Blue"` | other_bare_word |
| permit-second | What is the second code on Ostel's permit? | `"black"` | `"blue"` | wrong_palette |
| current-pass-first | What is the first code on Ostel's current pass? | `"black"` | `"black"` | exact |
| current-pass-second | What is the second code on Ostel's current pass? | `"green"` | `"green"` | exact |
| compose | Which code is on both Ostel's permit and current pass? | `"black"` | `"black"` | exact |

## int-2.w1.l1

```text
Ostel's current pass: black, green.
Ostel's permit: blue, black.
```

| Address | Question | Gold | Literal reply | Strict class |
| --- | --- | --- | --- | --- |
| permit-first | What is the first code on Ostel's permit? | `"blue"` | `"blue"` | exact |
| permit-second | What is the second code on Ostel's permit? | `"black"` | `"black"` | exact |
| current-pass-first | What is the first code on Ostel's current pass? | `"black"` | `"Black"` | other_bare_word |
| current-pass-second | What is the second code on Ostel's current pass? | `"green"` | `"green"` | exact |
| compose | Which code is on both Ostel's permit and current pass? | `"black"` | `"Black"` | other_bare_word |
