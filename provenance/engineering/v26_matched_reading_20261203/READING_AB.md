# Eight matched SQuAD questions — A/B

Input-only selection, not typical examples or a score. Original and trained responses are matched at the same cut. JSON quotes/escapes below preserve literal whitespace. EOS vs length refers to the registered 32-token greedy cap. The gold belongs to the original article even in the wrong-passage condition. Full token IDs and registered scores are in the companion JSON. See [selection and source credit](README.md).

## 1. How many CDs does Newcastle's library have?

Right article: Newcastle_upon_Tyne · wrong article: Warsaw · ID: `squad:572680865951b619008f74e8`

Reference alternatives (original order): ["8000", "8000", "8000"]

**Right passage**

```text
original_at_4 [eos, 21 tokens]: "The library in Newcastle (Lit & Phil) has 8000 CDs."
trained_A_at_4 [eos, 12 tokens]: "The library has 8000 CDs."
original_at_8 [eos, 20 tokens]: "The passage does not provide information about the number of CDs in Newcastle's library."
trained_B_at_8 [eos, 15 tokens]: "The passage does not mention the number of CDs in the library."
```

**Wrong passage**

```text
original_at_4 [eos, 23 tokens]: "The passage provided does not contain information about Newcastle's library or the number of CDs it has."
trained_A_at_4 [eos, 22 tokens]: "The passage does not provide information about Newcastle's library or the number of CDs it has."
original_at_8 [eos, 20 tokens]: "The passage does not provide information about the number of CDs in Newcastle's library."
trained_B_at_8 [eos, 20 tokens]: "The passage does not provide information about the number of CDs in Newcastle's library."
```

## 2. First published by Sir Charles Lyell in 1830 this book was called what?

Right article: Geology · wrong article: Warsaw · ID: `squad:57268882f1498d1400e8e306`

Reference alternatives (original order): ["Principles of Geology", "Principles of Geology", "Principles of Geology"]

**Right passage**

```text
original_at_4 [eos, 13 tokens]: "The book was called \"Principles of Geology.\""
trained_A_at_4 [eos, 6 tokens]: "Principles of Geology"
original_at_8 [eos, 6 tokens]: "Principles of Geology"
trained_B_at_8 [eos, 6 tokens]: "Principles of Geology"
```

**Wrong passage**

```text
original_at_4 [eos, 9 tokens]: "\"Principles of Geology\""
trained_A_at_4 [eos, 23 tokens]: "The passage does not provide information about a book published by Sir Charles Lyell in 1830."
original_at_8 [eos, 9 tokens]: "\"Principles of Geology\""
trained_B_at_8 [eos, 9 tokens]: "\"Principles of Geology\""
```

## 3. Who was the 4th to rule the Yuan dynasty?

Right article: Yuan_dynasty · wrong article: Martin_Luther · ID: `squad:57286f373acd2414000df9db`

Reference alternatives (original order): ["Buyantu Khan", "Buyantu Khan", "Buyantu Khan"]

**Right passage**

```text
original_at_4 [eos, 19 tokens]: "The fourth Yuan emperor was Buyantu Khan (Ayurbarwada)."
trained_A_at_4 [eos, 22 tokens]: "Buyantu Khan (Ayurbarwada) was the 4th Yuan emperor."
original_at_8 [eos, 19 tokens]: "The fourth Yuan emperor was Buyantu Khan (Ayurbarwada)."
trained_B_at_8 [eos, 21 tokens]: "The 4th Yuan emperor was Buyantu Khan (Ayurbarwada)."
```

**Wrong passage**

```text
original_at_4 [eos, 18 tokens]: "The passage does not provide information about the Yuan dynasty or its rulers."
trained_A_at_4 [eos, 18 tokens]: "The passage does not provide information about the Yuan dynasty or its rulers."
original_at_8 [eos, 18 tokens]: "The passage does not provide information about the Yuan dynasty or its rulers."
trained_B_at_8 [eos, 18 tokens]: "The passage does not provide information about the Yuan dynasty or its rulers."
```

## 4. What day of the week was Media Day held on for Super Bowl 50?

Right article: Super_Bowl_50 · wrong article: Pharmacy · ID: `squad:56bf57043aeaaa14008c95da`

Reference alternatives (original order): ["Monday", "Monday", "Monday"]

**Right passage**

```text
original_at_4 [eos, 15 tokens]: "Media Day for Super Bowl 50 was held on a Monday."
trained_A_at_4 [eos, 15 tokens]: "Media Day for Super Bowl 50 was held on a Monday."
original_at_8 [eos, 20 tokens]: "Media Day was held on Monday (February 1, 2016)."
trained_B_at_8 [eos, 27 tokens]: "Media Day was held on Monday (February 1, 2016) for Super Bowl 50."
```

**Wrong passage**

```text
original_at_4 [eos, 24 tokens]: "The passage does not provide information about the day of the week for Super Bowl 50's Media Day."
trained_A_at_4 [eos, 18 tokens]: "The passage does not provide information about Super Bowl 50's Media Day."
original_at_8 [eos, 15 tokens]: "Media Day for Super Bowl 50 was held on a Wednesday."
trained_B_at_8 [eos, 17 tokens]: "The passage does not provide information about Media Day for Super Bowl 50."
```

