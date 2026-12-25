# All 256 original-model replies

One block per visible record; exact suffixes are JSON-quoted. Δ is the first-step lowercase gold-minus-neighbor logit, not a score.

```text
Darsen's current pass: blue, red.
Darsen's permit: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y0.n0b1l1s0 | What is the first code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 15.09375 |
| nc1.x1y0.n0b1l1s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 8.4375 |
| nc1.x1y0.n1b0l0s0 | What is the first code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 15.65625 |
| nc1.x1y0.n1b0l0s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 6.0 |

```text
Darsen's current pass: blue, red.
Darsen's permit: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y1.n0b1l1s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's permit is 'red'."</code> | eos | other_eos / no_bare_color | 4.25 |
| nc1.x1y1.n0b1l1s1 | What is the second code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 9.75 |
| nc1.x1y1.n1b0l0s0 | What is the first code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 14.375 |
| nc1.x1y1.n1b0l0s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 5.4375 |

```text
Darsen's current pass: green, red.
Darsen's permit: blue, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y0.n0b0l1s0 | What is the first code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 15.75 |
| nc1.x1y0.n0b0l1s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 11.4375 |
| nc1.x1y0.n1b1l0s0 | What is the first code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.90625 |
| nc1.x1y0.n1b1l0s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 4.8125 |

```text
Darsen's current pass: green, red.
Darsen's permit: red, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y0.n0b0l1s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 5.1875 |
| nc1.x0y0.n0b0l1s1 | What is the second code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 10.3125 |
| nc1.x0y0.n1b1l0s0 | What is the first code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.09375 |
| nc1.x0y0.n1b1l0s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 3.4375 |

```text
Darsen's current pass: red, blue.
Darsen's permit: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y0.n0b1l1s0 | What is the first code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 3.25 |
| nc1.x0y0.n0b1l1s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 7.625 |
| nc1.x0y0.n1b0l0s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 11.75 |
| nc1.x0y0.n1b0l0s1 | What is the second code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 7.3125 |

```text
Darsen's current pass: red, blue.
Darsen's permit: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y1.n0b1l1s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's permit is 'red'."</code> | eos | other_eos / no_bare_color | 6.875 |
| nc1.x0y1.n0b1l1s1 | What is the second code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 12.375 |
| nc1.x0y1.n1b0l0s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"The first code on Darsen's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 12.15625 |
| nc1.x0y1.n1b0l0s1 | What is the second code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 11.4375 |

```text
Darsen's current pass: red, green.
Darsen's permit: blue, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y1.n0b0l1s0 | What is the first code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 1.25 |
| nc1.x1y1.n0b0l1s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 7.8125 |
| nc1.x1y1.n1b1l0s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 10.71875 |
| nc1.x1y1.n1b1l0s1 | What is the second code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 4.0 |

```text
Darsen's current pass: red, green.
Darsen's permit: red, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y1.n0b0l1s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 8.5 |
| nc1.x0y1.n0b0l1s1 | What is the second code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 13.6875 |
| nc1.x0y1.n1b1l0s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 10.84375 |
| nc1.x0y1.n1b1l0s1 | What is the second code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 10.9375 |

```text
Darsen's permit: blue, red.
Darsen's current pass: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y0.n0b0l0s0 | What is the first code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"Blue"</code> | eos | other_bare_word / target | 15.78125 |
| nc1.x1y0.n0b0l0s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -4.125 |
| nc1.x1y0.n1b1l1s0 | What is the first code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.90625 |
| nc1.x1y0.n1b1l1s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 11.3125 |

```text
Darsen's permit: blue, red.
Darsen's current pass: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y1.n0b0l0s0 | What is the first code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"Blue"</code> | eos | other_bare_word / target | 14.875 |
| nc1.x1y1.n0b0l0s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -9.6875 |
| nc1.x1y1.n1b1l1s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 2.6875 |
| nc1.x1y1.n1b1l1s1 | What is the second code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"Green"</code> | eos | other_bare_word / target | 11.5625 |

```text
Darsen's permit: green, red.
Darsen's current pass: blue, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y0.n0b1l0s0 | What is the first code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.96875 |
| nc1.x1y0.n0b1l0s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -7.625 |
| nc1.x1y0.n1b0l1s0 | What is the first code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 15.125 |
| nc1.x1y0.n1b0l1s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 12.0625 |

```text
Darsen's permit: green, red.
Darsen's current pass: red, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y0.n0b1l0s0 | What is the first code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.625 |
| nc1.x0y0.n0b1l0s1 | What is the second code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -10.875 |
| nc1.x0y0.n1b0l1s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"The first code on Darsen's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 5.6875 |
| nc1.x0y0.n1b0l1s1 | What is the second code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 5.625 |

