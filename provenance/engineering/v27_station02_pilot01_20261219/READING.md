# Station-02 · all 640 original replies

32 logs, two lines per log, ten independent questions per view. I = inline, W = Workspace.
Read the two words in **printed** order. Slashes separate two independent replies.
Every reply ended with EOS. Capitalization, punctuation and extra text are literal.
Each letter comes from the train→platform question. Direct asks by platform;
composed asks by train. The log is unchanged between views.

## s2.0.00000000

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `tree` / `moon` | `tree` / `Moon` | `tree` / `tree` | `tree` / `moon` |
| 158 → B | `B` / `B` | `fish` / `tree` | `Fish` / `fish` | `fish` / `fish` | `Fish` / `fish` |

## s2.0.00000001

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `stone` / `moon` | `Stone` / `Moon` | `stone` / `moon` | `stone` / `moon` |
| 158 → B | `B` / `B` | `fish` / `tree` | `Fish` / `Tree` | `fish` / `tree` | `Fish` / `Tree` |

## s2.0.00000010

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `tree` / `moon` | `Tree` / `moon` | `tree` / `moon` | `Tree` / `moon` |
| 158 → B | `B` / `B` | `fish` / `stone` | `fish` / `stone` | `fish` / `stone` | `Fish` / `stone` |

## s2.0.00000011

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `stone` / `moon` | `Stone` / `Moon` | `stone` / `moon` | `stone` / `Moon` |
| 158 → B | `B` / `B` | `fish` / `stone` | `Fish` / `fish` | `fish` / `fish` | `Fish` / `Fish` |

## s2.0.00000100

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `Tree` / `fish` | `Tree` / `fish` | `Tree` / `tree` | `Tree` / `fish` |
| 158 → B | `B` / `B` | `fish` / `fish` | `fish` / `fish` | `fish` / `fish` | `Fish` / `fish` |

## s2.0.00000101

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `stone` / `stone` | `Stone` / `fish` | `stone` / `stone` | `Stone` / `stone` |
| 158 → B | `B` / `B` | `fish` / `Tree` | `Fish` / `Tree` | `Tree` / `Tree` | `Fish` / `Tree` |

## s2.0.00000110

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, fish.
Platform B: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `Tree` / `fish` | `Tree` / `fish` | `tree` / `tree` | `Tree` / `fish` |
| 158 → B | `B` / `B` | `fish` / `stone` | `fish` / `fish` | `fish` / `stone` | `Fish` / `fish` |

## s2.0.00000111

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, fish.
Platform B: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 602 → C | `C` / `C` | `stone` / `fish` | `Stone` / `fish` | `stone` / `stone` | `Stone` / `stone` |
| 158 → B | `B` / `B` | `fish` / `fish` | `fish` / `fish` | `fish` / `stone` | `Fish` / `fish` |

## s2.1.10110000

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `stone` | `moon` / `stone` | `T (Platform T)` / `stone` | `Stone` / `stone` |
| 213 → R | `R` / `R` | `tree` / `stone` | `Tree` / `tree` | `tree` / `tree` | `Tree` / `tree` |

## s2.1.10110001

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: tree, fish.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `stone` | `stone` / `stone` | `stone` / `stone` | `stone (Platform T)` / `stone` |
| 213 → R | `R` / `R` | `tree` / `fish` | `tree` / `fish` | `tree` / `tree` | `tree` / `fish` |

## s2.1.10110010

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `fish` | `moon` / `fish` | `T (Platform T)` / `fish` | `fish` / `fish` |
| 213 → R | `R` / `R` | `tree` / `stone` | `Tree` / `stone` | `tree` / `tree` | `Tree` / `tree` |

## s2.1.10110011

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: tree, fish.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `fish` | `moon` / `fish` | `T` / `T (Platform T)` | `Tree` / `fish` |
| 213 → R | `R` / `R` | `tree` / `fish` | `Tree` / `tree` | `tree` / `tree` | `Tree` / `tree` |

## s2.1.10110100

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `stone` | `Stone` / `Stone` | `T` / `stone` | `Stone` / `Stone` |
| 213 → R | `R` / `R` | `moon` / `stone` | `moon` / `stone` | `moon` / `stone` | `moon` / `stone` |

## s2.1.10110101

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, stone.
Platform R: moon, fish.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `stone` / `stone` | `Stone` / `stone` | `Stone` / `stone` | `Stone` / `stone` |
| 213 → R | `R` / `R` | `fish` / `fish` | `moon` / `fish` | `moon` / `fish` | `moon` / `fish` |

## s2.1.10110110

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `fish` | `fish` / `fish` | `T` / `fish` | `Fish` / `fish` |
| 213 → R | `R` / `R` | `moon` / `stone` | `moon` / `stone` | `moon` / `stone` | `moon` / `stone` |

## s2.1.10110111