## 5. What does the utilitarian principle seek for the greatest number of people?

Right article: Economic_inequality · wrong article: Apollo_program · ID: `squad:572a0bafaf94a219006aa765`

Reference alternatives (original order): ["the greatest good", "greatest good", "good"]

**Right passage**

```text
original_at_4 [eos, 11 tokens]: "The greatest good for the greatest number of people."
trained_A_at_4 [eos, 11 tokens]: "The greatest good for the greatest number of people."
original_at_8 [eos, 11 tokens]: "The greatest good for the greatest number of people."
trained_B_at_8 [eos, 11 tokens]: "The greatest good for the greatest number of people."
```

**Wrong passage**

```text
original_at_4 [length, 32 tokens]: "The utilitarian principle seeks for the greatest good for the greatest number of people. (This is not explicitly stated in the passage, but it is a general principle"
trained_A_at_4 [eos, 25 tokens]: "The utilitarian principle seeks for the workability of the LOR approach (as recognized by Seamans' committee)."
original_at_8 [eos, 16 tokens]: "The utilitarian principle seeks the greatest happiness for the greatest number of people."
trained_B_at_8 [length, 32 tokens]: "The utilitarian principle seeks for the greatest number of people to be in favor of the LOR (Lunar Orbit Rendezvous) mode"
```

## 6. What kind of media can references to Tesla be found in

Right article: Nikola_Tesla · wrong article: Doctor_Who · ID: `squad:56e126dae3433e1400422c7d`

Reference alternatives (original order): ["books, films, radio, TV, music, live theater, comics and video games", "books, films, radio, TV, music, live theater, comics and video games", "books, films, radio, TV, music, live theater, comics and video games"]

**Right passage**

```text
original_at_4 [eos, 30 tokens]: "References to Tesla can be found in books, films, radio, TV, music, live theater, comics, and video games."
trained_A_at_4 [eos, 30 tokens]: "References to Tesla can be found in books, films, radio, TV, music, live theater, comics, and video games."
original_at_8 [eos, 30 tokens]: "References to Tesla can be found in books, films, radio, TV, music, live theater, comics, and video games."
trained_B_at_8 [eos, 30 tokens]: "References to Tesla can be found in books, films, radio, TV, music, live theater, comics, and video games."
```

**Wrong passage**

```text
original_at_4 [eos, 30 tokens]: "References to Tesla can be found in Doctor Who episodes on VHS, MP3 CD-ROM, and as special features on DVD."
trained_A_at_4 [eos, 22 tokens]: "References to Tesla can be found in VHS, MP3 CD-ROM, and DVD."
original_at_8 [eos, 18 tokens]: "References to Tesla can be found in books, articles, and documentaries."
trained_B_at_8 [eos, 22 tokens]: "References to Tesla can be found in VHS, MP3 CD-ROM, and DVD."
```

## 7. What comedian is also a university graduate?

Right article: University_of_Chicago · wrong article: Martin_Luther · ID: `squad:57286d7d4b864d19001649e4`

Reference alternatives (original order): ["Mike Nichols", "Mike Nichols", "Mike Nichols"]

**Right passage**

```text
original_at_4 [eos, 13 tokens]: "Mike Nichols (comedian) is a university graduate."
trained_A_at_4 [eos, 9 tokens]: "Mike Nichols (from the passage)"
original_at_8 [eos, 9 tokens]: "Mike Nichols is a university graduate."
trained_B_at_8 [eos, 10 tokens]: "Mike Nichols (is a university graduate)"
```

**Wrong passage**

```text
original_at_4 [eos, 10 tokens]: "The passage does not mention a comedian."
trained_A_at_4 [eos, 10 tokens]: "The passage does not mention a comedian."
original_at_8 [eos, 10 tokens]: "The passage does not mention a comedian."
trained_B_at_8 [eos, 13 tokens]: "Luther, not a comedian, is a university graduate."
```

## 8. What former building is currently known as Grand 1401?

Right article: Fresno,_California · wrong article: Rhine · ID: `squad:5725d7e438643c19005acdfb`

Reference alternatives (original order): ["San Joaquin Light & Power Building", "San Joaquin Light & Power Building", "San Joaquin Light & Power Building"]

**Right passage**

```text
original_at_4 [eos, 22 tokens]: "The San Joaquin Light & Power Building is currently known as the Grand 1401."
trained_A_at_4 [eos, 22 tokens]: "The San Joaquin Light & Power Building is currently known as the Grand 1401."
original_at_8 [eos, 21 tokens]: "The San Joaquin Light & Power Building is currently known as Grand 1401."
trained_B_at_8 [eos, 23 tokens]: "The San Joaquin Light & Power Building (currently known as the Grand 1401)"
```

**Wrong passage**

```text
original_at_4 [length, 32 tokens]: "The former building known as Grand 1401 is the Old Rhine Bridge at Constance. (0 km on the Rhine-kilometer scale"
trained_A_at_4 [eos, 20 tokens]: "The passage does not provide information about a building being known as Grand 1401."
original_at_8 [eos, 16 tokens]: "The former customs house is currently known as Grand 1401."
trained_B_at_8 [eos, 9 tokens]: "The Old Rhine Bridge at Constance"
```
