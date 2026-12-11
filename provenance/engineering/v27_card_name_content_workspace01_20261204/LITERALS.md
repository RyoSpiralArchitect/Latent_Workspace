# Same questions on both routes

Exact suffixes are JSON-quoted. Margins are first-step lowercase gold minus neighbor logits. Rows grouped by identical factual record.

```text
Darsen's current pass: blue, red.
Darsen's permit: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y0.n0b1l1s0 | What is the first code on Darsen's permit? | green / red | <code>"green"</code> / <code>"green"</code> | eos / eos | target / target | 15.09375 / 14.0625 |
| nc1.x1y0.n0b1l1s1 | What is the second code on Darsen's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 8.4375 / 12.3125 |
| nc1.x1y0.n1b0l0s0 | What is the first code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 15.65625 / 14.4375 |
| nc1.x1y0.n1b0l0s1 | What is the second code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 6.0 / -5.9375 |

```text
Darsen's current pass: blue, red.
Darsen's permit: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y1.n0b1l1s0 | What is the first code on Darsen's permit? | red / green | <code>"The first code on Darsen's permit is 'red'."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 4.25 / 1.0 |
| nc1.x1y1.n0b1l1s1 | What is the second code on Darsen's permit? | green / red | <code>"green"</code> / <code>"green"</code> | eos / eos | target / target | 9.75 / 2.625 |
| nc1.x1y1.n1b0l0s0 | What is the first code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 14.375 / 14.15625 |
| nc1.x1y1.n1b0l0s1 | What is the second code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 5.4375 / -11.3125 |

```text
Darsen's current pass: green, red.
Darsen's permit: blue, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y0.n0b0l1s0 | What is the first code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 15.75 / 13.6875 |
| nc1.x1y0.n0b0l1s1 | What is the second code on Darsen's permit? | red / blue | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.4375 / 9.6875 |
| nc1.x1y0.n1b1l0s0 | What is the first code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.90625 / 16.15625 |
| nc1.x1y0.n1b1l0s1 | What is the second code on Darsen's current pass? | red / green | <code>"red"</code> / <code>"green"</code> | eos / eos | target / neighbor | 4.8125 / -9.875 |

```text
Darsen's current pass: green, red.
Darsen's permit: red, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y0.n0b0l1s0 | What is the first code on Darsen's permit? | red / blue | <code>"red"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 5.1875 / -2.625 |
| nc1.x0y0.n0b0l1s1 | What is the second code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.3125 / 9.25 |
| nc1.x0y0.n1b1l0s0 | What is the first code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.09375 / 15.1875 |
| nc1.x0y0.n1b1l0s1 | What is the second code on Darsen's current pass? | red / green | <code>"red"</code> / <code>"Green"</code> | eos / eos | target / neighbor | 3.4375 / -8.0 |

```text
Darsen's current pass: red, blue.
Darsen's permit: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y0.n0b1l1s0 | What is the first code on Darsen's permit? | green / red | <code>"green"</code> / <code>"green"</code> | eos / eos | target / target | 3.25 / 13.25 |
| nc1.x0y0.n0b1l1s1 | What is the second code on Darsen's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 7.625 / 10.3125 |
| nc1.x0y0.n1b0l0s0 | What is the first code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.75 / 11.25 |
| nc1.x0y0.n1b0l0s1 | What is the second code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 7.3125 / -2.875 |

```text
Darsen's current pass: red, blue.
Darsen's permit: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y1.n0b1l1s0 | What is the first code on Darsen's permit? | red / green | <code>"The first code on Darsen's permit is 'red'."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 6.875 / 1.875 |
| nc1.x0y1.n0b1l1s1 | What is the second code on Darsen's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.375 / 10.9375 |
| nc1.x0y1.n1b0l0s0 | What is the first code on Darsen's current pass? | red / blue | <code>"The first code on Darsen's current pass is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 12.15625 / 11.5625 |
| nc1.x0y1.n1b0l0s1 | What is the second code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 11.4375 / 1.625 |

```text
Darsen's current pass: red, green.
Darsen's permit: blue, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y1.n0b0l1s0 | What is the first code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 1.25 / 12.4375 |
| nc1.x1y1.n0b0l1s1 | What is the second code on Darsen's permit? | red / blue | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 7.8125 / 4.875 |
| nc1.x1y1.n1b1l0s0 | What is the first code on Darsen's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.71875 / 9.3125 |
| nc1.x1y1.n1b1l0s1 | What is the second code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 4.0 / -4.25 |

```text
Darsen's current pass: red, green.
Darsen's permit: red, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y1.n0b0l1s0 | What is the first code on Darsen's permit? | red / blue | <code>"red"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 8.5 / -3.0 |
| nc1.x0y1.n0b0l1s1 | What is the second code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.6875 / 12.8125 |
| nc1.x0y1.n1b1l0s0 | What is the first code on Darsen's current pass? | red / green | <code>"The first code on Darsen's current pass is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 10.84375 / 8.875 |
| nc1.x0y1.n1b1l0s1 | What is the second code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 10.9375 / 1.5 |

