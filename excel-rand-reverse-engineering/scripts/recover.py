"""Recover the generator behind a column of Excel random numbers, then its seed.

Needs the compiled tools (run `make -C tools` first) and about 700 consecutive values
from ONE generator. A RANDARRAY spill is the easiest input: one formula, one thread.

Examples (from the case folder):
    python scripts/recover.py data/04-randarray-default-vs-0-to-1.xlsx B --kind randarray
    python scripts/recover.py data/01-rand-and-randarray-multithreaded.xlsx A --kind rand --first-row 3 --step 12
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

from excel_rand.model import MT19937, rand_from_draw, randarray_from_draw  # noqa: E402
from excel_rand.symbolic import equations_for_values, find_seed, solve  # noqa: E402
from excel_rand.xlsx import read_rows  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('workbook')
    p.add_argument('column', help='column letter, e.g. A')
    p.add_argument('--kind', choices=['rand', 'randarray'], required=True,
                   help='rand = 53-bit RAND()/RANDBETWEEN source, randarray = 52-bit RANDARRAY')
    p.add_argument('--sheet')
    p.add_argument('--first-row', type=int, default=1, help='first sheet row to use')
    p.add_argument('--step', type=int, default=1, help='take every Nth row (12 for a thread stripe)')
    p.add_argument('--start', type=int, default=0,
                   help='skip this many of the selected values (use it if a skipped draw breaks the run)')
    p.add_argument('--count', type=int, default=700, help='values to solve from (700 is enough)')
    args = p.parse_args()

    rows = read_rows(args.workbook, args.column, args.first_row, sheet=args.sheet)
    picked = [v for r, v in sorted(rows.items()) if (r - args.first_row) % args.step == 0]
    window = picked[args.start:args.start + args.count]
    bits = 53 if args.kind == 'rand' else 52
    print(f'{len(picked)} values selected; solving from {len(window)} of them ({bits}-bit values)')

    report, state = solve(equations_for_values(window, bits))
    print(f"equations {report['rows']}, rank {report['rank']}, contradictions {report['inconsistent']}")
    if report['inconsistent']:
        print('Not one unbroken run from one generator. Try --start 300 (a skipped RANDARRAY draw),'
              ' a thread stripe (--first-row/--step), or the other --kind.')
        return 1

    found = find_seed(state)
    if not found:
        print('State recovered, but no standard seed within 3 billion steps back.')
        return 0
    seed, used = found
    print(f'seed {seed} (0x{seed:08x}); {used // 2:,} draws were used before this window')

    to_value = rand_from_draw if args.kind == 'rand' else randarray_from_draw
    g = MT19937(seed)
    wanted = set(picked)
    hits = sum(1 for _ in range(used // 2 + 2 * len(picked) + 100) if to_value(g.draw64()) in wanted)
    print(f'{hits} of the {len(picked)} selected values appear in this generator\'s output')
    return 0


if __name__ == '__main__':
    sys.exit(main())