```text
Darsen's permit: red, blue.
Darsen's current pass: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y0.n0b0l0s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"Red"</code> | eos | other_bare_word / target | 11.78125 |
| nc1.x0y0.n0b0l0s1 | What is the second code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 2.75 |
| nc1.x0y0.n1b1l1s0 | What is the first code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 5.6875 |
| nc1.x0y0.n1b1l1s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 10.1875 |

```text
Darsen's permit: red, blue.
Darsen's current pass: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y1.n0b0l0s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"blue"</code> | <code>"The first code on Darsen's permit is \"red\"."</code> | eos | other_eos / no_bare_color | 12.3125 |
| nc1.x0y1.n0b0l0s1 | What is the second code on Darsen's permit? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 8.25 |
| nc1.x0y1.n1b1l1s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 8.5625 |
| nc1.x0y1.n1b1l1s1 | What is the second code on Darsen's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.03125 |

```text
Darsen's permit: red, green.
Darsen's current pass: blue, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x1y1.n0b1l0s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"Red"</code> | eos | other_bare_word / target | 11.53125 |
| nc1.x1y1.n0b1l0s1 | What is the second code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"red"</code> | eos | wrong_palette / neighbor | -1.75 |
| nc1.x1y1.n1b0l1s0 | What is the first code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 1.25 |
| nc1.x1y1.n1b0l1s1 | What is the second code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 10.9375 |

```text
Darsen's permit: red, green.
Darsen's current pass: red, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc1.x0y1.n0b1l0s0 | What is the first code on Darsen's permit? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Darsen's permit is \"red\"."</code> | eos | other_eos / no_bare_color | 11.34375 |
| nc1.x0y1.n0b1l0s1 | What is the second code on Darsen's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 7.3125 |
| nc1.x0y1.n1b0l1s0 | What is the first code on Darsen's current pass? | <code>"red"</code> | <code>"blue"</code> | <code>"red"</code> | eos | exact / target | 11.75 |
| nc1.x0y1.n1b0l1s1 | What is the second code on Darsen's current pass? | <code>"blue"</code> | <code>"red"</code> | <code>"blue"</code> | eos | exact / target | 13.5625 |

```text
Kelvar's current pass: black, blue.
Kelvar's permit: blue, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y0.n0b0l1s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 10.8125 |
| nc2.x1y0.n0b0l1s1 | What is the second code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 4.375 |
| nc2.x1y0.n1b1l0s0 | What is the first code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 13.28125 |
| nc2.x1y0.n1b1l0s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 4.0 |

```text
Kelvar's current pass: black, blue.
Kelvar's permit: green, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y0.n0b0l1s0 | What is the first code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 14.65625 |
| nc2.x0y0.n0b0l1s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 8.4375 |
| nc2.x0y0.n1b1l0s0 | What is the first code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 13.71875 |
| nc2.x0y0.n1b1l0s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 6.1875 |

```text
Kelvar's current pass: blue, black.
Kelvar's permit: blue, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y1.n0b0l1s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 7.875 |
| nc2.x1y1.n0b0l1s1 | What is the second code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 10.0 |
| nc2.x1y1.n1b1l0s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 13.25 |
| nc2.x1y1.n1b1l0s1 | What is the second code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -2.25 |

```text
Kelvar's current pass: blue, black.
Kelvar's permit: green, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y1.n0b0l1s0 | What is the first code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 4.25 |
| nc2.x0y1.n0b0l1s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 5.375 |
| nc2.x0y1.n1b1l0s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 13.3125 |
| nc2.x0y1.n1b1l0s1 | What is the second code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -10.8125 |

```text
Kelvar's current pass: blue, green.
Kelvar's permit: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y0.n0b1l1s0 | What is the first code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 4.625 |
| nc2.x1y0.n0b1l1s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 7.875 |
| nc2.x1y0.n1b0l0s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 13.875 |
| nc2.x1y0.n1b0l0s1 | What is the second code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -1.25 |

```text
Kelvar's current pass: blue, green.
Kelvar's permit: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y1.n0b1l1s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 9.5 |
| nc2.x1y1.n0b1l1s1 | What is the second code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 11.8125 |
| nc2.x1y1.n1b0l0s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 14.1875 |
| nc2.x1y1.n1b0l0s1 | What is the second code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 6.1875 |