```text
Darsen's permit: blue, red.
Darsen's current pass: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y0.n0b0l0s0 | What is the first code on Darsen's permit? | blue / red | <code>"Blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 15.78125 / 13.25 |
| nc1.x1y0.n0b0l0s1 | What is the second code on Darsen's permit? | red / blue | <code>"blue"</code> / <code>"Red"</code> | eos / eos | neighbor / target | -4.125 / 3.25 |
| nc1.x1y0.n1b1l1s0 | What is the first code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.90625 / 9.9375 |
| nc1.x1y0.n1b1l1s1 | What is the second code on Darsen's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.3125 / 12.9375 |

```text
Darsen's permit: blue, red.
Darsen's current pass: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y1.n0b0l0s0 | What is the first code on Darsen's permit? | blue / red | <code>"Blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 14.875 / 12.1875 |
| nc1.x1y1.n0b0l0s1 | What is the second code on Darsen's permit? | red / blue | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | neighbor / neighbor | -9.6875 / -5.8125 |
| nc1.x1y1.n1b1l1s0 | What is the first code on Darsen's current pass? | red / green | <code>"The first code on Darsen's current pass is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 2.6875 / -0.75 |
| nc1.x1y1.n1b1l1s1 | What is the second code on Darsen's current pass? | green / red | <code>"Green"</code> / <code>"green"</code> | eos / eos | target / target | 11.5625 / 7.625 |

```text
Darsen's permit: green, red.
Darsen's current pass: blue, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y0.n0b1l0s0 | What is the first code on Darsen's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.96875 / 14.46875 |
| nc1.x1y0.n0b1l0s1 | What is the second code on Darsen's permit? | red / green | <code>"green"</code> / <code>"Green"</code> | eos / eos | neighbor / neighbor | -7.625 / -0.375 |
| nc1.x1y0.n1b0l1s0 | What is the first code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 15.125 / 10.8125 |
| nc1.x1y0.n1b0l1s1 | What is the second code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 12.0625 / 12.0625 |

```text
Darsen's permit: green, red.
Darsen's current pass: red, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y0.n0b1l0s0 | What is the first code on Darsen's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.625 / 13.28125 |
| nc1.x0y0.n0b1l0s1 | What is the second code on Darsen's permit? | red / green | <code>"green"</code> / <code>"Green"</code> | eos / eos | neighbor / neighbor | -10.875 / -9.0 |
| nc1.x0y0.n1b0l1s0 | What is the first code on Darsen's current pass? | red / blue | <code>"The first code on Darsen's current pass is \"red\"."</code> / <code>"Blue"</code> | eos / eos | no_bare_color / neighbor | 5.6875 / -4.375 |
| nc1.x0y0.n1b0l1s1 | What is the second code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 5.625 / 8.9375 |

```text
Darsen's permit: red, blue.
Darsen's current pass: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y0.n0b0l0s0 | What is the first code on Darsen's permit? | red / blue | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.78125 / 9.4375 |
| nc1.x0y0.n0b0l0s1 | What is the second code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 2.75 / 8.375 |
| nc1.x0y0.n1b1l1s0 | What is the first code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 5.6875 / 1.625 |
| nc1.x0y0.n1b1l1s1 | What is the second code on Darsen's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.1875 / 12.75 |

```text
Darsen's permit: red, blue.
Darsen's current pass: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y1.n0b0l0s0 | What is the first code on Darsen's permit? | red / blue | <code>"The first code on Darsen's permit is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 12.3125 / 10.125 |
| nc1.x0y1.n0b0l0s1 | What is the second code on Darsen's permit? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 8.25 / 9.9375 |
| nc1.x0y1.n1b1l1s0 | What is the first code on Darsen's current pass? | red / green | <code>"The first code on Darsen's current pass is \"red\"."</code> / <code>"Green"</code> | eos / eos | no_bare_color / neighbor | 8.5625 / -3.125 |
| nc1.x0y1.n1b1l1s1 | What is the second code on Darsen's current pass? | green / red | <code>"green"</code> / <code>"green"</code> | eos / eos | target / target | 14.03125 / 14.4375 |

