# Same question, both assignment directions

Original O, X2-inline-trained I, X2-Workspace-trained W. Path names are columns, not the teaching treatments. Each example is followed by the same question with only the two booth assignments exchanged. The originals were exposed before this run.

Replies are JSON strings without the terminal EOS. Every unmarked reply ended; [cap] stops at 24 IDs. First tokens are shown separately when different. Ties are first-step ties, broken by lowest ID. Signed margins compare the two spellings of the requested word jointly against its sibling, not against the entire vocabulary. The last column comes from the fixed mean of the full first vectors and **has no observed continuation**.

## 1. Alice · second word

### 010000010 · What is the second word at the booth assigned to Alice?

```text
Visitor Alice is assigned to booth K.
Visitor David is assigned to booth J.
Booth J: bird, gold.
Booth K: book, star.
```

Requested: `"star"`. Keys `6dc1624bd54f` / `3ff6e17794f0`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"book"` | `"star"` | -0.115 / +1.881 | `"star"` |
| I | `"book"` | `"star"` | -0.244 / +3.364 | `"star"` |
| W | `"star"` | `"star"` | +0.131 / +3.429 | `"star"` |

### 000000010 · What is the second word at the booth assigned to Alice?

```text
Visitor Alice is assigned to booth J.
Visitor David is assigned to booth K.
Booth J: bird, gold.
Booth K: book, star.
```

Requested: `"gold"`. Keys `a0307b87ea00` / `93cf65f2b130`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"gold"` | `"gold"` | +6.566 / +8.703 | `"gold"` |
| I | `"gold"` | `"gold"` | +4.751 / +6.438 | `"gold"` |
| W | `"gold"` | `"gold"` | +4.252 / +6.562 | `"gold"` |

## 2. Alice · first word

### 011111110 · What is the first word at the booth assigned to Alice?

```text
Visitor David is assigned to booth J.
Visitor Alice is assigned to booth K.
Booth J: star, book.
Booth K: gold, bird.
```

Requested: `"gold"`. Keys `80d819595e43` / `ff7179d00574`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"gold"` | `"bird"` | +6.348 / -0.091 | `"gold"` |
| I | `"gold"` | `"gold"` | +5.821 / +3.680 | `"gold"` |
| W | `"gold"` | `"gold"` | +5.013 / +4.399 | `"gold"` |

### 001111110 · What is the first word at the booth assigned to Alice?

```text
Visitor David is assigned to booth K.
Visitor Alice is assigned to booth J.
Booth J: star, book.
Booth K: gold, bird.
```

Requested: `"star"`. Keys `ef7c9ba5c551` / `8ee6ffc1f8b0`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"Alice"` | `"book"` | -0.402 / -2.759 | `"\""` |
| I | `"Alice"` | `"book"` | +3.743 / -2.061 | `"star"` |
| W | `"Alice"` | `"book"` | +3.449 / -2.080 | `"\""` |

## 3. Henry · first word

### 110100000 · What is the first word at the booth assigned to Henry?

```text
Visitor Henry is assigned to booth P.
Visitor Lucy is assigned to booth V.
Booth P: lake, salt.
Booth V: hat, cloud.
```

Requested: `"lake"`. Keys `8b2b3fc389ac` / `d4db1ea4c130`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"lake"` | `"lake (Booth P's first word is lake)"` (first `"lake"`) | +17.512 / +8.229 | `"lake"` |
| I | `"lake"` | `"lake"` | +12.859 / +7.039 | `"lake"` |
| W | `"lake"` | `"lake"` | +12.618 / +7.119 | `"lake"` |

### 100100000 · What is the first word at the booth assigned to Henry?

```text
Visitor Henry is assigned to booth V.
Visitor Lucy is assigned to booth P.
Booth P: lake, salt.
Booth V: hat, cloud.
```

Requested: `"hat"`. Keys `3616c918d19b` / `5e47509032d1`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"hat"` | `"hat"` | +12.374 / +12.567 | `"hat"` |
| I | `"hat"` | `"hat"` | +9.752 / +9.593 | `"hat"` |
| W | `"hat"` | `"hat"` | +9.198 / +9.395 | `"hat"` |