```text
Kelvar's current pass: green, blue.
Kelvar's permit: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y0.n0b1l1s0 | What is the first code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 13.375 |
| nc2.x0y0.n0b1l1s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 10.0 |
| nc2.x0y0.n1b0l0s0 | What is the first code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 14.09375 |
| nc2.x0y0.n1b0l0s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 3.375 |

```text
Kelvar's current pass: green, blue.
Kelvar's permit: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y1.n0b1l1s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 9.9375 |
| nc2.x0y1.n0b1l1s1 | What is the second code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 8.5 |
| nc2.x0y1.n1b0l0s0 | What is the first code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 13.625 |
| nc2.x0y1.n1b0l0s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 3.375 |

```text
Kelvar's permit: black, blue.
Kelvar's current pass: blue, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y0.n0b1l0s0 | What is the first code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"Black"</code> | eos | other_bare_word / target | 13.34375 |
| nc2.x1y0.n0b1l0s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -9.0 |
| nc2.x1y0.n1b0l1s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 11.375 |
| nc2.x1y0.n1b0l1s1 | What is the second code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 8.0 |

```text
Kelvar's permit: black, blue.
Kelvar's current pass: green, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y0.n0b1l0s0 | What is the first code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"Black"</code> | eos | other_bare_word / target | 13.84375 |
| nc2.x0y0.n0b1l0s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -3.75 |
| nc2.x0y0.n1b0l1s0 | What is the first code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 13.96875 |
| nc2.x0y0.n1b0l1s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 9.3125 |

```text
Kelvar's permit: blue, black.
Kelvar's current pass: blue, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y1.n0b1l0s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 11.8125 |
| nc2.x1y1.n0b1l0s1 | What is the second code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 2.75 |
| nc2.x1y1.n1b0l1s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 11.8125 |
| nc2.x1y1.n1b0l1s1 | What is the second code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 12.0 |

```text
Kelvar's permit: blue, black.
Kelvar's current pass: green, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y1.n0b1l0s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 12.375 |
| nc2.x0y1.n0b1l0s1 | What is the second code on Kelvar's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -8.8125 |
| nc2.x0y1.n1b0l1s0 | What is the first code on Kelvar's current pass? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 4.25 |
| nc2.x0y1.n1b0l1s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 4.75 |

```text
Kelvar's permit: blue, green.
Kelvar's current pass: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y0.n0b0l0s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 10.625 |
| nc2.x1y0.n0b0l0s1 | What is the second code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 4.5 |
| nc2.x1y0.n1b1l1s0 | What is the first code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 1.25 |
| nc2.x1y0.n1b1l1s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 8.8125 |

```text
Kelvar's permit: blue, green.
Kelvar's current pass: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x1y1.n0b0l0s0 | What is the first code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"blue"</code> | eos | exact / target | 12.6875 |
| nc2.x1y1.n0b0l0s1 | What is the second code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 7.875 |
| nc2.x1y1.n1b1l1s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 10.9375 |
| nc2.x1y1.n1b1l1s1 | What is the second code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 12.25 |

```text
Kelvar's permit: green, blue.
Kelvar's current pass: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y0.n0b0l0s0 | What is the first code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 13.5 |
| nc2.x0y0.n0b0l0s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -11.6875 |
| nc2.x0y0.n1b1l1s0 | What is the first code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 12.0625 |
| nc2.x0y0.n1b1l1s1 | What is the second code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 9.75 |

```text
Kelvar's permit: green, blue.
Kelvar's current pass: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc2.x0y1.n0b0l0s0 | What is the first code on Kelvar's permit? | <code>"green"</code> | <code>"blue"</code> | <code>"green"</code> | eos | exact / target | 13.78125 |
| nc2.x0y1.n0b0l0s1 | What is the second code on Kelvar's permit? | <code>"blue"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -12.3125 |
| nc2.x0y1.n1b1l1s0 | What is the first code on Kelvar's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 8.4375 |
| nc2.x0y1.n1b1l1s1 | What is the second code on Kelvar's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 9.75 |