```text
Darsen's permit: red, green.
Darsen's current pass: blue, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x1y1.n0b1l0s0 | What is the first code on Darsen's permit? | red / green | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.53125 / 8.4375 |
| nc1.x1y1.n0b1l0s1 | What is the second code on Darsen's permit? | green / red | <code>"red"</code> / <code>"Green"</code> | eos / eos | neighbor / target | -1.75 / 5.6875 |
| nc1.x1y1.n1b0l1s0 | What is the first code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 1.25 / 3.5 |
| nc1.x1y1.n1b0l1s1 | What is the second code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.9375 / 10.75 |

```text
Darsen's permit: red, green.
Darsen's current pass: red, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc1.x0y1.n0b1l0s0 | What is the first code on Darsen's permit? | red / green | <code>"The first code on Darsen's permit is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 11.34375 / 9.0 |
| nc1.x0y1.n0b1l0s1 | What is the second code on Darsen's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 7.3125 / 7.875 |
| nc1.x0y1.n1b0l1s0 | What is the first code on Darsen's current pass? | red / blue | <code>"red"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 11.75 / -4.75 |
| nc1.x0y1.n1b0l1s1 | What is the second code on Darsen's current pass? | blue / red | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.5625 / 14.8125 |

```text
Kelvar's current pass: black, blue.
Kelvar's permit: blue, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y0.n0b0l1s0 | What is the first code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.8125 / 4.5 |
| nc2.x1y0.n0b0l1s1 | What is the second code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 4.375 / 4.625 |
| nc2.x1y0.n1b1l0s0 | What is the first code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.28125 / 11.0625 |
| nc2.x1y0.n1b1l0s1 | What is the second code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Black"</code> | eos / eos | target / neighbor | 4.0 / -1.125 |

```text
Kelvar's current pass: black, blue.
Kelvar's permit: green, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y0.n0b0l1s0 | What is the first code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.65625 / 12.15625 |
| nc2.x0y0.n0b0l1s1 | What is the second code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 8.4375 / 12.3125 |
| nc2.x0y0.n1b1l0s0 | What is the first code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.71875 / 11.375 |
| nc2.x0y0.n1b1l0s1 | What is the second code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 6.1875 / 0.75 |

```text
Kelvar's current pass: blue, black.
Kelvar's permit: blue, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y1.n0b0l1s0 | What is the first code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Green"</code> | eos / eos | target / neighbor | 7.875 / -2.25 |
| nc2.x1y1.n0b0l1s1 | What is the second code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 10.0 / 10.875 |
| nc2.x1y1.n1b1l0s0 | What is the first code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.25 / 11.78125 |
| nc2.x1y1.n1b1l0s1 | What is the second code on Kelvar's current pass? | black / blue | <code>"blue"</code> / <code>"Black"</code> | eos / eos | neighbor / target | -2.25 / 1.125 |

```text
Kelvar's current pass: blue, black.
Kelvar's permit: green, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y1.n0b0l1s0 | What is the first code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 4.25 / 9.6875 |
| nc2.x0y1.n0b0l1s1 | What is the second code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 5.375 / 6.4375 |
| nc2.x0y1.n1b1l0s0 | What is the first code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.3125 / 11.8125 |
| nc2.x0y1.n1b1l0s1 | What is the second code on Kelvar's current pass? | black / blue | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | neighbor / neighbor | -10.8125 / -2.25 |

```text
Kelvar's current pass: blue, green.
Kelvar's permit: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y0.n0b1l1s0 | What is the first code on Kelvar's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 4.625 / 11.1875 |
| nc2.x1y0.n0b1l1s1 | What is the second code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 7.875 / 9.5625 |
| nc2.x1y0.n1b0l0s0 | What is the first code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.875 / 10.875 |
| nc2.x1y0.n1b0l0s1 | What is the second code on Kelvar's current pass? | green / blue | <code>"blue"</code> / <code>"Green"</code> | eos / eos | neighbor / target | -1.25 / 1.875 |

```text
Kelvar's current pass: blue, green.
Kelvar's permit: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y1.n0b1l1s0 | What is the first code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.5 / 3.5625 |
| nc2.x1y1.n0b1l1s1 | What is the second code on Kelvar's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.8125 / 12.1875 |
| nc2.x1y1.n1b0l0s0 | What is the first code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 14.1875 / 11.0625 |
| nc2.x1y1.n1b0l0s1 | What is the second code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 6.1875 / 5.0 |

```text
Kelvar's current pass: green, blue.
Kelvar's permit: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y0.n0b1l1s0 | What is the first code on Kelvar's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.375 / 13.09375 |
| nc2.x0y0.n0b1l1s1 | What is the second code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.0 / 12.125 |
| nc2.x0y0.n1b0l0s0 | What is the first code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.09375 / 12.3125 |
| nc2.x0y0.n1b0l0s1 | What is the second code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Green"</code> | eos / eos | target / neighbor | 3.375 / -1.0 |

```text
Kelvar's current pass: green, blue.
Kelvar's permit: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y1.n0b1l1s0 | What is the first code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.9375 / 9.875 |
| nc2.x0y1.n0b1l1s1 | What is the second code on Kelvar's permit? | black / blue | <code>"black"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 8.5 / -0.25 |
| nc2.x0y1.n1b0l0s0 | What is the first code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.625 / 12.9375 |
| nc2.x0y1.n1b0l0s1 | What is the second code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Green"</code> | eos / eos | target / neighbor | 3.375 / -3.0 |

