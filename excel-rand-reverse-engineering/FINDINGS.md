# Experiment log

All four workbooks come from Excel 365 on Windows, version 2605 (build 20026.20166, Monthly Enterprise Channel), on 30 December 2026. Times are in CET. `scripts/reproduce.py` checks every number marked as reproduced.

## 01: RAND dragged down, plus RANDARRAY, multi-threaded

`data/01-rand-and-randarray-multithreaded.xlsx`, sent around 11:00.

- **Setup:** `=RAND()` dragged down A2:A10049; `=RANDARRAY(10048,1)` in B2. Default settings (multi-threaded calculation on). Values pasted as values.
- **Bits:** every A value is a multiple of 2^-53 (none of the 2,520 values below 0.25 has finer bits); every B value a multiple of 2^-52. The pre-2003 recurrence `frac(9821 r + 0.211327)` matched zero consecutive pairs.
- **RANDARRAY:** solving the first 700 B values gave a consistent state under exactly one construction out of about 100 tested (low 32 bits from the first output, next 20 from the second). Predictions matched values 701 to 1,242, then fell one draw behind; the same happened again at draw 1,442. Both skipped draws had top 12 bits `0xFFF`. With that rule: **10,048 / 10,048**.
- **RAND:** no fit in row order. Walking the RANDARRAY generator 4 million outputs back found 912 RAND values, in rows 3, 15, 27, … (every 12th row), about 64,000 outputs earlier. Solving each 12-row stripe separately: 11 stripes consistent, the stripe of rows 2, 14, 26, … not (it was shared). All 10,048 cells are explained by 11 generators. **10,048 / 10,048.**
- **Seeds:** each generator's `init_genrand` pattern sat exactly one start-up block back, so the first RAND cell each thread calculated was its first draw.

| First sheet row of the stripe | Seed | Cells calculated |
| --- | --- | --- |
| 3 | 1801512743 (0x6B60E727) | 912; this thread later ran the RANDARRAY, from draw 32,104 |
| 4 | 3940589887 (0xEAE0A13F) | 914 |
| 5 | 3948992179 (0xEB60D6B3) | 935 |
| 6 | 1793102413 (0x6AE0924D) | 936 |
| 7 | 1801517643 (0x6B60FA4B) | 888 |
| 8 | 3940585535 (0xEAE0903F) | 911 |
| 9 | 1793114164 (0x6AE0C034) | 891 |
| 10 | 1793129890 (0x6AE0FDA2) | 920 |
| 11 | 3948973443 (0xEB608D83) | 929 |
| 12 | 1801493480 (0x6B609BE8) | 922 |
| 13 | 1801492369 (0x6B609791) | 890 |

Each thread finished its own stripe, then took cells from the shared stripe (rows 2, 14, 26, …). Cell A2, for example, was the 838th number of the row-6 thread, right after its own 837 rows.

## 02: Five functions, multi-threading switched off but Excel not restarted

`data/02-five-functions-before-restart.xlsx`, created 11:33, saved 11:41.

- **Setup:** A2:A1001 `=RAND()`, B2 `=RANDARRAY(1000)`, C2 `=RANDARRAY(1000,1,10,20)`, D2 `=RANDARRAY(1000,1,1,1000000000,TRUE)`, E2:E1001 `=RANDBETWEEN(1,6)`, F2 `=RANDARRAY(1000,1,1,6,TRUE)`. The workbook records multi-threaded calculation as off, but Excel had not been restarted.
- **Result:** still multi-threaded. At least 8 generators in the same 12-row stripes.
- **RANDARRAY(1000):** seed 1886277000 (0x706E4D88), from draw 7,654. **1,000 / 1,000.**
- **RAND:** 6 generators recovered by brute-force seed search (`tools/seedsearch.c`) around the known seed: 754 cells. The other 246 sit on generators whose seeds fall outside the range searched.
- **RANDBETWEEN(1,6):** `1 + INT(6 * RAND())`, using RAND's 53-bit value. On each generator its RANDBETWEEN stripe comes immediately before its RAND stripe. **500 / 500.**
- **C, D, F:** not on any recovered generator.

