# Printed cells by frame and requested ordinal

Within a printed platform row the first digit of the cell is the row (0 = upper),
the second the requested slot (0 = first). Outer = 00 and 11; inner = 01 and 10.
Each frame has 8 questions per cell. All = the same four frames combined.
Cell values are first / bare / canonical + EOS, then caps and tied native tops.
A cap or a tie is not a missing answer. Refer to [the full replies](READING.md).

## Direct

| Route | Order | Frame | n per cell | 00 | 01 | 10 | 11 |
|---|---|---|---:|---|---|---|---|
| inline | pilot | all | 32 | 29/29/24; 0, 1 | 30/30/29; 0, 0 | 30/30/26; 0, 0 | 27/27/25; 0, 0 |
| inline | pilot | id0 | 8 | 8/8/6; 0, 0 | 7/7/7; 0, 0 | 8/8/8; 0, 0 | 6/6/5; 0, 0 |
| inline | pilot | id1 | 8 | 7/7/7; 0, 0 | 8/8/8; 0, 0 | 7/7/7; 0, 0 | 8/8/8; 0, 0 |
| inline | pilot | id2 | 8 | 8/8/8; 0, 0 | 8/8/7; 0, 0 | 7/7/7; 0, 0 | 7/7/6; 0, 0 |
| inline | pilot | id3 | 8 | 6/6/3; 0, 1 | 7/7/7; 0, 0 | 8/8/4; 0, 0 | 6/6/6; 0, 0 |
| inline | reversed | all | 32 | 32/32/32; 0, 1 | 32/32/31; 0, 0 | 25/25/17; 0, 1 | 29/29/26; 0, 1 |
| inline | reversed | id0 | 8 | 8/8/8; 0, 0 | 8/8/8; 0, 0 | 7/7/4; 0, 1 | 8/8/8; 0, 0 |
| inline | reversed | id1 | 8 | 8/8/8; 0, 0 | 8/8/8; 0, 0 | 6/6/2; 0, 0 | 6/6/6; 0, 0 |
| inline | reversed | id2 | 8 | 8/8/8; 0, 1 | 8/8/7; 0, 0 | 7/7/7; 0, 0 | 7/7/5; 0, 0 |
| inline | reversed | id3 | 8 | 8/8/8; 0, 0 | 8/8/8; 0, 0 | 5/5/4; 0, 0 | 8/8/7; 0, 1 |
| workspace | pilot | all | 32 | 20/20/13; 0, 3 | 32/32/20; 0, 1 | 31/31/14; 0, 1 | 14/14/9; 0, 2 |
| workspace | pilot | id0 | 8 | 8/8/1; 0, 0 | 8/8/5; 0, 0 | 8/8/4; 0, 0 | 3/3/1; 0, 1 |
| workspace | pilot | id1 | 8 | 3/3/3; 0, 2 | 8/8/7; 0, 0 | 8/8/5; 0, 0 | 6/6/6; 0, 0 |
| workspace | pilot | id2 | 8 | 8/8/8; 0, 0 | 8/8/5; 0, 1 | 7/7/3; 0, 1 | 4/4/1; 0, 0 |
| workspace | pilot | id3 | 8 | 1/1/1; 0, 1 | 8/8/3; 0, 0 | 8/8/2; 0, 0 | 1/1/1; 0, 1 |
| workspace | reversed | all | 32 | 28/28/19; 0, 1 | 32/32/23; 0, 0 | 28/28/12; 0, 2 | 20/20/5; 0, 0 |
| workspace | reversed | id0 | 8 | 8/8/8; 0, 0 | 8/8/6; 0, 0 | 8/8/1; 0, 0 | 4/4/1; 0, 0 |
| workspace | reversed | id1 | 8 | 6/6/3; 0, 1 | 8/8/8; 0, 0 | 7/7/2; 0, 1 | 6/6/3; 0, 0 |
| workspace | reversed | id2 | 8 | 6/6/6; 0, 0 | 8/8/3; 0, 0 | 8/8/8; 0, 0 | 6/6/1; 0, 0 |
| workspace | reversed | id3 | 8 | 8/8/2; 0, 0 | 8/8/6; 0, 0 | 5/5/1; 0, 1 | 4/4/0; 0, 0 |