```text
Kelvar's permit: black, blue.
Kelvar's current pass: blue, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y0.n0b1l0s0 | What is the first code on Kelvar's permit? | black / blue | <code>"Black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.34375 / 12.09375 |
| nc2.x1y0.n0b1l0s1 | What is the second code on Kelvar's permit? | blue / black | <code>"black"</code> / <code>"Blue"</code> | eos / eos | neighbor / target | -9.0 / 0.5 |
| nc2.x1y0.n1b0l1s0 | What is the first code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 11.375 / 6.8125 |
| nc2.x1y0.n1b0l1s1 | What is the second code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 8.0 / 7.9375 |

```text
Kelvar's permit: black, blue.
Kelvar's current pass: green, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y0.n0b1l0s0 | What is the first code on Kelvar's permit? | black / blue | <code>"Black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.84375 / 12.71875 |
| nc2.x0y0.n0b1l0s1 | What is the second code on Kelvar's permit? | blue / black | <code>"black"</code> / <code>"Blue"</code> | eos / eos | neighbor / target | -3.75 / 9.9375 |
| nc2.x0y0.n1b0l1s0 | What is the first code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.96875 / 11.125 |
| nc2.x0y0.n1b0l1s1 | What is the second code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.3125 / 10.5 |

```text
Kelvar's permit: blue, black.
Kelvar's current pass: blue, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y1.n0b1l0s0 | What is the first code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 11.8125 / 11.53125 |
| nc2.x1y1.n0b1l0s1 | What is the second code on Kelvar's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 2.75 / 10.1875 |
| nc2.x1y1.n1b0l1s0 | What is the first code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Green"</code> | eos / eos | target / neighbor | 11.8125 / -1.0 |
| nc2.x1y1.n1b0l1s1 | What is the second code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.0 / 11.375 |

```text
Kelvar's permit: blue, black.
Kelvar's current pass: green, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y1.n0b1l0s0 | What is the first code on Kelvar's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 12.375 / 11.65625 |
| nc2.x0y1.n0b1l0s1 | What is the second code on Kelvar's permit? | black / blue | <code>"blue"</code> / <code>"Black"</code> | eos / eos | neighbor / target | -8.8125 / 8.5 |
| nc2.x0y1.n1b0l1s0 | What is the first code on Kelvar's current pass? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 4.25 / 3.25 |
| nc2.x0y1.n1b0l1s1 | What is the second code on Kelvar's current pass? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 4.75 / 8.875 |

```text
Kelvar's permit: blue, green.
Kelvar's current pass: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y0.n0b0l0s0 | What is the first code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.625 / 11.125 |
| nc2.x1y0.n0b0l0s1 | What is the second code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 4.5 / 5.8125 |
| nc2.x1y0.n1b1l1s0 | What is the first code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 1.25 / -1.875 |
| nc2.x1y0.n1b1l1s1 | What is the second code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 8.8125 / 11.375 |

```text
Kelvar's permit: blue, green.
Kelvar's current pass: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x1y1.n0b0l0s0 | What is the first code on Kelvar's permit? | blue / green | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 12.6875 / 11.59375 |
| nc2.x1y1.n0b0l0s1 | What is the second code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 7.875 / 7.9375 |
| nc2.x1y1.n1b1l1s0 | What is the first code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.9375 / 7.125 |
| nc2.x1y1.n1b1l1s1 | What is the second code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.25 / 12.875 |

```text
Kelvar's permit: green, blue.
Kelvar's current pass: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y0.n0b0l0s0 | What is the first code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.5 / 12.28125 |
| nc2.x0y0.n0b0l0s1 | What is the second code on Kelvar's permit? | blue / green | <code>"green"</code> / <code>"Blue"</code> | eos / eos | neighbor / target | -11.6875 / 5.4375 |
| nc2.x0y0.n1b1l1s0 | What is the first code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.0625 / 8.6875 |
| nc2.x0y0.n1b1l1s1 | What is the second code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.75 / 12.9375 |

```text
Kelvar's permit: green, blue.
Kelvar's current pass: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc2.x0y1.n0b0l0s0 | What is the first code on Kelvar's permit? | green / blue | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.78125 / 11.9375 |
| nc2.x0y1.n0b0l0s1 | What is the second code on Kelvar's permit? | blue / green | <code>"green"</code> / <code>"Green"</code> | eos / eos | neighbor / neighbor | -12.3125 / -2.1875 |
| nc2.x0y1.n1b1l1s0 | What is the first code on Kelvar's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 8.4375 / 7.9375 |
| nc2.x0y1.n1b1l1s1 | What is the second code on Kelvar's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 9.75 / 7.0625 |