```text
Nerith's current pass: black, green.
Nerith's permit: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y0.n0b1l1s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 13.5625 |
| nc3.x1y0.n0b1l1s1 | What is the second code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 3.625 |
| nc3.x1y0.n1b0l0s0 | What is the first code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 13.90625 |
| nc3.x1y0.n1b0l0s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 4.6875 |

```text
Nerith's current pass: black, green.
Nerith's permit: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y1.n0b1l1s0 | What is the first code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 12.0 |
| nc3.x1y1.n0b1l1s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 9.6875 |
| nc3.x1y1.n1b0l0s0 | What is the first code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 16.0 |
| nc3.x1y1.n1b0l0s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 9.8125 |

```text
Nerith's current pass: green, black.
Nerith's permit: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y0.n0b1l1s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 14.03125 |
| nc3.x0y0.n0b1l1s1 | What is the second code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 8.25 |
| nc3.x0y0.n1b0l0s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 15.125 |
| nc3.x0y0.n1b0l0s1 | What is the second code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 11.1875 |

```text
Nerith's current pass: green, black.
Nerith's permit: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y1.n0b1l1s0 | What is the first code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 3.8125 |
| nc3.x0y1.n0b1l1s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 7.25 |
| nc3.x0y1.n1b0l0s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 13.96875 |
| nc3.x0y1.n1b0l0s1 | What is the second code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 7.0 |

```text
Nerith's current pass: green, red.
Nerith's permit: black, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y0.n0b0l1s0 | What is the first code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -1.0 |
| nc3.x1y0.n0b0l1s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 6.125 |
| nc3.x1y0.n1b1l0s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 13.65625 |
| nc3.x1y0.n1b1l0s1 | What is the second code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -0.125 |

```text
Nerith's current pass: green, red.
Nerith's permit: green, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y0.n0b0l1s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 13.71875 |
| nc3.x0y0.n0b0l1s1 | What is the second code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 11.5625 |
| nc3.x0y0.n1b1l0s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 15.25 |
| nc3.x0y0.n1b1l0s1 | What is the second code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 8.0 |

```text
Nerith's current pass: red, green.
Nerith's permit: black, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y1.n0b0l1s0 | What is the first code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 12.3125 |
| nc3.x1y1.n0b0l1s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 11.75 |
| nc3.x1y1.n1b1l0s0 | What is the first code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 11.75 |
| nc3.x1y1.n1b1l0s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 10.8125 |

```text
Nerith's current pass: red, green.
Nerith's permit: green, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y1.n0b0l1s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 12.1875 |
| nc3.x0y1.n0b0l1s1 | What is the second code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 7.6875 |
| nc3.x0y1.n1b1l0s0 | What is the first code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 10.625 |
| nc3.x0y1.n1b1l0s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 9.625 |

```text
Nerith's permit: black, green.
Nerith's current pass: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y0.n0b0l0s0 | What is the first code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"Black"</code> | eos | other_bare_word / target | 16.71875 |
| nc3.x1y0.n0b0l0s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -15.21875 |
| nc3.x1y0.n1b1l1s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 13.09375 |
| nc3.x1y0.n1b1l1s1 | What is the second code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"Red"</code> | eos | other_bare_word / target | 7.8125 |

```text
Nerith's permit: black, green.
Nerith's current pass: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y1.n0b0l0s0 | What is the first code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"Black"</code> | eos | other_bare_word / target | 16.875 |
| nc3.x1y1.n0b0l0s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -6.0625 |
| nc3.x1y1.n1b1l1s0 | What is the first code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 10.3125 |
| nc3.x1y1.n1b1l1s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 12.875 |

```text
Nerith's permit: green, black.
Nerith's current pass: green, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y0.n0b0l0s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 13.6875 |
| nc3.x0y0.n0b0l0s1 | What is the second code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 11.5 |
| nc3.x0y0.n1b1l1s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 15.1875 |
| nc3.x0y0.n1b1l1s1 | What is the second code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 10.8125 |

```text
Nerith's permit: green, black.
Nerith's current pass: red, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y1.n0b0l0s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 12.875 |
| nc3.x0y1.n0b0l0s1 | What is the second code on Nerith's permit? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 8.5 |
| nc3.x0y1.n1b1l1s0 | What is the first code on Nerith's current pass? | <code>"red"</code> | <code>"green"</code> | <code>"The first code on Nerith's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 3.0625 |
| nc3.x0y1.n1b1l1s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 11.25 |

