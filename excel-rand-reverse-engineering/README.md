# Reverse-engineering Excel's RAND

On 30 December 2026 I asked Claude whether Excel's RAND function could be worked out from its output alone. One morning and four spreadsheets later, we had a model that rebuilds **27,349 Excel random numbers exactly**, to the last bit, from a handful of 32-bit seeds.

This folder holds the data, the model, the solver and a log of every experiment, so anyone can check it.

> This is not a vulnerability in Excel. Microsoft has never claimed RAND is secure, and the core technique has been public for over a decade. The point is how fast it now is: an analytics consultant with an AI model did in a morning what used to take specialist work.

## What we found

Excel 365 (Windows, version 2605) makes RAND, RANDBETWEEN and RANDARRAY from the standard **MT19937 Mersenne Twister**.

| Function | How Excel makes the number | Values reproduced exactly |
| --- | --- | --- |
| `RAND()` | Low 53 bits of a 64-bit draw, divided by 2^53 | 11,802 in three sessions |
| `RANDARRAY(n)` | Low 52 bits, divided by 2^52; a draw whose top 12 bits are all 1s is skipped | 13,048 in four sessions |
| `RANDARRAY(n,1,0,1)` | Same as `RANDARRAY(n)` | 1,000 |
| `RANDBETWEEN(1,6)` | `1 + INT(6 * RAND())` | 1,499 in two sessions |

A **draw** is two consecutive 32-bit outputs joined into one 64-bit number, the first output being the low half: `r = out1 | (out2 << 32)`.

How Excel runs the generator:

- **One generator per calculation thread**, seeded with the reference `init_genrand(seed)` and a **32-bit seed** the moment the thread first needs a random number.
- **Multi-threaded calculation on:** cells are dealt out across threads in 12-row stripes (on a machine where 11 threads took part). Threads that finish their stripe pick up cells from a shared one.
- **Multi-threaded calculation off (after restarting Excel):** one generator does everything. It starts at the bottom row and works up, alternating between formulas on each row, then calculates the arrays.
- **Fresh session:** the first cell calculated gets the generator's very first number. A couple of values from a freshly opened sheet are enough to try all 4.3 billion seeds and rebuild the whole sheet.

## How we did it

1. **Read the bits.** Every RAND value is an exact multiple of 2^-53, even the tiny ones; every RANDARRAY value is a multiple of 2^-52. So each value is a whole number divided by a power of two, which rules out Excel's older generators (pre-2003 formula, Wichmann-Hill) and VBA's `Rnd`.
2. **Turn bits into equations.** MT19937 only uses XOR, shifts and fixed masks, so each output bit is the XOR of a fixed set of its 19,968 state bits. Every observed bit becomes one linear equation over GF(2).
3. **Solve.** About 700 values give enough independent equations. Gaussian elimination with XOR (`tools/gf2solve.c`) recovers the full state in under a second.
4. **Test the constructions.** We tested every way of splitting a 52- or 53-bit value across two consecutive outputs. Exactly one is consistent: low 32 bits from the first output, the rest from the low bits of the second.
5. **Find the skipped draws.** The RANDARRAY prediction drifted out of step twice in 10,048 values. Both skipped draws had their top 12 bits all set to 1, which gave the rejection rule.
6. **Separate the threads.** The RAND column only solved once we treated every 12th row as its own generator.
7. **Run it backwards to the seed.** The twist step is invertible, so we stepped each generator back until its state matched the `init_genrand` start-up pattern (`tools/seedscan.c`). That pattern gives the seed directly.
8. **Test, break, repeat.** Three follow-up workbooks isolated single-threaded behaviour, RANDBETWEEN and RANDARRAY's arguments. [FINDINGS.md](FINDINGS.md) logs each one, including the dead ends.

## Reproduce it

```bash
cd excel-rand-reverse-engineering
pip install -r requirements.txt
python scripts/reproduce.py        # rebuilds all 27,349 values from the recorded seeds (pure Python)
```

To recover a generator and its seed from scratch, build the C tools first:

```bash
make -C tools
python scripts/recover.py data/04-randarray-default-vs-0-to-1.xlsx B --kind randarray
python scripts/recover.py data/01-rand-and-randarray-multithreaded.xlsx A --kind rand --first-row 3 --step 12
```

To try it on your own sheet, put `=RANDARRAY(1000)` in a cell of a new workbook, save it, and run `recover.py` on that column. Always work from the saved `.xlsx`: copying cells out of Excel as text drops digits the solver needs.

## Still open

- **RANDARRAY with other ranges or whole numbers** (`RANDARRAY(1000,1,10,20)`, `RANDARRAY(1000,1,1,1000000000,TRUE)`). These use up exactly 1,000 draws each from the same generator, but the values in the cells don't match those draws under any of about 20 methods tested. The 0-to-1 version behaves normally, so the difference lies in the scaling, or in Excel calculating these arrays more than once and keeping a later pass.
- **Where seeds come from.** In two sessions the seeds shared most of their bits and differed in a few fixed positions; the whole set shifted between sessions. That hints at a clock or counter combined with something per thread, but a later session didn't fit the pattern. Not solved.
- **Other platforms.** Everything here is Excel 365 on Windows. Mac, Excel on the web and older versions are untested.

## What to take from it

Keep using RAND for simulations, sampling and test data. Don't use RAND, RANDBETWEEN or RANDARRAY where someone gains by predicting the result: prize draws, raffles, passwords, discount codes, tokens or audit samples that could be gamed. Use a cryptographic source for those, such as Python's `secrets` module or your operating system's secure random generator.

The scripts here work on workbooks you have. Please use them to test and learn, not to predict other people's draws.

## What's in this folder

| Path | What it is |
| --- | --- |
| `data/` | The four workbooks, with Excel's saved values |
| `excel_rand/model.py` | The model: MT19937 plus Excel's RAND, RANDBETWEEN and RANDARRAY constructions |
| `excel_rand/symbolic.py` | Symbolic MT19937 that turns observed bits into GF(2) equations |
| `excel_rand/xlsx.py` | Reads saved values at full precision |
| `scripts/reproduce.py` | Rebuilds every verified value from the recorded seeds |
| `scripts/recover.py` | Recovers a generator's state and seed from a workbook column |
| `tools/gf2solve.c` | Fast GF(2) Gaussian elimination |
| `tools/seedscan.c` | Steps a generator backwards to find its `init_genrand` seed |
| `tools/mtwalk.c` | Runs a recovered generator millions of steps forwards or backwards |
| `tools/seedsearch.c` | Brute-force seed search for generators with too few values to solve |
| `FINDINGS.md` | Experiment log: each workbook, what it tested, seeds and results |

## Credits

Investigated by [Qudees Kiani](https://www.linkedin.com/in/qudees-kiani-672937151) with Claude (Anthropic), 30 December 2026.

Background reading: [Cracking Random Number Generators, Part 3](https://jazzy.id.au/2010/09/22/cracking_random_number_generators_part_3.html) (2010) and the [2015 Microsoft Q&A thread](https://learn.microsoft.com/en-us/answers/a/10036614) asking which algorithm Excel uses.