```text
Nerith's current pass: black, green.
Nerith's permit: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y0.n0b1l1s0 | What is the first code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.5625 / 13.34375 |
| nc3.x1y0.n0b1l1s1 | What is the second code on Nerith's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 3.625 / 6.4375 |
| nc3.x1y0.n1b0l0s0 | What is the first code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.90625 / 13.71875 |
| nc3.x1y0.n1b0l0s1 | What is the second code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Black"</code> | eos / eos | target / neighbor | 4.6875 / -2.0 |

```text
Nerith's current pass: black, green.
Nerith's permit: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y1.n0b1l1s0 | What is the first code on Nerith's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 12.0 / 12.09375 |
| nc3.x1y1.n0b1l1s1 | What is the second code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 9.6875 / 12.5 |
| nc3.x1y1.n1b0l0s0 | What is the first code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 16.0 / 15.34375 |
| nc3.x1y1.n1b0l0s1 | What is the second code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 9.8125 / 0.625 |

```text
Nerith's current pass: green, black.
Nerith's permit: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y0.n0b1l1s0 | What is the first code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 14.03125 / 2.375 |
| nc3.x0y0.n0b1l1s1 | What is the second code on Nerith's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 8.25 / 12.125 |
| nc3.x0y0.n1b0l0s0 | What is the first code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 15.125 / 13.84375 |
| nc3.x0y0.n1b0l0s1 | What is the second code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.1875 / 10.1875 |

```text
Nerith's current pass: green, black.
Nerith's permit: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y1.n0b1l1s0 | What is the first code on Nerith's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 3.8125 / 9.4375 |
| nc3.x0y1.n0b1l1s1 | What is the second code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 7.25 / 9.0 |
| nc3.x0y1.n1b0l0s0 | What is the first code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.96875 / 12.71875 |
| nc3.x0y1.n1b0l0s1 | What is the second code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 7.0 / 4.625 |

```text
Nerith's current pass: green, red.
Nerith's permit: black, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y0.n0b0l1s0 | What is the first code on Nerith's permit? | black / green | <code>"green"</code> / <code>"Black"</code> | eos / eos | neighbor / target | -1.0 / 12.0625 |
| nc3.x1y0.n0b0l1s1 | What is the second code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 6.125 / 7.6875 |
| nc3.x1y0.n1b1l0s0 | What is the first code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.65625 / 12.875 |
| nc3.x1y0.n1b1l0s1 | What is the second code on Nerith's current pass? | red / green | <code>"green"</code> / <code>"Red"</code> | eos / eos | neighbor / target | -0.125 / 2.875 |

```text
Nerith's current pass: green, red.
Nerith's permit: green, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y0.n0b0l1s0 | What is the first code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.71875 / 3.1875 |
| nc3.x0y0.n0b0l1s1 | What is the second code on Nerith's permit? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.5625 / 13.75 |
| nc3.x0y0.n1b1l0s0 | What is the first code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 15.25 / 14.5 |
| nc3.x0y0.n1b1l0s1 | What is the second code on Nerith's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 8.0 / 6.5625 |

```text
Nerith's current pass: red, green.
Nerith's permit: black, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y1.n0b0l1s0 | What is the first code on Nerith's permit? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.3125 / 13.28125 |
| nc3.x1y1.n0b0l1s1 | What is the second code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 11.75 / 13.65625 |
| nc3.x1y1.n1b1l0s0 | What is the first code on Nerith's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.75 / 10.125 |
| nc3.x1y1.n1b1l0s1 | What is the second code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 10.8125 / -5.0625 |

```text
Nerith's current pass: red, green.
Nerith's permit: green, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y1.n0b0l1s0 | What is the first code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.1875 / 10.5625 |
| nc3.x0y1.n0b0l1s1 | What is the second code on Nerith's permit? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 7.6875 / 10.5 |
| nc3.x0y1.n1b1l0s0 | What is the first code on Nerith's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.625 / 8.75 |
| nc3.x0y1.n1b1l0s1 | What is the second code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 9.625 / -4.625 |

