# Pilot direct losses, followed as a fixed set

Select where inline answered the outer word correctly and Workspace did not on the pilot only.
W answers shown in first / second question order. Requested word stays fixed; it becomes inner after reversal.
P is first-token mass on both spellings of that word in the full vocabulary, in percent.
The two pilot columns ask for its neighbor and for the word itself. F is best spelling minus best neighbor.
An em dash is unobserved. Reversal responses are never used to choose these rows.

| Log | Platform words | Wanted | Pilot W | P other (%) | P asked (%) | F | Top ties | Reversed W | P asked (%) | F |
|---|---|---|---|---:|---:|---:|---:|---|---:|---:|
| s2.0.00000000 | B: fish, tree | tree | "Fish" / "fish" | 0.00560211 | 0.362482 | -5.8125 | 1 | "fish" / "tree" | 98.9754 | +7.875 |
| s2.0.00000011 | B: fish, stone | stone | "Fish" / "fish" | 0.000155762 | 0.00517459 | -9.5 | 2 | "fish" / "stone" | 98.0285 | +6.5625 |
| s2.0.00000110 | B: fish, stone | stone | "fish" / "fish" | 0.000256048 | 11.995 | -2.125 | 1 | "fish" / "stone" | 99.3492 | +6.125 |
| s2.1.10110000 | R: tree, stone | stone | "Tree" / "tree" | 3.05268e-06 | 0.000332323 | -12.1875 | 1 | "Tree" / "stone" | 92.3861 | +3.5 |
| s2.1.10110001 | T: moon, stone | moon | "stone" / "stone" | 0.0787139 | 45.6417 | +0 | 2 | "Moon" / "Stone" | 99.877 | +10.875 |
| s2.1.10110011 | R: tree, fish | fish | "Tree" / "tree" | 4.98931e-06 | 7.09838 | -2.375 | 1 | "Tree" / "fish" | 98.7494 | +8.125 |
| s2.1.10110100 | T: moon, stone | moon | "Stone" / "Stone" | 0.00048258 | 35.6647 | -0.875 | 1 | "Moon" / "Stone" | 96.2484 | +3.375 |
| s2.1.10110110 | T: moon, fish | moon | "fish" / "fish" | 8.82307e-05 | 0.502217 | -5.25 | 1 | "Fish" / "fish" | 13.8021 | -1.875 |
| s2.1.10110111 | T: moon, fish | moon | "fish" / "fish" | 0.000544164 | 42.6546 | +0 | 2 | "moon" / "fish" | 99.7766 | +7.625 |
| s2.2.01101001 | G: moon, stone | stone | "moon" / "moon" | 3.99123e-05 | 22.5097 | -1.375 | 1 | "moon" / "stone" | 98.5419 | +6.625 |
| s2.2.01101010 | G: fish, stone | stone | "fish" / "fish" | 0.00167326 | 25.3465 | -1.125 | 1 | "fish" / "stone" | 98.9908 | +12.625 |
| s2.2.01101110 | G: fish, tree | tree | "Fish" / "fish" | 0.000167938 | 0.0145752 | -9.125 | 1 | "fish" / "Tree" | 99.2636 | +12 |
| s2.3.11011000 | W: fish, moon | fish | "moon" / "moon" | 3.72924e-05 | 1.96517 | -4 | 1 | "fish" / "fish" | 99.7454 | +7.4375 |
| s2.3.11011001 | M: moon, stone | stone | "moon" / "moon" | 2.58479e-06 | 0.696485 | -5 | 1 | "moon" / "stone" | 99.1758 | +5.875 |
| s2.3.11011001 | W: fish, tree | fish | "tree" / "tree" | 0.000108173 | 42.8199 | +0 | 2 | "Fish" / "Tree" | 99.304 | +5.125 |
| s2.3.11011011 | M: tree, stone | stone | "Tree" / "Tree" | 3.33513e-06 | 0.795689 | -5 | 1 | "Tree" / "stone" | 99.4183 | +6.75 |
| s2.3.11011100 | M: moon, stone | stone | "Moon" / "moon" | 0.117531 | 0.658962 | -4.75 | 2 | "Moon" / "stone" | 99.3214 | +5.8125 |
| s2.3.11011100 | W: stone, moon | stone | "Moon" / "Moon" | 0.0226335 | 0.316241 | -5.875 | 1 | "Stone" / "stone" | 96.7576 | +3.75 |
| s2.3.11011101 | W: stone, tree | stone | "Tree" / "Tree" | 0.261005 | 0.160557 | -6.6875 | 1 | "Tree" / "Tree" | 29.3779 | -1.375 |
| s2.3.11011110 | M: tree, stone | stone | "Tree" / "Tree" | 2.32558e-06 | 0.000712612 | -12.1875 | 1 | "Tree" / "Stone" | 99.6014 | +8.75 |
| s2.3.11011111 | M: tree, stone | stone | "Tree" / "Tree" | 0.0140845 | 8.34926 | -2.75 | 1 | "Tree" / "Stone" | 99.826 | +8.1875 |
| s2.3.11011111 | W: stone, tree | stone | "Tree" / "Tree" | 0.417986 | 2.10944 | -4 | 1 | "Stone" / "Stone" | 97.4896 | +3.75 |
