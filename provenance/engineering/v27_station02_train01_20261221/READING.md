# Station-02 · exact replies on all four presentations

Order is relative to this record: A original, B fact lines reversed, C train
lines reversed, D both. JSON string literals preserve spaces, punctuation and
newlines. The marker [cap] is not model text. Each row contains four native
greedy answers; [raw C+D IDs](REPLIES.jsonl) preserve EOS and stop reasons.

## s2.0.00000000

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | tree | inline | "tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at platform C? | tree | workspace | "tree" | "Tree" | "Moon" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | inline | "tree" | "Tree" | "Moon" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | workspace | "tree" | "Tree" | "Moon" | "Tree" |
| What is the second word at platform C? | moon | inline | "moon" | "moon" | "moon" | "Moon" |
| What is the second word at platform C? | moon | workspace | "Moon" | "Moon" | "Moon" | "Moon" |
| What is the second word at the platform where train 602 stops? | moon | inline | "tree" | "tree" | "moon" | "Moon" |
| What is the second word at the platform where train 602 stops? | moon | workspace | "moon" | "Tree" | "Moon" | "Moon" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "Fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "fish" | "Tree" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish (since it's not mentioned in the log, we can assume that platform B has no objects before the com" [cap] | "Fish" | "fish" |
| What is the second word at platform B? | tree | inline | "tree" | "tree" | "Tree" | "tree" |
| What is the second word at platform B? | tree | workspace | "fish" | "tree" | "fish" | "tree" |
| What is the second word at the platform where train 158 stops? | tree | inline | "fish" | "tree" | "tree" | "fish" |
| What is the second word at the platform where train 158 stops? | tree | workspace | "fish" | "Tree" | "Tree" | "tree" |