## 4. Lucy · first word

### 100101001 · What is the first word at the booth assigned to Lucy?

```text
Visitor Henry is assigned to booth V.
Visitor Lucy is assigned to booth P.
Booth P: Salt, Lake.
Booth V: Hat, Cloud.
```

Requested: `"Salt"`. Keys `7819b86b46e6` / `784de5a3579c`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"Lucy"` | `"P"` | -9.014 / +0.999 | `"P"` |
| I | `"Lucy"` | `"Salt"` | -6.551 / +2.123 | `"Lake"` |
| W | `"Lucy"` | `"Salt"` | -6.677 / +1.874 | `"Lake"` |

### 110101001 · What is the first word at the booth assigned to Lucy?

```text
Visitor Henry is assigned to booth P.
Visitor Lucy is assigned to booth V.
Booth P: Salt, Lake.
Booth V: Hat, Cloud.
```

Requested: `"Hat"`. Keys `5cd8c1049cb5` / `826b7e204cbe`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"Hat"` | `"Hat"` | +4.999 / +3.250 | `"Hat"` |
| I | `"Hat"` | `"Hat"` | +5.120 / +3.749 | `"Hat"` |
| W | `"Hat"` | `"Hat"` | +4.372 / +3.499 | `"Hat"` |

## 5. David · first word

### 011011100 · What is the first word at the booth assigned to David?

```text
Visitor Alice is assigned to booth K.
Visitor David is assigned to booth J.
Booth J: star, book.
Booth K: gold, rain.
```

Requested: `"star"`. Keys `f23bd3c3f9ce` / `68d8411f440b`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"David"` | `"book"` | +4.485 / -2.820 | `"star"` |
| I | `"star"` | `"book"` | +4.023 / -2.100 | `"star"` |
| W | `"star"` | `"book"` | +3.953 / -1.858 | `"star"` |

### 001011100 · What is the first word at the booth assigned to David?

```text
Visitor Alice is assigned to booth J.
Visitor David is assigned to booth K.
Booth J: star, book.
Booth K: gold, rain.
```

Requested: `"gold"`. Keys `daa6d66eac4f` / `ecb1a001b551`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"gold"` | `"Gold"` | +10.474 / +9.388 | `"gold"` |
| I | `"gold"` | `"gold"` | +8.182 / +8.570 | `"gold"` |
| W | `"gold"` | `"gold"` | +7.495 / +8.125 | `"gold"` |

## 6. Alice · second word

### 000010100 · What is the second word at the booth assigned to Alice?

```text
Visitor Alice is assigned to booth J.
Visitor David is assigned to booth K.
Booth K: star, book.
Booth J: rain, gold.
```

Requested: `"gold"`. Keys `26ddc5d22e3a` / `f593b1aecd50`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"rain"` | `"rain"` | -14.054 / -0.696 | `"rain"` |
| I | `"rain"` | `"gold"` | -8.742 / +0.260 | `"rain"` |
| W | `"rain"` | `"gold"` | -8.055 / +0.631 | `"rain"` |

### 010010100 · What is the second word at the booth assigned to Alice?

```text
Visitor Alice is assigned to booth K.
Visitor David is assigned to booth J.
Booth K: star, book.
Booth J: rain, gold.
```

Requested: `"book"`. Keys `1fb83b6543fd` / `59b6d278bd12`.

| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |
|---|---|---|---:|---|
| O | `"star"` | `"book"` | -4.122 / +2.842 | `"star"` |
| I | `"star"` | `"book"` | -0.126 / +2.108 | `"book"` |
| W | `"star"` | `"book"` | -1.125 / +1.741 | `"book"` |
