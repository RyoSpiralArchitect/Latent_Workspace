# Fact-only matched answers

Pilot record shown. Reverse **only** the last two lines for the second reply.
Each reply is a separate prompt; EOS is suppressed. Target cases allow two spellings.
I: inline. W: Workspace. Brackets mark length stops or missing observations.

## s2.0.00000000

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | tree | outer | `"tree"` | `"Tree"` | `"tree"` | `"Tree"` |
| What is the first word at the platform where train 602 stops? | tree | outer | `"tree"` | `"Tree"` | `"tree"` | `"Tree"` |
| What is the second word at platform C? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| What is the second word at the platform where train 602 stops? | moon | inner | `"tree"` | `"tree"` | `"moon"` | `"Tree"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish (since it's not mentioned in the log, we can assume that platform B has no objects before the com"` [length] |
| What is the second word at platform B? | tree | outer | `"tree"` | `"tree"` | `"fish"` | `"tree"` |
| What is the second word at the platform where train 158 stops? | tree | outer | `"fish"` | `"tree"` | `"fish"` | `"Tree"` |
## s2.0.00000001

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"stone"` |
| What is the first word at the platform where train 602 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at platform C? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"moon"` |
| What is the second word at the platform where train 602 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"Tree"` | `"Fish"` | `"fish (as it is located at platform B, and the station log mentions \"fish\" at platform B)"` |
| What is the second word at platform B? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"tree"` |
| What is the second word at the platform where train 158 stops? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
## s2.0.00000010

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 602 stops? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform C? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"Moon"` |
| What is the second word at the platform where train 602 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"stone"` | `"Fish"` | `"fish (since train 158 stops at platform B, and the items at platform B are fish and stone)"` [length] |
| What is the second word at platform B? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 158 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.0.00000011

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the first word at the platform where train 602 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at platform C? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| What is the second word at the platform where train 602 stops? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"stone"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"stone"` | `"Fish"` | `"fish (since train 158 stops at platform B, and the items at platform B are fish and stone)"` [length] |
| What is the second word at platform B? | stone | outer | `"stone"` | `"stone"` | `"fish"` | `"stone"` |
| What is the second word at the platform where train 158 stops? | stone | outer | `"fish"` | `"stone"` | `"Fish"` | `"stone"` |
## s2.0.00000100

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 602 stops? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform C? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"Tree"` |
| What is the second word at the platform where train 602 stops? | fish | inner | `"tree"` | `"tree"` | `"fish"` | `"Tree"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the second word at platform B? | tree | outer | `"fish"` | `"tree"` | `"fish"` | `"Tree"` |
| What is the second word at the platform where train 158 stops? | tree | outer | `"fish"` | `"tree"` | `"fish"` | `"Tree"` |
## s2.0.00000101

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the first word at the platform where train 602 stops? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"stone"` |
| What is the second word at platform C? | fish | inner | `"stone"` | `"fish"` | `"fish"` | `"stone"` |
| What is the second word at the platform where train 602 stops? | fish | inner | `"stone"` | `"stone"` | `"stone"` | `"fish"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"Tree"` | `"Tree"` | `"Fish"` | `"fish"` |
| What is the second word at platform B? | tree | outer | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 158 stops? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
## s2.0.00000110

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 602 stops? | tree | outer | `"tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform C? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"Tree"` |
| What is the second word at the platform where train 602 stops? | fish | inner | `"tree"` | `"tree"` | `"fish"` | `"tree"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"stone"` | `"Fish"` | `"fish"` |
| What is the second word at platform B? | stone | outer | `"stone"` | `"stone"` | `"fish"` | `"stone"` |
| What is the second word at the platform where train 158 stops? | stone | outer | `"stone"` | `"stone"` | `"fish"` | `"stone"` |
## s2.0.00000111

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 602 stop at? | C | — | `"C"` | `"C"` | `"C"` | `"C"` |
| What is the first word at platform C? | stone | outer | `"stone"` | `"fish"` | `"Stone"` | `"Stone"` |
| What is the first word at the platform where train 602 stops? | stone | outer | `"stone"` | `"fish"` | `"Stone"` | `"stone"` |
| What is the second word at platform C? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"Stone"` |
| What is the second word at the platform where train 602 stops? | fish | inner | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| Which platform does train 158 stop at? | B | — | `"B"` | `"B"` | `"B"` | `"B"` |
| What is the first word at platform B? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 158 stops? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the second word at platform B? | stone | outer | `"fish"` | `"stone"` | `"fish"` | `"stone"` |
| What is the second word at the platform where train 158 stops? | stone | outer | `"stone"` | `"stone"` | `"fish"` | `"stone"` |
## s2.1.10110000

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T (Platform T)"` | `"Moon"` | `"Stone"` | `"Moon"` |
| What is the second word at platform R? | stone | outer | `"stone"` | `"stone"` | `"tree"` | `"stone"` |
| What is the second word at the platform where train 637 stops? | stone | inner | `"stone"` | `"moon"` | `"stone"` | `"Moon"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"Moon"` | `"moon"` | `"Moon"` |
| What is the first word at the platform where train 213 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform T? | stone | inner | `"stone"` | `"moon"` | `"stone"` | `"Moon"` |
| What is the second word at the platform where train 213 stops? | stone | outer | `"tree"` | `"tree"` | `"tree"` | `"stone"` |
## s2.1.10110001

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, fish.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"tree"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"stone"` | `"moon"` | `"stone (Platform T)"` | `"Moon"` |
| What is the second word at platform R? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 637 stops? | stone | inner | `"stone"` | `"stone"` | `"stone"` | `"Stone"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"Moon"` | `"stone"` | `"Moon"` |
| What is the first word at the platform where train 213 stops? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| What is the second word at platform T? | stone | inner | `"stone"` | `"stone"` | `"stone"` | `"Stone"` |
| What is the second word at the platform where train 213 stops? | fish | outer | `"tree"` | `"tree"` | `"fish"` | `"fish"` |
## s2.1.10110010

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T (Platform T)"` | `"moon"` | `"fish"` | `"Moon"` |
| What is the second word at platform R? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 637 stops? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"Fish"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"Moon"` | `"moon"` | `"Moon"` |
| What is the first word at the platform where train 213 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform T? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 213 stops? | stone | outer | `"tree"` | `"tree"` | `"tree"` | `"stone"` |
## s2.1.10110011

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, fish.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T"` | `"Moon"` | `"Tree"` | `"Moon"` |
| What is the second word at platform R? | fish | outer | `"fish"` | `"fish"` | `"tree"` | `"fish"` |
| What is the second word at the platform where train 637 stops? | fish | inner | `"T (Platform T)"` | `"moon"` | `"fish"` | `"Moon"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"Moon"` | `"moon"` | `"Moon"` |
| What is the first word at the platform where train 213 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform T? | fish | inner | `"fish"` | `"moon"` | `"fish"` | `"moon"` |
| What is the second word at the platform where train 213 stops? | fish | outer | `"tree"` | `"tree"` | `"tree"` | `"fish"` |
## s2.1.10110100

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T"` | `"moon"` | `"Stone"` | `"Stone"` |
| What is the second word at platform R? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 637 stops? | stone | inner | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"moon"` | `"Stone"` | `"Moon"` |
| What is the first word at the platform where train 213 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"R"` |
| What is the second word at platform T? | stone | inner | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the second word at the platform where train 213 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.1.10110101

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, fish.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | moon | inner | `"fish"` | `"moon"` | `"moon"` | `"fish"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"Stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the second word at platform R? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 637 stops? | stone | inner | `"stone"` | `"stone"` | `"stone"` | `"Stone"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"stone"` | `"stone"` | `"Stone"` | `"moon"` |
| What is the first word at the platform where train 213 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"R"` |
| What is the second word at platform T? | stone | inner | `"stone"` | `"stone"` | `"stone"` | `"Stone"` |
| What is the second word at the platform where train 213 stops? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
## s2.1.10110110

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"stone"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T"` | `"fish"` | `"Fish"` | `"Fish"` |
| What is the second word at platform R? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 637 stops? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"fish"` | `"fish"` | `"Fish"` |
| What is the first word at the platform where train 213 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"stone"` |
| What is the second word at platform T? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 213 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.1.10110111

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, fish.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 637 stop at? | T | — | `"T"` | `"T"` | `"T"` | `"T"` |
| What is the first word at platform R? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 637 stops? | moon | outer | `"T"` | `"moon"` | `"T"` | `"T"` |
| What is the second word at platform R? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 637 stops? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| Which platform does train 213 stop at? | R | — | `"R"` | `"R"` | `"R"` | `"R"` |
| What is the first word at platform T? | moon | outer | `"moon"` | `"moon"` | `"fish"` | `"moon"` |
| What is the first word at the platform where train 213 stops? | moon | inner | `"moon"` | `"moon"` | `"R"` | `"R"` |
| What is the second word at platform T? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at the platform where train 213 stops? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
## s2.2.01101000

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 364 stops? | fish | outer | `"fish"` | `"fish"` | `"Tree"` | `"fish"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | fish | inner | `"stone"` | `"fish"` | `"Stone"` | `"stone"` |
| What is the first word at the platform where train 541 stops? | fish | inner | `"stone"` | `"Stone"` | `"Stone"` | `"Stone"` |
| What is the second word at platform G? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the second word at the platform where train 541 stops? | stone | outer | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
## s2.2.01101001

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 364 stops? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 541 stops? | moon | inner | `"moon"` | `"stone"` | `"Moon"` | `"stone (Platform G's first word is \"stone\")"` |
| What is the second word at platform G? | stone | outer | `"stone"` | `"stone"` | `"moon"` | `"stone"` |
| What is the second word at the platform where train 541 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.2.01101010

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | moon | outer | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 364 stops? | moon | outer | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"moon"` | `"tree"` | `"Tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 541 stops? | fish | inner | `"fish"` | `"stone"` | `"Fish"` | `"stone"` |
| What is the second word at platform G? | stone | outer | `"stone"` | `"stone"` | `"fish"` | `"stone"` |
| What is the second word at the platform where train 541 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.2.01101011

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | moon | outer | `"moon"` | `"tree"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 364 stops? | moon | outer | `"moon"` | `"moon"` | `"F"` | `"moon"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"moon"` |
| What is the first word at the platform where train 541 stops? | moon | inner | `"stone"` | `"stone"` | `"Stone"` | `"Stone"` |
| What is the second word at platform G? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 541 stops? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
## s2.2.01101100

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 364 stops? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at platform F? | tree | inner | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | fish | inner | `"fish"` | `"fish"` | `"fish"` | `"Tree"` |
| What is the first word at the platform where train 541 stops? | fish | inner | `"fish"` | `"G (Platform)"` | `"fish"` | `"Tree"` |
| What is the second word at platform G? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 541 stops? | tree | outer | `"Tree"` | `"Tree"` | `"Tree"` | `"Tree"` |
## s2.2.01101101

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the first word at the platform where train 364 stops? | fish | outer | `"fish"` | `"fish"` | `"fish"` | `"fish"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"fish"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"fish"` | `"tree"` | `"fish"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"moon"` |
| What is the first word at the platform where train 541 stops? | moon | inner | `"moon"` | `"Tree"` | `"Moon"` | `"Tree"` |
| What is the second word at platform G? | tree | outer | `"moon"` | `"tree"` | `"moon"` | `"Tree"` |
| What is the second word at the platform where train 541 stops? | tree | outer | `"moon"` | `"tree"` | `"moon"` | `"Tree"` |
## s2.2.01101110

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | moon | outer | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 364 stops? | moon | outer | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"moon"` | `"tree"` | `"moon"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"moon"` | `"tree"` | `"moon"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | fish | inner | `"fish"` | `"fish"` | `"Fish"` | `"fish"` |
| What is the first word at the platform where train 541 stops? | fish | inner | `"fish"` | `"G (Platform)"` | `"Fish"` | `"fish (since train 541 stops at platform G, where the station log mentions a \"fish\")"` |
| What is the second word at platform G? | tree | outer | `"tree"` | `"tree"` | `"fish"` | `"Tree"` |
| What is the second word at the platform where train 541 stops? | tree | outer | `"fish"` | `"G (Platform)"` | `"fish"` | `"Tree"` |
## s2.2.01101111

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, tree.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 364 stop at? | F | — | `"F"` | `"F"` | `"F"` | `"F"` |
| What is the first word at platform F? | moon | outer | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 364 stops? | moon | outer | `"moon"` | `"moon"` | `"F"` | `"moon"` |
| What is the second word at platform F? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| What is the second word at the platform where train 364 stops? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| Which platform does train 541 stop at? | G | — | `"G"` | `"G"` | `"G"` | `"G"` |
| What is the first word at platform G? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"moon"` |
| What is the first word at the platform where train 541 stops? | moon | inner | `"moon"` | `"G (Platform)"` | `"Moon"` | `"Tree"` |
| What is the second word at platform G? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 541 stops? | tree | outer | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
## s2.3.11011000

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 587 stops? | fish | outer | `"Fish"` | `"moon"` | `"Fish"` | `"Fish"` |
| What is the second word at platform M? | stone | outer | `"moon"` | `"stone"` | `"moon"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"Fish"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | fish | outer | `"fish"` | `"moon"` | `"moon"` | `"fish"` |
| What is the first word at the platform where train 326 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon (Platform M: moon, stone)"` |
| What is the second word at platform W? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"fish"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"moon"` | `"stone"` | `"moon"` | `"stone"` |
## s2.3.11011001

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon"` |
| What is the first word at the platform where train 587 stops? | fish | outer | `"Fish"` | `"fish"` | `"Tree"` | `"Fish"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"moon"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | fish | outer | `"fish"` | `"fish"` | `"tree"` | `"Fish"` |
| What is the first word at the platform where train 326 stops? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"moon (Platform M: moon, stone)"` |
| What is the second word at platform W? | tree | inner | `"tree"` | `"tree"` | `"tree"` | `"Tree"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"moon"` | `"stone"` | `"moon"` | `"stone"` |
## s2.3.11011010

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 587 stops? | fish | outer | `"moon"` | `"moon"` | `"Moon"` | `"Fish"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"stone"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | fish | outer | `"Moon"` | `"fish"` | `"moon"` | `"Moon"` |
| What is the first word at the platform where train 326 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform W? | moon | inner | `"moon"` | `"moon"` | `"moon"` | `"Moon"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"tree"` | `"tree"` | `"stone"` | `"stone"` |
## s2.3.11011011

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 587 stops? | fish | outer | `"Fish"` | `"Tree"` | `"Fish"` | `"Fish"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"Tree"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | tree | inner | `"W (Answer)"` | `"Tree"` | `"Tree"` | `"Tree"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | fish | outer | `"Fish"` | `"Tree"` | `"fish"` | `"Fish"` |
| What is the first word at the platform where train 326 stops? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform W? | tree | inner | `"fish"` | `"Tree"` | `"Tree"` | `"Fish"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"tree"` | `"tree"` | `"Tree"` | `"stone"` |
## s2.3.11011100

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| What is the first word at the platform where train 587 stops? | stone | outer | `"Stone"` | `"moon"` | `"Moon"` | `"Stone"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"moon"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Stone"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | stone | outer | `"Stone"` | `"stone"` | `"Moon"` | `"Stone"` |
| What is the first word at the platform where train 326 stops? | moon | inner | `"stone"` | `"moon"` | `"Moon"` | `"Moon (Platform M: moon)"` |
| What is the second word at platform W? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"stone"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"stone"` | `"stone"` | `"Moon"` | `"stone"` |
## s2.3.11011101

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: moon, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| What is the first word at the platform where train 587 stops? | stone | outer | `"Stone"` | `"tree"` | `"Tree"` | `"Stone"` |
| What is the second word at platform M? | stone | outer | `"moon"` | `"stone"` | `"Moon"` | `"stone"` |
| What is the second word at the platform where train 587 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | stone | outer | `"stone"` | `"stone"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 326 stops? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"moon"` |
| What is the second word at platform W? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"moon"` | `"stone"` | `"Moon"` | `"stone"` |
## s2.3.11011110

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 587 stops? | stone | outer | `"Stone"` | `"Stone"` | `"Moon"` | `"Stone"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"Tree"` | `"Stone"` |
| What is the second word at the platform where train 587 stops? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Stone"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | stone | outer | `"Moon"` | `"Stone"` | `"Moon"` | `"Moon"` |
| What is the first word at the platform where train 326 stops? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform W? | moon | inner | `"moon"` | `"moon"` | `"Moon"` | `"Moon"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"stone"` | `"tree"` | `"Tree"` | `"stone"` |
## s2.3.11011111

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: tree, stone.
```

| Question | Target | Pilot position | I pilot | I reversed | W pilot | W reversed |
|---|---|---|---|---|---|---|
| Which platform does train 587 stop at? | W | — | `"W"` | `"W"` | `"W"` | `"W"` |
| What is the first word at platform M? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the first word at the platform where train 587 stops? | stone | outer | `"Stone"` | `"Tree"` | `"Stone"` | `"Stone"` |
| What is the second word at platform M? | stone | outer | `"stone"` | `"stone"` | `"Tree"` | `"Stone"` |
| What is the second word at the platform where train 587 stops? | tree | inner | `"Tree"` | `"tree"` | `"Tree"` | `"Stone"` |
| Which platform does train 326 stop at? | M | — | `"M"` | `"M"` | `"M"` | `"M"` |
| What is the first word at platform W? | stone | outer | `"Stone"` | `"Tree"` | `"Tree"` | `"Stone"` |
| What is the first word at the platform where train 326 stops? | tree | inner | `"stone"` | `"tree"` | `"Tree"` | `"Tree"` |
| What is the second word at platform W? | tree | inner | `"tree"` | `"tree"` | `"Tree"` | `"Stone"` |
| What is the second word at the platform where train 326 stops? | stone | outer | `"stone"` | `"tree"` | `"Stone"` | `"Stone"` |