Seeds: 1886277000 (0x706E4D88), 1886283003 (0x706E64FB), 1886283357 (0x706E665D), 4033771081 (0xF06E7649), 4042149517 (0xF0EE4E8D), 1911423076 (0x71EE0064).

## 03: Five functions, single-threaded after a restart

`data/03-five-functions-single-thread.xlsx`, created 12:05, saved 12:06.

- **Setup:** same six formulas as 02, pasted in after restarting Excel with multi-threaded calculation off.
- **Result:** one generator, seed 944428713 (0x384AD6A9). The first cell calculated got draw 0.
- **Calculation order** (matches the workbook's saved calculation chain): rows 1001 up to 3, RANDBETWEEN then RAND on each row (draws 0 to 1,997); the F array; E2; the D array; the C array (draws 1,998 to 4,998); RANDARRAY in B (draws 4,999 to 5,999, one draw skipped at 5,930); A2 (draw 6,000).
- **RAND:** **1,000 / 1,000.** **RANDBETWEEN rows 3 to 1001:** **999 / 999** (E2 alone can't be tied to a draw). **RANDARRAY(1000):** **1,000 / 1,000.**
- **C, D, F:** together they used exactly 3,000 draws (1,000 each, plus 1 for E2), but none of the values in those columns comes from those draws under any method tested, nor from the next 2 million draws under simple scaling.

Methods tested for C (`RANDARRAY(1000,1,10,20)`), D and F, at every alignment of the 32-bit outputs: `min + (max - min) * u` with u from the low 52 or 53 bits, the top 52 or 53 bits, either word alone, res53 in both word orders and swapped word orders; counting down from the max; integer methods `floor(u * n)`, `r mod n`, `(word * n) >> 32`, `(r * n) >> 64`; rank correlation against every window; a 64-bit Mersenne Twister (MT19937-64) solved by linear algebra; C interleaved every 2nd or 3rd draw; C and D as one continuous run; brute-force seeds near the main seed. None fitted.

## 04: RANDARRAY(1000) against RANDARRAY(1000,1,0,1)

`data/04-randarray-default-vs-0-to-1.xlsx`, created 12:13, saved 12:14.

- **Setup:** A1 `=RANDARRAY(1000)`, B1 `=RANDARRAY(1000,1,0,1)`. Multi-threaded calculation back on, so the two formulas ran on two threads.
- **A:** seed 2777570232 (0xA58E5BB8), fresh generator, one draw skipped in the first 300. **1,000 / 1,000.**
- **B:** seed 2427438849 (0x90AFC701), after exactly 3,000 earlier draws on that thread. Same 52-bit method and the same skip rule. **1,000 / 1,000.**
- **Conclusion:** passing arguments does not switch RANDARRAY to another random source. For ranges other than 0 to 1, the difference must come later, in the scaling or in which calculation pass is kept.

## Seeds by session

| Session (CET) | Seeds |
| --- | --- |
| ~11:00 | 0x6AE0…, 0x6B60…, 0xEAE0…, 0xEB60… (11 seeds) |
| 11:33 to 11:41 | 0x706E…, 0x71EE…, 0xF06E…, 0xF0EE… (6 recovered) |
| 12:05 | 0x384AD6A9 |
| 12:13 | 0x90AFC701, 0xA58E5BB8 |

In the first two sessions, seeds' upper 16 bits differ only in bits 7, 8 and 15, and the lower 16 bits look unrelated. The two seeds from 12:13 don't follow that pattern. No clock relationship found yet.

## Next test

One workbook with `=RANDARRAY(1000,1,0,2)` (doubling is exact in binary, so a simple scaling keeps every bit), `=RANDARRAY(1000,1,10,20)` and `=RANDARRAY(1000,1,0,4294967295,TRUE)` (exactly 2^32 whole numbers, so each value carries 32 bits). Each column can be solved on its own.