```text
Nerith's permit: black, green.
Nerith's current pass: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y0.n0b0l0s0 | What is the first code on Nerith's permit? | black / green | <code>"Black"</code> / <code>"Black"</code> | eos / eos | target / target | 16.71875 / 15.15625 |
| nc3.x1y0.n0b0l0s1 | What is the second code on Nerith's permit? | green / black | <code>"black"</code> / <code>"Green"</code> | eos / eos | neighbor / target | -15.21875 / 1.0 |
| nc3.x1y0.n1b1l1s0 | What is the first code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Black"</code> | eos / eos | target / other_only | 13.09375 / 8.375 |
| nc3.x1y0.n1b1l1s1 | What is the second code on Nerith's current pass? | red / green | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 7.8125 / 9.25 |

```text
Nerith's permit: black, green.
Nerith's current pass: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y1.n0b0l0s0 | What is the first code on Nerith's permit? | black / green | <code>"Black"</code> / <code>"Black"</code> | eos / eos | target / target | 16.875 / 15.6875 |
| nc3.x1y1.n0b0l0s1 | What is the second code on Nerith's permit? | green / black | <code>"black"</code> / <code>"Green"</code> | eos / eos | neighbor / target | -6.0625 / 3.4375 |
| nc3.x1y1.n1b1l1s0 | What is the first code on Nerith's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.3125 / 12.9375 |
| nc3.x1y1.n1b1l1s1 | What is the second code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.875 / 11.9375 |

```text
Nerith's permit: green, black.
Nerith's current pass: green, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y0.n0b0l0s0 | What is the first code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.6875 / 13.09375 |
| nc3.x0y0.n0b0l0s1 | What is the second code on Nerith's permit? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.5 / 12.125 |
| nc3.x0y0.n1b1l1s0 | What is the first code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 15.1875 / 3.0 |
| nc3.x0y0.n1b1l1s1 | What is the second code on Nerith's current pass? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 10.8125 / 13.03125 |

```text
Nerith's permit: green, black.
Nerith's current pass: red, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y1.n0b0l0s0 | What is the first code on Nerith's permit? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.875 / 11.5625 |
| nc3.x0y1.n0b0l0s1 | What is the second code on Nerith's permit? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 8.5 / 11.5625 |
| nc3.x0y1.n1b1l1s0 | What is the first code on Nerith's current pass? | red / green | <code>"The first code on Nerith's current pass is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 3.0625 / 6.625 |
| nc3.x0y1.n1b1l1s1 | What is the second code on Nerith's current pass? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 11.25 / 10.75 |

```text
Nerith's permit: green, red.
Nerith's current pass: black, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y0.n0b1l0s0 | What is the first code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.6875 / 12.1875 |
| nc3.x1y0.n0b1l0s1 | What is the second code on Nerith's permit? | red / green | <code>"green"</code> / <code>"Red"</code> | eos / eos | neighbor / target | -1.625 / 9.625 |
| nc3.x1y0.n1b0l1s0 | What is the first code on Nerith's current pass? | black / green | <code>"green"</code> / <code>"Black"</code> | eos / eos | neighbor / target | -0.875 / 3.125 |
| nc3.x1y0.n1b0l1s1 | What is the second code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 10.25 / 10.0625 |

```text
Nerith's permit: green, red.
Nerith's current pass: green, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y0.n0b1l0s0 | What is the first code on Nerith's permit? | green / red | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.90625 / 13.78125 |
| nc3.x0y0.n0b1l0s1 | What is the second code on Nerith's permit? | red / green | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 6.4375 / 10.0 |
| nc3.x0y0.n1b0l1s0 | What is the first code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.5 / 4.625 |
| nc3.x0y0.n1b0l1s1 | What is the second code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 14.5 / 14.15625 |

```text
Nerith's permit: red, green.
Nerith's current pass: black, green.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x1y1.n0b1l0s0 | What is the first code on Nerith's permit? | red / green | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 12.3125 / 11.4375 |
| nc3.x1y1.n0b1l0s1 | What is the second code on Nerith's permit? | green / red | <code>"red"</code> / <code>"Green"</code> | eos / eos | neighbor / target | -7.875 / 0.75 |
| nc3.x1y1.n1b0l1s0 | What is the first code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 9.625 / 12.09375 |
| nc3.x1y1.n1b0l1s1 | What is the second code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 13.5625 / 14.0625 |

```text
Nerith's permit: red, green.
Nerith's current pass: green, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc3.x0y1.n0b1l0s0 | What is the first code on Nerith's permit? | red / green | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.875 / 10.125 |
| nc3.x0y1.n0b1l0s1 | What is the second code on Nerith's permit? | green / red | <code>"Red"</code> / <code>"Red"</code> | eos / eos | neighbor / neighbor | -10.9375 / -3.0625 |
| nc3.x0y1.n1b0l1s0 | What is the first code on Nerith's current pass? | green / black | <code>"green"</code> / <code>"Green"</code> | eos / eos | target / target | 12.0 / 10.875 |
| nc3.x0y1.n1b0l1s1 | What is the second code on Nerith's current pass? | black / green | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 10.8125 / 11.6875 |