## Composed

| Route | Order | Frame | n per cell | 00 | 01 | 10 | 11 |
|---|---|---|---:|---|---|---|---|
| inline | pilot | all | 32 | 23/23/15; 0, 1 | 25/25/24; 0, 0 | 27/27/26; 0, 0 | 18/18/16; 0, 0 |
| inline | pilot | id0 | 8 | 8/8/7; 0, 0 | 3/3/3; 0, 0 | 7/7/7; 0, 0 | 5/5/4; 0, 0 |
| inline | pilot | id1 | 8 | 0/0/0; 0, 0 | 7/7/7; 0, 0 | 8/8/8; 0, 0 | 4/4/4; 0, 0 |
| inline | pilot | id2 | 8 | 8/8/8; 0, 0 | 8/8/8; 0, 0 | 6/6/6; 0, 0 | 6/6/5; 0, 0 |
| inline | pilot | id3 | 8 | 7/7/0; 0, 1 | 7/7/6; 0, 0 | 6/6/5; 0, 0 | 3/3/3; 0, 0 |
| inline | reversed | all | 32 | 19/19/19; 0, 3 | 23/23/21; 0, 1 | 23/23/17; 0, 1 | 22/22/20; 0, 1 |
| inline | reversed | id0 | 8 | 3/3/3; 0, 2 | 8/8/7; 0, 0 | 7/7/4; 0, 0 | 3/3/3; 0, 0 |
| inline | reversed | id1 | 8 | 8/8/8; 0, 0 | 4/4/4; 0, 0 | 6/6/4; 0, 0 | 6/6/6; 0, 0 |
| inline | reversed | id2 | 8 | 0/0/0; 0, 1 | 7/7/6; 0, 0 | 8/8/8; 0, 0 | 5/5/4; 0, 1 |
| inline | reversed | id3 | 8 | 8/8/8; 0, 0 | 4/4/4; 0, 1 | 2/2/1; 0, 1 | 8/8/7; 0, 0 |
| workspace | pilot | all | 32 | 16/16/8; 0, 1 | 30/30/19; 0, 1 | 29/29/7; 0, 0 | 16/16/10; 0, 2 |
| workspace | pilot | id0 | 8 | 8/8/3; 0, 1 | 6/6/5; 0, 0 | 8/8/0; 0, 0 | 3/3/1; 0, 0 |
| workspace | pilot | id1 | 8 | 0/0/0; 0, 0 | 8/8/7; 0, 1 | 7/7/4; 0, 0 | 5/5/5; 0, 0 |
| workspace | pilot | id2 | 8 | 5/5/5; 0, 0 | 8/8/6; 0, 0 | 6/6/1; 0, 0 | 6/6/3; 0, 2 |
| workspace | pilot | id3 | 8 | 3/3/0; 0, 0 | 8/8/1; 0, 0 | 8/8/2; 0, 0 | 2/2/1; 0, 0 |
| workspace | reversed | all | 32 | 21/13/5; 3, 1 | 32/32/22; 0, 0 | 28/28/12; 0, 1 | 19/19/6; 0, 1 |
| workspace | reversed | id0 | 8 | 8/4/4; 3, 0 | 8/8/4; 0, 0 | 8/8/4; 0, 0 | 3/3/3; 0, 0 |
| workspace | reversed | id1 | 8 | 4/4/0; 0, 0 | 8/8/8; 0, 0 | 4/4/0; 0, 1 | 6/6/2; 0, 0 |
| workspace | reversed | id2 | 8 | 1/0/0; 0, 0 | 8/8/3; 0, 0 | 8/8/8; 0, 0 | 6/6/1; 0, 0 |
| workspace | reversed | id3 | 8 | 8/5/1; 0, 1 | 8/8/7; 0, 0 | 8/8/0; 0, 0 | 4/4/0; 0, 1 |