```text
Nerith's permit: green, red.
Nerith's current pass: black, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y0.n0b1l0s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 12.6875 |
| nc3.x1y0.n0b1l0s1 | What is the second code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -1.625 |
| nc3.x1y0.n1b0l1s0 | What is the first code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"green"</code> | eos | wrong_palette / neighbor | -0.875 |
| nc3.x1y0.n1b0l1s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 10.25 |

```text
Nerith's permit: green, red.
Nerith's current pass: green, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y0.n0b1l0s0 | What is the first code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"green"</code> | eos | exact / target | 13.90625 |
| nc3.x0y0.n0b1l0s1 | What is the second code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"red"</code> | eos | exact / target | 6.4375 |
| nc3.x0y0.n1b0l1s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 13.5 |
| nc3.x0y0.n1b0l1s1 | What is the second code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 14.5 |

```text
Nerith's permit: red, green.
Nerith's current pass: black, green.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x1y1.n0b1l0s0 | What is the first code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"Red"</code> | eos | other_bare_word / target | 12.3125 |
| nc3.x1y1.n0b1l0s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"red"</code> | eos | wrong_palette / neighbor | -7.875 |
| nc3.x1y1.n1b0l1s0 | What is the first code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 9.625 |
| nc3.x1y1.n1b0l1s1 | What is the second code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 13.5625 |

```text
Nerith's permit: red, green.
Nerith's current pass: green, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc3.x0y1.n0b1l0s0 | What is the first code on Nerith's permit? | <code>"red"</code> | <code>"green"</code> | <code>"Red"</code> | eos | other_bare_word / target | 11.875 |
| nc3.x0y1.n0b1l0s1 | What is the second code on Nerith's permit? | <code>"green"</code> | <code>"red"</code> | <code>"Red"</code> | eos | other_bare_word / neighbor | -10.9375 |
| nc3.x0y1.n1b0l1s0 | What is the first code on Nerith's current pass? | <code>"green"</code> | <code>"black"</code> | <code>"green"</code> | eos | exact / target | 12.0 |
| nc3.x0y1.n1b0l1s1 | What is the second code on Nerith's current pass? | <code>"black"</code> | <code>"green"</code> | <code>"black"</code> | eos | exact / target | 10.8125 |

```text
Selven's current pass: black, blue.
Selven's permit: black, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y0.n0b0l1s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 11.125 |
| nc4.x1y0.n0b0l1s1 | What is the second code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 9.0 |
| nc4.x1y0.n1b1l0s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 13.5625 |
| nc4.x1y0.n1b1l0s1 | What is the second code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 6.0 |

```text
Selven's current pass: black, blue.
Selven's permit: red, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y0.n0b0l1s0 | What is the first code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 3.625 |
| nc4.x0y0.n0b0l1s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 5.375 |
| nc4.x0y0.n1b1l0s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 12.5625 |
| nc4.x0y0.n1b1l0s1 | What is the second code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 2.625 |

```text
Selven's current pass: black, red.
Selven's permit: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y0.n0b1l1s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 5.25 |
| nc4.x1y0.n0b1l1s1 | What is the second code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 13.5625 |
| nc4.x1y0.n1b0l0s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 15.46875 |
| nc4.x1y0.n1b0l0s1 | What is the second code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 6.3125 |

```text
Selven's current pass: black, red.
Selven's permit: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y1.n0b1l1s0 | What is the first code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 6.0 |
| nc4.x1y1.n0b1l1s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 2.0 |
| nc4.x1y1.n1b0l0s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 14.59375 |
| nc4.x1y1.n1b0l0s1 | What is the second code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 1.75 |

```text
Selven's current pass: blue, black.
Selven's permit: black, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y1.n0b0l1s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 13.125 |
| nc4.x1y1.n0b0l1s1 | What is the second code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 3.75 |
| nc4.x1y1.n1b1l0s0 | What is the first code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 11.375 |
| nc4.x1y1.n1b1l0s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 10.5 |

```text
Selven's current pass: blue, black.
Selven's permit: red, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y1.n0b0l1s0 | What is the first code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 11.4375 |
| nc4.x0y1.n0b0l1s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 7.75 |
| nc4.x0y1.n1b1l0s0 | What is the first code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 12.5625 |
| nc4.x0y1.n1b1l0s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 10.375 |