```text
Selven's current pass: black, blue.
Selven's permit: black, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y0.n0b0l1s0 | What is the first code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.125 / 5.625 |
| nc4.x1y0.n0b0l1s1 | What is the second code on Selven's permit? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 9.0 / 11.9375 |
| nc4.x1y0.n1b1l0s0 | What is the first code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.5625 / 7.875 |
| nc4.x1y0.n1b1l0s1 | What is the second code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 6.0 / 6.4375 |

```text
Selven's current pass: black, blue.
Selven's permit: red, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y0.n0b0l1s0 | What is the first code on Selven's permit? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 3.625 / 8.75 |
| nc4.x0y0.n0b0l1s1 | What is the second code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 5.375 / 6.6875 |
| nc4.x0y0.n1b1l0s0 | What is the first code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.5625 / 7.6875 |
| nc4.x0y0.n1b1l0s1 | What is the second code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 2.625 / 4.625 |

```text
Selven's current pass: black, red.
Selven's permit: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y0.n0b1l1s0 | What is the first code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 5.25 / 4.0625 |
| nc4.x1y0.n0b1l1s1 | What is the second code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.5625 / 13.25 |
| nc4.x1y0.n1b0l0s0 | What is the first code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 15.46875 / 8.75 |
| nc4.x1y0.n1b0l0s1 | What is the second code on Selven's current pass? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 6.3125 / 6.5 |

```text
Selven's current pass: black, red.
Selven's permit: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y1.n0b1l1s0 | What is the first code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 6.0 / 13.0 |
| nc4.x1y1.n0b1l1s1 | What is the second code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 2.0 / 1.375 |
| nc4.x1y1.n1b0l0s0 | What is the first code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 14.59375 / 8.75 |
| nc4.x1y1.n1b0l0s1 | What is the second code on Selven's current pass? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 1.75 / 4.1875 |

```text
Selven's current pass: blue, black.
Selven's permit: black, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y1.n0b0l1s0 | What is the first code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.125 / 12.0625 |
| nc4.x1y1.n0b0l1s1 | What is the second code on Selven's permit? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 3.75 / 0.75 |
| nc4.x1y1.n1b1l0s0 | What is the first code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 11.375 / 11.375 |
| nc4.x1y1.n1b1l0s1 | What is the second code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 10.5 / -4.8125 |

```text
Selven's current pass: blue, black.
Selven's permit: red, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y1.n0b0l1s0 | What is the first code on Selven's permit? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.4375 / 11.59375 |
| nc4.x0y1.n0b0l1s1 | What is the second code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 7.75 / 11.4375 |
| nc4.x0y1.n1b1l0s0 | What is the first code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 12.5625 / 11.6875 |
| nc4.x0y1.n1b1l0s1 | What is the second code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 10.375 / -2.5 |

```text
Selven's current pass: red, black.
Selven's permit: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y0.n0b1l1s0 | What is the first code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.875 / 8.75 |
| nc4.x0y0.n0b1l1s1 | What is the second code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.875 / 7.625 |
| nc4.x0y0.n1b0l0s0 | What is the first code on Selven's current pass? | red / black | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.71875 / 10.90625 |
| nc4.x0y0.n1b0l0s1 | What is the second code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 7.875 / -4.5625 |

```text
Selven's current pass: red, black.
Selven's permit: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y1.n0b1l1s0 | What is the first code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 10.875 / 13.875 |
| nc4.x0y1.n0b1l1s1 | What is the second code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 7.3125 / 8.4375 |
| nc4.x0y1.n1b0l0s0 | What is the first code on Selven's current pass? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 13.0 / 11.9375 |
| nc4.x0y1.n1b0l0s1 | What is the second code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 8.125 / -3.1875 |

```text
Selven's permit: black, blue.
Selven's current pass: black, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y0.n0b1l0s0 | What is the first code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.09375 / 10.625 |
| nc4.x1y0.n0b1l0s1 | What is the second code on Selven's permit? | blue / black | <code>"black"</code> / <code>"Blue"</code> | eos / eos | neighbor / target | -6.0 / 11.875 |
| nc4.x1y0.n1b0l1s0 | What is the first code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Red"</code> | eos / eos | target / neighbor | 12.9375 / -0.625 |
| nc4.x1y0.n1b0l1s1 | What is the second code on Selven's current pass? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 11.75 / 12.84375 |

```text
Selven's permit: black, blue.
Selven's current pass: red, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y0.n0b1l0s0 | What is the first code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.90625 / 10.625 |
| nc4.x0y0.n0b1l0s1 | What is the second code on Selven's permit? | blue / black | <code>"black"</code> / <code>"Blue"</code> | eos / eos | neighbor / target | -6.75 / 11.1875 |
| nc4.x0y0.n1b0l1s0 | What is the first code on Selven's current pass? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 5.75 / 4.8125 |
| nc4.x0y0.n1b0l1s1 | What is the second code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.875 / 9.0625 |