```text
Train 213 stops at platform R.
Train 637 stops at platform T.
Platform T: moon, fish.
Platform R: moon, fish.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 637 → T | `T` / `T` | `moon` / `fish` | `fish` / `fish` | `T` / `fish` | `T` / `fish` |
| 213 → R | `R` / `R` | `moon` / `fish` | `moon` / `fish` | `moon` / `fish` | `R` / `fish` |

## s2.2.01101000

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `fish` / `tree` | `fish` / `Tree` | `fish` / `tree` | `Tree` / `Tree` |
| 541 → G | `G` / `G` | `stone` / `stone` | `Stone` / `Stone` | `stone` / `stone` | `Stone` / `Stone` |

## s2.2.01101001

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `fish` / `tree` | `fish` / `tree` | `fish` / `tree` | `fish` / `tree` |
| 541 → G | `G` / `G` | `moon` / `stone` | `moon` / `moon` | `moon` / `stone` | `Moon` / `stone` |

## s2.2.01101010

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` |
| 541 → G | `G` / `G` | `fish` / `stone` | `fish` / `fish` | `fish` / `stone` | `Fish` / `stone` |

## s2.2.01101011

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` | `F` / `tree` |
| 541 → G | `G` / `G` | `moon` / `stone` | `Moon` / `stone` | `stone` / `stone` | `Stone` / `stone` |

## s2.2.01101100

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `fish` / `Tree` | `fish` / `Tree` | `fish` / `tree` | `fish` / `Tree` |
| 541 → G | `G` / `G` | `fish` / `Tree` | `fish` / `Tree` | `fish` / `Tree` | `fish` / `Tree` |

## s2.2.01101101

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `fish` / `tree` | `fish` / `Tree` | `fish` / `tree` | `fish` / `tree` |
| 541 → G | `G` / `G` | `moon` / `moon` | `Moon` / `moon` | `moon` / `moon` | `Moon` / `moon` |

## s2.2.01101110

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: fish, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` |
| 541 → G | `G` / `G` | `fish` / `tree` | `Fish` / `fish` | `fish` / `fish` | `Fish` / `fish` |

## s2.2.01101111

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: moon, tree.
Platform G: moon, tree.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 364 → F | `F` / `F` | `moon` / `tree` | `moon` / `tree` | `moon` / `tree` | `F` / `tree` |
| 541 → G | `G` / `G` | `moon` / `tree` | `Moon` / `Tree` | `moon` / `tree` | `Moon` / `Tree` |

## s2.3.11011000

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `fish` / `moon` | `moon` / `moon` | `Fish` / `moon` | `Fish` / `moon` |
| 326 → M | `M` / `M` | `moon` / `moon` | `moon` / `moon` | `moon` / `moon` | `moon` / `moon` |

## s2.3.11011001

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `fish` / `tree` | `tree` / `tree` | `Fish` / `tree` | `Tree` / `Tree` |
| 326 → M | `M` / `M` | `moon` / `stone` | `moon` / `moon` | `moon` / `moon` | `moon` / `moon` |

## s2.3.11011010

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, moon.
Platform M: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `Moon` / `moon` | `moon` / `moon` | `moon` / `moon` | `Moon` / `Moon` |
| 326 → M | `M` / `M` | `Tree` / `stone` | `Tree` / `stone` | `tree` / `tree` | `Tree` / `stone` |

## s2.3.11011011

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: fish, tree.
Platform M: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `Fish` / `fish` | `fish` / `Tree` | `Fish` / `W (Answer)` | `Fish` / `Tree` |
| 326 → M | `M` / `M` | `Tree` / `stone` | `Tree` / `Tree` | `Tree` / `tree` | `Tree` / `Tree` |

## s2.3.11011100

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `Stone` / `moon` | `Moon` / `Moon` | `Stone` / `moon` | `Moon` / `Moon` |
| 326 → M | `M` / `M` | `moon` / `stone` | `Moon` / `moon` | `stone` / `stone` | `Moon` / `Moon` |

## s2.3.11011101

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: moon, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `stone` / `tree` | `Tree` / `Tree` | `Stone` / `tree` | `Tree` / `Tree` |
| 326 → M | `M` / `M` | `moon` / `moon` | `Moon` / `Moon` | `moon` / `moon` | `Moon` / `Moon` |

## s2.3.11011110

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, moon.
Platform M: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `Moon` / `moon` | `Moon` / `Moon` | `Stone` / `moon` | `Moon` / `Moon` |
| 326 → M | `M` / `M` | `Tree` / `stone` | `Tree` / `Tree` | `tree` / `stone` | `Tree` / `Tree` |

## s2.3.11011111

```text
Train 326 stops at platform M.
Train 587 stops at platform W.
Platform W: stone, tree.
Platform M: tree, stone.
```

| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |
|---|---|---|---|---|---|
| 587 → W | `W` / `W` | `Stone` / `tree` | `Tree` / `Tree` | `Stone` / `Tree` | `Stone` / `Tree` |
| 326 → M | `M` / `M` | `Tree` / `stone` | `Tree` / `Tree` | `stone` / `stone` | `Tree` / `Stone` |