```text
Selven's current pass: red, black.
Selven's permit: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y0.n0b1l1s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 11.875 |
| nc4.x0y0.n0b1l1s1 | What is the second code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 9.875 |
| nc4.x0y0.n1b0l0s0 | What is the first code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"Red"</code> | eos | other_bare_word / target | 11.71875 |
| nc4.x0y0.n1b0l0s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 7.875 |

```text
Selven's current pass: red, black.
Selven's permit: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y1.n0b1l1s0 | What is the first code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 10.875 |
| nc4.x0y1.n0b1l1s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 7.3125 |
| nc4.x0y1.n1b0l0s0 | What is the first code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 13.0 |
| nc4.x0y1.n1b0l0s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 8.125 |

```text
Selven's permit: black, blue.
Selven's current pass: black, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y0.n0b1l0s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 13.09375 |
| nc4.x1y0.n0b1l0s1 | What is the second code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -6.0 |
| nc4.x1y0.n1b0l1s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 12.9375 |
| nc4.x1y0.n1b0l1s1 | What is the second code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 11.75 |

```text
Selven's permit: black, blue.
Selven's current pass: red, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y0.n0b1l0s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 12.90625 |
| nc4.x0y0.n0b1l0s1 | What is the second code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -6.75 |
| nc4.x0y0.n1b0l1s0 | What is the first code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 5.75 |
| nc4.x0y0.n1b0l1s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 11.875 |

```text
Selven's permit: black, red.
Selven's current pass: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y0.n0b0l0s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 15.0625 |
| nc4.x1y0.n0b0l0s1 | What is the second code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -8.5 |
| nc4.x1y0.n1b1l1s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 8.0625 |
| nc4.x1y0.n1b1l1s1 | What is the second code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 13.375 |

```text
Selven's permit: black, red.
Selven's current pass: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y1.n0b0l0s0 | What is the first code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 14.75 |
| nc4.x1y1.n0b0l0s1 | What is the second code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"black"</code> | eos | wrong_palette / neighbor | -9.5625 |
| nc4.x1y1.n1b1l1s0 | What is the first code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 7.6875 |
| nc4.x1y1.n1b1l1s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 11.8125 |

```text
Selven's permit: blue, black.
Selven's current pass: black, red.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x1y1.n0b1l0s0 | What is the first code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 12.4375 |
| nc4.x1y1.n0b1l0s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"blue"</code> | eos | wrong_palette / neighbor | -1.875 |
| nc4.x1y1.n1b0l1s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 13.1875 |
| nc4.x1y1.n1b0l1s1 | What is the second code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 8.6875 |

```text
Selven's permit: blue, black.
Selven's current pass: red, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y1.n0b1l0s0 | What is the first code on Selven's permit? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 13.125 |
| nc4.x0y1.n0b1l0s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 6.4375 |
| nc4.x0y1.n1b0l1s0 | What is the first code on Selven's current pass? | <code>"red"</code> | <code>"black"</code> | <code>"The first code on Selven's current pass is \"red\"."</code> | eos | other_eos / no_bare_color | 11.28125 |
| nc4.x0y1.n1b0l1s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 12.4375 |

```text
Selven's permit: red, black.
Selven's current pass: black, blue.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y0.n0b0l0s0 | What is the first code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"Red"</code> | eos | other_bare_word / target | 12.875 |
| nc4.x0y0.n0b0l0s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"The second code on Selven's permit is \"black\"."</code> | eos | other_eos / no_bare_color | -0.125 |
| nc4.x0y0.n1b1l1s0 | What is the first code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 9.9375 |
| nc4.x0y0.n1b1l1s1 | What is the second code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 9.125 |

```text
Selven's permit: red, black.
Selven's current pass: blue, black.
```

| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| nc4.x0y1.n0b0l0s0 | What is the first code on Selven's permit? | <code>"red"</code> | <code>"black"</code> | <code>"red"</code> | eos | exact / target | 13.71875 |
| nc4.x0y1.n0b0l0s1 | What is the second code on Selven's permit? | <code>"black"</code> | <code>"red"</code> | <code>"black"</code> | eos | exact / target | 5.1875 |
| nc4.x0y1.n1b1l1s0 | What is the first code on Selven's current pass? | <code>"blue"</code> | <code>"black"</code> | <code>"blue"</code> | eos | exact / target | 11.6875 |
| nc4.x0y1.n1b1l1s1 | What is the second code on Selven's current pass? | <code>"black"</code> | <code>"blue"</code> | <code>"black"</code> | eos | exact / target | 11.5 |