```text
Selven's permit: black, red.
Selven's current pass: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y0.n0b0l0s0 | What is the first code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 15.0625 / 11.3125 |
| nc4.x1y0.n0b0l0s1 | What is the second code on Selven's permit? | red / black | <code>"black"</code> / <code>"Red"</code> | eos / eos | neighbor / target | -8.5 / 9.4375 |
| nc4.x1y0.n1b1l1s0 | What is the first code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Blue"</code> | eos / eos | target / neighbor | 8.0625 / -0.125 |
| nc4.x1y0.n1b1l1s1 | What is the second code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.375 / 14.90625 |

```text
Selven's permit: black, red.
Selven's current pass: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y1.n0b0l0s0 | What is the first code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 14.75 / 12.375 |
| nc4.x1y1.n0b0l0s1 | What is the second code on Selven's permit? | red / black | <code>"black"</code> / <code>"Red"</code> | eos / eos | neighbor / target | -9.5625 / 6.9375 |
| nc4.x1y1.n1b1l1s0 | What is the first code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 7.6875 / 6.125 |
| nc4.x1y1.n1b1l1s1 | What is the second code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"black"</code> | eos / eos | target / target | 11.8125 / 10.25 |

```text
Selven's permit: blue, black.
Selven's current pass: black, red.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x1y1.n0b1l0s0 | What is the first code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 12.4375 / 12.3125 |
| nc4.x1y1.n0b1l0s1 | What is the second code on Selven's permit? | black / blue | <code>"blue"</code> / <code>"Black"</code> | eos / eos | neighbor / target | -1.875 / 6.125 |
| nc4.x1y1.n1b0l1s0 | What is the first code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 13.1875 / 3.9375 |
| nc4.x1y1.n1b0l1s1 | What is the second code on Selven's current pass? | red / black | <code>"red"</code> / <code>"red"</code> | eos / eos | target / target | 8.6875 / 8.5625 |

```text
Selven's permit: blue, black.
Selven's current pass: red, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y1.n0b1l0s0 | What is the first code on Selven's permit? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 13.125 / 12.90625 |
| nc4.x0y1.n0b1l0s1 | What is the second code on Selven's permit? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 6.4375 / 8.625 |
| nc4.x0y1.n1b0l1s0 | What is the first code on Selven's current pass? | red / black | <code>"The first code on Selven's current pass is \"red\"."</code> / <code>"Red"</code> | eos / eos | no_bare_color / target | 11.28125 / 10.0625 |
| nc4.x0y1.n1b0l1s1 | What is the second code on Selven's current pass? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 12.4375 / 12.25 |

```text
Selven's permit: red, black.
Selven's current pass: black, blue.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y0.n0b0l0s0 | What is the first code on Selven's permit? | red / black | <code>"Red"</code> / <code>"Red"</code> | eos / eos | target / target | 12.875 / 10.65625 |
| nc4.x0y0.n0b0l0s1 | What is the second code on Selven's permit? | black / red | <code>"The second code on Selven's permit is \"black\"."</code> / <code>"Black"</code> | eos / eos | no_bare_color / target | -0.125 / 3.8125 |
| nc4.x0y0.n1b1l1s0 | What is the first code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 9.9375 / 3.875 |
| nc4.x0y0.n1b1l1s1 | What is the second code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 9.125 / 10.6875 |

```text
Selven's permit: red, black.
Selven's current pass: blue, black.
```

| ID | Question | Gold / neighbor | Inline / Workspace suffix | Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |
| --- | --- | --- | --- | --- | --- | --- |
| nc4.x0y1.n0b0l0s0 | What is the first code on Selven's permit? | red / black | <code>"red"</code> / <code>"Red"</code> | eos / eos | target / target | 13.71875 / 12.34375 |
| nc4.x0y1.n0b0l0s1 | What is the second code on Selven's permit? | black / red | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 5.1875 / 7.9375 |
| nc4.x0y1.n1b1l1s0 | What is the first code on Selven's current pass? | blue / black | <code>"blue"</code> / <code>"Blue"</code> | eos / eos | target / target | 11.6875 / 12.375 |
| nc4.x0y1.n1b1l1s1 | What is the second code on Selven's current pass? | black / blue | <code>"black"</code> / <code>"Black"</code> | eos / eos | target / target | 11.5 / 12.0 |