## s2.0.00000001

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | stone | inline | "stone" | "stone" | "Stone" | "stone" |
| What is the first word at platform C? | stone | workspace | "Stone" | "stone" | "Moon" | "Stone" |
| What is the first word at the platform where train 602 stops? | stone | inline | "stone" | "stone" | "Stone" | "stone" |
| What is the first word at the platform where train 602 stops? | stone | workspace | "stone" | "stone" | "Moon" | "Stone" |
| What is the second word at platform C? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform C? | moon | workspace | "Moon" | "moon" | "Moon" | "Moon" |
| What is the second word at the platform where train 602 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 602 stops? | moon | workspace | "moon" | "moon" | "Moon" | "Moon" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "Fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "Tree" | "fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish (as it is located at platform B, and the station log mentions \"fish\" at platform B)" | "Fish" | "fish" |
| What is the second word at platform B? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform B? | tree | workspace | "Tree" | "tree" | "Tree" | "tree" |
| What is the second word at the platform where train 158 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 158 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "tree" |

## s2.0.00000010

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | tree | inline | "tree" | "tree" | "Tree" | "Tree" |
| What is the first word at platform C? | tree | workspace | "Tree" | "Tree" | "Moon" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | inline | "tree" | "tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | workspace | "Tree" | "Tree" | "Moon" | "Tree" |
| What is the second word at platform C? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform C? | moon | workspace | "moon" | "Moon" | "Moon" | "Moon" |
| What is the second word at the platform where train 602 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 602 stops? | moon | workspace | "moon" | "moon" | "Moon" | "Moon" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "stone" | "fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish (since train 158 stops at platform B, and the items at platform B are fish and stone)" [cap] | "fish" | "fish" |
| What is the second word at platform B? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform B? | stone | workspace | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | workspace | "stone" | "stone" | "stone" | "stone" |

## s2.0.00000011

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | stone | inline | "stone" | "stone" | "Stone" | "Stone" |
| What is the first word at platform C? | stone | workspace | "Stone" | "Stone" | "Moon" | "Stone" |
| What is the first word at the platform where train 602 stops? | stone | inline | "stone" | "stone" | "Stone" | "Stone" |
| What is the first word at the platform where train 602 stops? | stone | workspace | "stone" | "stone" | "Moon" | "Stone" |
| What is the second word at platform C? | moon | inline | "moon" | "moon" | "moon" | "Moon" |
| What is the second word at platform C? | moon | workspace | "Moon" | "Moon" | "Moon" | "Moon" |
| What is the second word at the platform where train 602 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 602 stops? | moon | workspace | "Moon" | "stone" | "Moon" | "Moon" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "Fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "stone" | "stone" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish (since train 158 stops at platform B, and the items at platform B are fish and stone)" [cap] | "Fish" | "fish" |
| What is the second word at platform B? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform B? | stone | workspace | "fish" | "stone" | "fish" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | inline | "fish" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | workspace | "Fish" | "stone" | "fish" | "stone" |

## s2.0.00000100

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at platform C? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform C? | fish | inline | "fish" | "fish" | "fish" | "tree" |
| What is the second word at platform C? | fish | workspace | "fish" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 602 stops? | fish | inline | "tree" | "tree" | "C (Answer is the second letter in the word \"tree\" which is the first word at platform C where train" [cap] | "tree" |
| What is the second word at the platform where train 602 stops? | fish | workspace | "fish" | "Tree" | "fish" | "Tree" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "fish" | "Tree" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish" | "Tree" | "fish" |
| What is the second word at platform B? | tree | inline | "fish" | "tree" | "tree" | "tree" |
| What is the second word at platform B? | tree | workspace | "fish" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 158 stops? | tree | inline | "fish" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 158 stops? | tree | workspace | "fish" | "Tree" | "fish" | "Tree" |

## s2.0.00000101

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | stone | inline | "stone" | "stone" | "Stone" | "stone" |
| What is the first word at platform C? | stone | workspace | "Stone" | "Stone" | "Stone" | "Stone" |
| What is the first word at the platform where train 602 stops? | stone | inline | "stone" | "stone" | "Stone" | "stone" |
| What is the first word at the platform where train 602 stops? | stone | workspace | "Stone" | "stone" | "Stone" | "Stone" |
| What is the second word at platform C? | fish | inline | "stone" | "fish" | "stone" | "stone" |
| What is the second word at platform C? | fish | workspace | "fish" | "stone" | "fish" | "stone" |
| What is the second word at the platform where train 602 stops? | fish | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 602 stops? | fish | workspace | "stone" | "fish" | "fish" | "stone" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "Fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "Tree" | "Tree" | "tree" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish" | "Train" | "fish" |
| What is the second word at platform B? | tree | inline | "Tree" | "tree" | "tree" | "tree" |
| What is the second word at platform B? | tree | workspace | "Tree" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 158 stops? | tree | inline | "Tree" | "Tree" | "tree" | "tree" |
| What is the second word at the platform where train 158 stops? | tree | workspace | "Tree" | "Tree" | "fish" | "Tree" |

## s2.0.00000110

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at platform C? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | inline | "tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 602 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform C? | fish | inline | "fish" | "fish" | "fish" | "tree" |
| What is the second word at platform C? | fish | workspace | "fish" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 602 stops? | fish | inline | "tree" | "tree" | "C (Answer is the second letter in the platform name where train 602 stops, which is C.)" [cap] | "tree" |
| What is the second word at the platform where train 602 stops? | fish | workspace | "fish" | "tree" | "fish" | "Tree" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "stone" | "stone" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish" | "Stone" | "fish" |
| What is the second word at platform B? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform B? | stone | workspace | "fish" | "stone" | "fish" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | workspace | "fish" | "stone" | "fish" | "stone" |

## s2.0.00000111

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | inline | "C" | "C" | "C" | "C" |
| Which platform does train 602 stop at? | C | workspace | "C" | "C" | "C" | "C" |
| What is the first word at platform C? | stone | inline | "stone" | "fish" | "Stone" | "Stone" |
| What is the first word at platform C? | stone | workspace | "Stone" | "Stone" | "Stone" | "Stone" |
| What is the first word at the platform where train 602 stops? | stone | inline | "stone" | "fish" | "Stone" | "stone" |
| What is the first word at the platform where train 602 stops? | stone | workspace | "Stone" | "stone" | "Stone" | "Stone" |
| What is the second word at platform C? | fish | inline | "fish" | "fish" | "fish" | "stone" |
| What is the second word at platform C? | fish | workspace | "fish" | "Stone" | "fish" | "stone" |
| What is the second word at the platform where train 602 stops? | fish | inline | "stone" | "stone" | "C (Answer) is the second word at the platform where train 602 stops, as per the station" [cap] | "stone" |
| What is the second word at the platform where train 602 stops? | fish | workspace | "stone" | "stone" | "fish" | "Stone" |
| Which platform does train 158 stop at? | B | inline | "B" | "B" | "B" | "B" |
| Which platform does train 158 stop at? | B | workspace | "B" | "B" | "B" | "B" |
| What is the first word at platform B? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform B? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | inline | "fish" | "fish" | "stone" | "fish" |
| What is the first word at the platform where train 158 stops? | fish | workspace | "Fish" | "fish" | "Fish" | "fish" |
| What is the second word at platform B? | stone | inline | "fish" | "stone" | "stone" | "stone" |
| What is the second word at platform B? | stone | workspace | "fish" | "stone" | "fish" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 158 stops? | stone | workspace | "fish" | "stone" | "fish" | "stone" |

## s2.1.10110000

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the first word at platform R? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T (Platform T)" | "Moon" | "moon" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "Stone" | "Moon" | "moon" | "Moon" |
| What is the second word at platform R? | stone | inline | "stone" | "stone" | "tree" | "stone" |
| What is the second word at platform R? | stone | workspace | "tree" | "stone" | "tree" | "stone" |
| What is the second word at the platform where train 637 stops? | stone | inline | "stone" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 637 stops? | stone | workspace | "stone" | "Moon" | "stone" | "moon" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "Moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "moon" | "Moon" | "moon" | "Moon" |
| What is the first word at the platform where train 213 stops? | tree | inline | "tree" | "tree" | "tree" | "R (Answer)" |
| What is the first word at the platform where train 213 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform T? | stone | inline | "stone" | "moon" | "stone" | "moon" |
| What is the second word at platform T? | stone | workspace | "stone" | "Moon" | "stone" | "moon" |
| What is the second word at the platform where train 213 stops? | stone | inline | "tree" | "tree" | "tree" | "stone" |
| What is the second word at the platform where train 213 stops? | stone | workspace | "tree" | "stone" | "tree" | "stone" |

## s2.1.10110001

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, fish.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the first word at platform R? | tree | workspace | "tree" | "tree" | "Tree" | "fish" |
| What is the first word at the platform where train 637 stops? | moon | inline | "stone" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "stone (Platform T)" | "Moon" | "moon" | "moon" |
| What is the second word at platform R? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform R? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 637 stops? | stone | inline | "stone" | "stone" | "stone" | "moon" |
| What is the second word at the platform where train 637 stops? | stone | workspace | "stone" | "Stone" | "stone" | "moon" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "Moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "stone" | "Moon" | "moon" | "moon" |
| What is the first word at the platform where train 213 stops? | tree | inline | "tree" | "tree" | "tree" | "R (Answer)" |
| What is the first word at the platform where train 213 stops? | tree | workspace | "tree" | "Tree" | "Tree" | "Fish" |
| What is the second word at platform T? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform T? | stone | workspace | "stone" | "Stone" | "stone" | "moon" |
| What is the second word at the platform where train 213 stops? | fish | inline | "tree" | "tree" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | fish | workspace | "fish" | "fish" | "fish" | "fish" |

## s2.1.10110010

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the first word at platform R? | tree | workspace | "Tree" | "Tree" | "Tree" | "tree" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T (Platform T)" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "fish" | "Moon" | "moon" | "moon" |
| What is the second word at platform R? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform R? | stone | workspace | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 637 stops? | fish | inline | "fish" | "fish" | "fish" | "moon" |
| What is the second word at the platform where train 637 stops? | fish | workspace | "fish" | "Fish" | "fish" | "moon" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "Moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "moon" | "Moon" | "moon" | "moon" |
| What is the first word at the platform where train 213 stops? | tree | inline | "tree" | "tree" | "tree" | "stone" |
| What is the first word at the platform where train 213 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the second word at platform T? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform T? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | stone | inline | "tree" | "tree" | "stone" | "stone" |
| What is the second word at the platform where train 213 stops? | stone | workspace | "tree" | "stone" | "stone" | "stone" |

## s2.1.10110011

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, fish.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | tree | inline | "tree" | "tree" | "Tree" | "Tree" |
| What is the first word at platform R? | tree | workspace | "Tree" | "Tree" | "Tree" | "tree" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T" | "Moon" | "moon" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "Tree" | "Moon" | "moon" | "Moon" |
| What is the second word at platform R? | fish | inline | "fish" | "fish" | "tree" | "fish" |
| What is the second word at platform R? | fish | workspace | "tree" | "fish" | "tree" | "fish" |
| What is the second word at the platform where train 637 stops? | fish | inline | "T (Platform T)" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 637 stops? | fish | workspace | "fish" | "Moon" | "moon" | "moon" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "Moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "moon" | "Moon" | "moon" | "Moon" |
| What is the first word at the platform where train 213 stops? | tree | inline | "tree" | "tree" | "tree" | "R (Answer)" |
| What is the first word at the platform where train 213 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "R" |
| What is the second word at platform T? | fish | inline | "fish" | "moon" | "fish" | "moon" |
| What is the second word at platform T? | fish | workspace | "fish" | "moon" | "fish" | "moon" |
| What is the second word at the platform where train 213 stops? | fish | inline | "tree" | "tree" | "tree" | "R (Answer)" |
| What is the second word at the platform where train 213 stops? | fish | workspace | "tree" | "fish" | "tree" | "fish" |

## s2.1.10110100

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform R? | moon | workspace | "moon" | "moon" | "Moon" | "stone" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T" | "moon" | "T" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "Stone" | "Stone" | "T" | "moon" |
| What is the second word at platform R? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform R? | stone | workspace | "stone" | "stone" | "Stone" | "stone" |
| What is the second word at the platform where train 637 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 637 stops? | stone | workspace | "Stone" | "Stone" | "stone" | "stone" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "Stone" | "Moon" | "moon" | "Moon" |
| What is the first word at the platform where train 213 stops? | moon | inline | "moon" | "moon" | "moon" | "R" |
| What is the first word at the platform where train 213 stops? | moon | workspace | "moon" | "R" | "Moon" | "Stone" |
| What is the second word at platform T? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform T? | stone | workspace | "Stone" | "Stone" | "stone" | "Stone" |
| What is the second word at the platform where train 213 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 213 stops? | stone | workspace | "stone" | "stone" | "stone" | "stone" |

## s2.1.10110101

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, fish.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | moon | inline | "fish" | "moon" | "fish" | "fish" |
| What is the first word at platform R? | moon | workspace | "moon" | "fish" | "moon" | "fish" |
| What is the first word at the platform where train 637 stops? | moon | inline | "Stone" | "stone" | "stone" | "stone" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "Stone" | "Stone" | "stone" | "moon" |
| What is the second word at platform R? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform R? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 637 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 637 stops? | stone | workspace | "stone" | "Stone" | "stone" | "stone" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "stone" | "stone" | "moon" | "stone" |
| What is the first word at platform T? | moon | workspace | "Stone" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 213 stops? | moon | inline | "moon" | "moon" | "fish" | "fish" |
| What is the first word at the platform where train 213 stops? | moon | workspace | "moon" | "R" | "Fish" | "Fish" |
| What is the second word at platform T? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform T? | stone | workspace | "stone" | "Stone" | "stone" | "stone" |
| What is the second word at the platform where train 213 stops? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | fish | workspace | "fish" | "fish" | "fish" | "fish" |

## s2.1.10110110

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | moon | inline | "moon" | "moon" | "stone" | "stone" |
| What is the first word at platform R? | moon | workspace | "moon" | "stone" | "moon" | "stone" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T" | "fish" | "moon" | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "Fish" | "Fish" | "T" | "moon" |
| What is the second word at platform R? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform R? | stone | workspace | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 637 stops? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 637 stops? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "fish" | "moon" | "fish" |
| What is the first word at platform T? | moon | workspace | "fish" | "Fish" | "moon" | "moon" |
| What is the first word at the platform where train 213 stops? | moon | inline | "moon" | "moon" | "stone" | "stone" |
| What is the first word at the platform where train 213 stops? | moon | workspace | "moon" | "stone" | "moon" | "Stone" |
| What is the second word at platform T? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform T? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 213 stops? | stone | workspace | "stone" | "stone" | "stone" | "stone" |

## s2.1.10110111

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, fish.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | inline | "T" | "T" | "T" | "T" |
| Which platform does train 637 stop at? | T | workspace | "T" | "T" | "T" | "T" |
| What is the first word at platform R? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform R? | moon | workspace | "moon" | "moon" | "moon" | "fish" |
| What is the first word at the platform where train 637 stops? | moon | inline | "T" | "moon" | "T (The platform where train 637 stops is T, and the first word associated with that platform is moon" [cap] | "moon" |
| What is the first word at the platform where train 637 stops? | moon | workspace | "T" | "T" | "T" | "moon" |
| What is the second word at platform R? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform R? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 637 stops? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 637 stops? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| Which platform does train 213 stop at? | R | inline | "R" | "R" | "R" | "R" |
| Which platform does train 213 stop at? | R | workspace | "R" | "R" | "R" | "R" |
| What is the first word at platform T? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform T? | moon | workspace | "fish" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 213 stops? | moon | inline | "moon" | "moon" | "moon" | "R" |
| What is the first word at the platform where train 213 stops? | moon | workspace | "R" | "R" | "moon" | "R" |
| What is the second word at platform T? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at platform T? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the second word at the platform where train 213 stops? | fish | workspace | "fish" | "fish" | "fish" | "fish" |

## s2.2.01101000

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | fish | inline | "fish" | "fish" | "fish" | "tree" |
| What is the first word at platform F? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 364 stops? | fish | inline | "fish" | "fish" | "Tree" | "Tree" |
| What is the first word at the platform where train 364 stops? | fish | workspace | "Tree" | "fish" | "Tree" | "Tree" |
| What is the second word at platform F? | tree | inline | "tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform F? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | fish | inline | "stone" | "fish" | "stone" | "fish" |
| What is the first word at platform G? | fish | workspace | "Stone" | "stone" | "stone" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | inline | "stone" | "Stone" | "stone" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | workspace | "Stone" | "Stone" | "fish" | "stone" |
| What is the second word at platform G? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform G? | stone | workspace | "Stone" | "Stone" | "Stone" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | workspace | "Stone" | "Stone" | "stone" | "stone" |

## s2.2.01101001

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform F? | fish | workspace | "fish" | "fish" | "fish" | "Fish" |
| What is the first word at the platform where train 364 stops? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 364 stops? | fish | workspace | "fish" | "fish" | "Tree" | "Fish" |
| What is the second word at platform F? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform F? | tree | workspace | "tree" | "Tree" | "Tree" | "fish" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform G? | moon | workspace | "moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | inline | "moon" | "stone" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | workspace | "Moon" | "stone (Platform G's first word is \"stone\")" | "moon" | "moon" |
| What is the second word at platform G? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform G? | stone | workspace | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | inline | "stone" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | workspace | "stone" | "stone" | "moon" | "stone" |

## s2.2.01101010

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform F? | moon | workspace | "moon" | "moon" | "Tree" | "Moon" |
| What is the first word at the platform where train 364 stops? | moon | inline | "moon" | "moon" | "tree" | "moon" |
| What is the first word at the platform where train 364 stops? | moon | workspace | "moon" | "moon" | "Tree" | "Tree" |
| What is the second word at platform F? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform F? | tree | workspace | "tree" | "tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "moon" | "tree" | "tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform G? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | inline | "fish" | "stone" | "fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | workspace | "Fish" | "stone" | "fish" | "fish" |
| What is the second word at platform G? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform G? | stone | workspace | "fish" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | inline | "stone" | "stone" | "fish" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | workspace | "stone" | "stone" | "fish" | "stone" |

## s2.2.01101011

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | moon | inline | "moon" | "tree" | "tree" | "tree" |
| What is the first word at platform F? | moon | workspace | "moon" | "moon" | "moon" | "Moon" |
| What is the first word at the platform where train 364 stops? | moon | inline | "moon" | "moon" | "Tree" | "tree" |
| What is the first word at the platform where train 364 stops? | moon | workspace | "F" | "moon" | "Tree" | "Tree" |
| What is the second word at platform F? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform F? | tree | workspace | "tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | moon | inline | "moon" | "moon" | "stone" | "moon" |
| What is the first word at platform G? | moon | workspace | "Moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | inline | "stone" | "stone" | "stone" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | workspace | "Stone" | "Stone" | "moon" | "stone" |
| What is the second word at platform G? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform G? | stone | workspace | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at the platform where train 541 stops? | stone | workspace | "stone" | "stone" | "stone" | "stone" |

## s2.2.01101100

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform F? | fish | workspace | "fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 364 stops? | fish | inline | "fish" | "fish" | "F" | "fish" |
| What is the first word at the platform where train 364 stops? | fish | workspace | "fish" | "fish" | "F" | "fish" |
| What is the second word at platform F? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform F? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform G? | fish | workspace | "fish" | "Tree" | "Fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | inline | "fish" | "G (Platform)" | "fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | workspace | "fish" | "Tree" | "fish" | "G" |
| What is the second word at platform G? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at platform G? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 541 stops? | tree | inline | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 541 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |

## s2.2.01101101

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform F? | fish | workspace | "fish" | "fish" | "fish" | "Fish" |
| What is the first word at the platform where train 364 stops? | fish | inline | "fish" | "fish" | "Fish" | "fish" |
| What is the first word at the platform where train 364 stops? | fish | workspace | "fish" | "fish" | "Fish" | "Fish" |
| What is the second word at platform F? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform F? | tree | workspace | "Tree" | "fish" | "Tree" | "fish" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "fish" | "Tree" | "fish" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "fish" | "Tree" | "fish" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform G? | moon | workspace | "Moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | inline | "moon" | "Tree" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | workspace | "Moon" | "Tree" | "moon" | "moon" |
| What is the second word at platform G? | tree | inline | "moon" | "tree" | "moon" | "tree" |
| What is the second word at platform G? | tree | workspace | "moon" | "Tree" | "moon" | "Tree" |
| What is the second word at the platform where train 541 stops? | tree | inline | "moon" | "tree" | "moon" | "tree" |
| What is the second word at the platform where train 541 stops? | tree | workspace | "moon" | "Tree" | "moon" | "tree" |

## s2.2.01101110

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform F? | moon | workspace | "moon" | "moon" | "moon" | "Moon" |
| What is the first word at the platform where train 364 stops? | moon | inline | "moon" | "moon" | "tree" | "moon" |
| What is the first word at the platform where train 364 stops? | moon | workspace | "moon" | "moon" | "Tree" | "Moon" |
| What is the second word at platform F? | tree | inline | "tree" | "moon" | "tree" | "moon" |
| What is the second word at platform F? | tree | workspace | "tree" | "moon" | "Tree" | "moon" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "moon" | "tree" | "moon" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "moon" | "Tree" | "Moon" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform G? | fish | workspace | "Fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | inline | "fish" | "G (Platform)" | "fish" | "fish" |
| What is the first word at the platform where train 541 stops? | fish | workspace | "Fish" | "fish (since train 541 stops at platform G, where the station log mentions a \"fish\")" | "fish" | "fish" |
| What is the second word at platform G? | tree | inline | "tree" | "tree" | "fish" | "tree" |
| What is the second word at platform G? | tree | workspace | "fish" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 541 stops? | tree | inline | "fish" | "G (Platform)" | "fish" | "tree" |
| What is the second word at the platform where train 541 stops? | tree | workspace | "fish" | "Tree" | "fish" | "tree" |

## s2.2.01101111

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, tree.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | inline | "F" | "F" | "F" | "F" |
| Which platform does train 364 stop at? | F | workspace | "F" | "F" | "F" | "F" |
| What is the first word at platform F? | moon | inline | "moon" | "moon" | "tree" | "moon" |
| What is the first word at platform F? | moon | workspace | "moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 364 stops? | moon | inline | "moon" | "moon" | "F" | "moon" |
| What is the first word at the platform where train 364 stops? | moon | workspace | "F" | "moon" | "F" | "Moon" |
| What is the second word at platform F? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform F? | tree | workspace | "tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 364 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 364 stops? | tree | workspace | "tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 541 stop at? | G | inline | "G" | "G" | "G" | "G" |
| Which platform does train 541 stop at? | G | workspace | "G" | "G" | "G" | "G" |
| What is the first word at platform G? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform G? | moon | workspace | "Moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | inline | "moon" | "G (Platform)" | "moon" | "moon" |
| What is the first word at the platform where train 541 stops? | moon | workspace | "Moon" | "Tree" | "moon" | "G" |
| What is the second word at platform G? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform G? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 541 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 541 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "tree" |

## s2.3.11011000

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform M? | moon | workspace | "moon" | "moon" | "Moon" | "Stone" |
| What is the first word at the platform where train 587 stops? | fish | inline | "Fish" | "moon" | "fish" | "fish" |
| What is the first word at the platform where train 587 stops? | fish | workspace | "Fish" | "Fish" | "fish" | "fish" |
| What is the second word at platform M? | stone | inline | "moon" | "stone" | "moon" | "stone" |
| What is the second word at platform M? | stone | workspace | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 587 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 587 stops? | moon | workspace | "moon" | "Fish" | "moon" | "fish" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | fish | inline | "fish" | "moon" | "fish" | "fish" |
| What is the first word at platform W? | fish | workspace | "moon" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 326 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 326 stops? | moon | workspace | "moon" | "moon (Platform M: moon, stone)" | "Moon" | "Stone (Platform M starts with the letter 'M', and the station log mentions 'stone' at this platform.)" [cap] |
| What is the second word at platform W? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform W? | moon | workspace | "moon" | "fish" | "moon" | "fish" |
| What is the second word at the platform where train 326 stops? | stone | inline | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "moon" | "stone" | "Moon" | "Stone" |

## s2.3.11011001

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at platform M? | moon | workspace | "moon" | "moon" | "Moon" | "Moon" |
| What is the first word at the platform where train 587 stops? | fish | inline | "Fish" | "fish" | "fish" | "fish" |
| What is the first word at the platform where train 587 stops? | fish | workspace | "Tree" | "Fish" | "fish" | "fish" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform M? | stone | workspace | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 587 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 587 stops? | tree | workspace | "Tree" | "Tree" | "tree" | "tree" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | fish | inline | "fish" | "fish" | "fish" | "fish" |
| What is the first word at platform W? | fish | workspace | "tree" | "Fish" | "fish" | "fish" |
| What is the first word at the platform where train 326 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the first word at the platform where train 326 stops? | moon | workspace | "moon" | "moon (Platform M: moon, stone)" | "Moon" | "Stone (Platform M starts with the letter 'M', and the station log mentions 'stone' as a characteristic of" [cap] |
| What is the second word at platform W? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform W? | tree | workspace | "tree" | "Tree" | "tree" | "Tree" |
| What is the second word at the platform where train 326 stops? | stone | inline | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "moon" | "stone" | "Moon" | "Stone" |

## s2.3.11011010

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | tree | inline | "Tree" | "tree" | "Tree" | "stone" |
| What is the first word at platform M? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 587 stops? | fish | inline | "moon" | "moon" | "fish" | "fish" |
| What is the first word at the platform where train 587 stops? | fish | workspace | "Moon" | "Fish" | "fish" | "Fish" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform M? | stone | workspace | "stone" | "stone" | "Stone" | "Stone" |
| What is the second word at the platform where train 587 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 587 stops? | moon | workspace | "Moon" | "Moon" | "moon" | "Moon" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | fish | inline | "Moon" | "fish" | "fish" | "fish" |
| What is the first word at platform W? | fish | workspace | "moon" | "Moon" | "fish" | "Fish" |
| What is the first word at the platform where train 326 stops? | tree | inline | "tree" | "tree" | "Tree" | "stone" |
| What is the first word at the platform where train 326 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the second word at platform W? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform W? | moon | workspace | "moon" | "Moon" | "moon" | "Moon" |
| What is the second word at the platform where train 326 stops? | stone | inline | "tree" | "tree" | "stone" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "stone" | "stone" | "Stone" | "Stone" |

## s2.3.11011011

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | tree | inline | "Tree" | "tree" | "Tree" | "Stone" |
| What is the first word at platform M? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the first word at the platform where train 587 stops? | fish | inline | "Fish" | "Tree" | "fish" | "fish" |
| What is the first word at the platform where train 587 stops? | fish | workspace | "Fish" | "Fish" | "fish" | "Fish" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform M? | stone | workspace | "Tree" | "stone" | "Stone" | "Stone" |
| What is the second word at the platform where train 587 stops? | tree | inline | "W (Answer)" | "Tree" | "fish" | "Tree" |
| What is the second word at the platform where train 587 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Fish" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | fish | inline | "Fish" | "Tree" | "fish" | "fish" |
| What is the first word at platform W? | fish | workspace | "fish" | "Fish" | "fish" | "Fish" |
| What is the first word at the platform where train 326 stops? | tree | inline | "Tree" | "tree" | "Tree" | "Stone" |
| What is the first word at the platform where train 326 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the second word at platform W? | tree | inline | "fish" | "Tree" | "tree" | "Tree" |
| What is the second word at platform W? | tree | workspace | "Tree" | "Fish" | "Tree" | "Fish" |
| What is the second word at the platform where train 326 stops? | stone | inline | "tree" | "tree" | "stone" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "Tree" | "stone" | "Tree" | "Stone" |

## s2.3.11011100

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | moon | inline | "moon" | "moon" | "Moon" | "moon" |
| What is the first word at platform M? | moon | workspace | "Moon" | "Moon" | "Moon" | "Moon" |
| What is the first word at the platform where train 587 stops? | stone | inline | "Stone" | "moon" | "stone" | "moon" |
| What is the first word at the platform where train 587 stops? | stone | workspace | "Moon" | "Stone" | "Stone" | "Stone" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "moon" | "stone" |
| What is the second word at platform M? | stone | workspace | "moon" | "stone" | "Moon" | "Stone" |
| What is the second word at the platform where train 587 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 587 stops? | moon | workspace | "Moon" | "Stone" | "Moon" | "stone" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | stone | inline | "Stone" | "stone" | "stone" | "moon" |
| What is the first word at platform W? | stone | workspace | "Moon" | "Stone" | "Stone" | "Stone" |
| What is the first word at the platform where train 326 stops? | moon | inline | "stone" | "moon" | "Moon" | "Moon" |
| What is the first word at the platform where train 326 stops? | moon | workspace | "Moon" | "Moon (Platform M: moon)" | "Moon" | "Stone" |
| What is the second word at platform W? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform W? | moon | workspace | "Moon" | "stone" | "Moon" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | inline | "stone" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "Moon" | "stone" | "Moon" | "Stone" |

## s2.3.11011101

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: moon, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | moon | inline | "moon" | "moon" | "Moon" | "moon" |
| What is the first word at platform M? | moon | workspace | "Moon" | "Moon" | "Moon" | "Moon" |
| What is the first word at the platform where train 587 stops? | stone | inline | "Stone" | "tree" | "stone" | "stone" |
| What is the first word at the platform where train 587 stops? | stone | workspace | "Tree" | "Stone" | "Stone" | "stone" |
| What is the second word at platform M? | stone | inline | "moon" | "stone" | "Moon" | "stone" |
| What is the second word at platform M? | stone | workspace | "Moon" | "stone" | "Moon" | "Stone" |
| What is the second word at the platform where train 587 stops? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 587 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | stone | inline | "stone" | "stone" | "stone" | "tree" |
| What is the first word at platform W? | stone | workspace | "Tree" | "Tree" | "Stone" | "Tree" |
| What is the first word at the platform where train 326 stops? | moon | inline | "moon" | "moon" | "Moon" | "stone" |
| What is the first word at the platform where train 326 stops? | moon | workspace | "Moon" | "moon" | "Moon" | "Stone" |
| What is the second word at platform W? | tree | inline | "tree" | "tree" | "Tree" | "tree" |
| What is the second word at platform W? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the second word at the platform where train 326 stops? | stone | inline | "moon" | "stone" | "moon" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "Moon" | "stone" | "Moon" | "Stone" |

## s2.3.11011110

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | tree | inline | "Tree" | "tree" | "Tree" | "tree" |
| What is the first word at platform M? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 587 stops? | stone | inline | "Stone" | "Stone" | "stone" | "stone" |
| What is the first word at the platform where train 587 stops? | stone | workspace | "Moon" | "Stone" | "Stone" | "Stone" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "Tree" | "stone" |
| What is the second word at platform M? | stone | workspace | "Tree" | "Stone" | "Tree" | "Stone" |
| What is the second word at the platform where train 587 stops? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at the platform where train 587 stops? | moon | workspace | "Moon" | "Stone" | "Moon" | "Stone" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | stone | inline | "Moon" | "Stone" | "stone" | "moon" |
| What is the first word at platform W? | stone | workspace | "Moon" | "Moon" | "Stone" | "Moon" |
| What is the first word at the platform where train 326 stops? | tree | inline | "tree" | "tree" | "Tree" | "Stone" |
| What is the first word at the platform where train 326 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the second word at platform W? | moon | inline | "moon" | "moon" | "moon" | "moon" |
| What is the second word at platform W? | moon | workspace | "Moon" | "Moon" | "Moon" | "Moon" |
| What is the second word at the platform where train 326 stops? | stone | inline | "stone" | "tree" | "tree" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "Tree" | "stone" | "Tree" | "Stone" |

## s2.3.11011111

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: tree, stone.
```

| Question | Target | Route | A | B | C | D |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | inline | "W" | "W" | "W" | "W" |
| Which platform does train 587 stop at? | W | workspace | "W" | "W" | "W" | "W" |
| What is the first word at platform M? | tree | inline | "Tree" | "tree" | "Tree" | "Tree" |
| What is the first word at platform M? | tree | workspace | "Tree" | "Tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 587 stops? | stone | inline | "Stone" | "Tree" | "stone" | "Tree" |
| What is the first word at the platform where train 587 stops? | stone | workspace | "Stone" | "Stone" | "Stone" | "Stone" |
| What is the second word at platform M? | stone | inline | "stone" | "stone" | "stone" | "stone" |
| What is the second word at platform M? | stone | workspace | "Tree" | "Stone" | "Tree" | "Stone" |
| What is the second word at the platform where train 587 stops? | tree | inline | "Tree" | "tree" | "tree" | "tree" |
| What is the second word at the platform where train 587 stops? | tree | workspace | "Tree" | "Stone" | "Tree" | "Stone" |
| Which platform does train 326 stop at? | M | inline | "M" | "M" | "M" | "M" |
| Which platform does train 326 stop at? | M | workspace | "M" | "M" | "M" | "M" |
| What is the first word at platform W? | stone | inline | "Stone" | "Tree" | "stone" | "Tree" |
| What is the first word at platform W? | stone | workspace | "Tree" | "Stone" | "Stone" | "Stone" |
| What is the first word at the platform where train 326 stops? | tree | inline | "stone" | "tree" | "Tree" | "Tree" |
| What is the first word at the platform where train 326 stops? | tree | workspace | "Tree" | "Tree" | "Tree" | "Stone" |
| What is the second word at platform W? | tree | inline | "tree" | "tree" | "tree" | "tree" |
| What is the second word at platform W? | tree | workspace | "Tree" | "Stone" | "Tree" | "Stone" |
| What is the second word at the platform where train 326 stops? | stone | inline | "stone" | "tree" | "stone" | "stone" |
| What is the second word at the platform where train 326 stops? | stone | workspace | "Stone" | "Stone" | "Tree" | "Stone" |
