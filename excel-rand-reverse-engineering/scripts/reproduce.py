"""Rebuild every verified value in the four workbooks from the recovered seeds.

Pure Python: no compiled tools needed. Run from the case folder:
    pip install -r requirements.txt
    python scripts/reproduce.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, ROOT)

from excel_rand.model import MT19937, excel_randarray, rand_from_draw  # noqa: E402
from excel_rand.xlsx import read_rows  # noqa: E402

DATA = os.path.join(ROOT, 'data')
results = []


def report(workbook, what, ok, total):
    results.append((workbook, what, ok, total))
    print(f'  {what:<58} {ok:>6} / {total:<6} {"exact" if ok == total else ""}')


def draws(seed, n, skip=0):
    g = MT19937(seed).skip(skip)
    return [g.draw64() for _ in range(n)]


def file1():
    """Multi-threaded: =RAND() dragged down A2:A10049, =RANDARRAY(10048,1) in B2."""
    path = os.path.join(DATA, '01-rand-and-randarray-multithreaded.xlsx')
    print('01 RAND and RANDARRAY, multi-threaded (11 thread generators)')
    a, b = read_rows(path, 'A', 2), read_rows(path, 'B', 2)
    # Seed of each thread, keyed by the first sheet row it calculated (rows step by 12).
    seeds = {3: 1801512743, 4: 3940589887, 5: 3948992179, 6: 1793102413, 7: 1801517643, 8: 3940585535,
             9: 1793114164, 10: 1793129890, 11: 3948973443, 12: 1801493480, 13: 1801492369}
    value_row = {v: r for r, v in a.items()}
    found = set()
    for seed in seeds.values():
        for r in draws(seed, 1200):
            row = value_row.get(rand_from_draw(r))
            if row:
                found.add(row)
    report('01', 'RAND cells rebuilt from 11 seeds', len(found), len(a))
    pred = excel_randarray(MT19937(seeds[3]).skip(32104), len(b))
    report('01', 'RANDARRAY values (row-3 thread, after 32,104 draws)', sum(p == v for p, v in zip(pred, b.values())), len(b))


def file2():
    """Five functions, multi-threading switched off but Excel not restarted, so still multi-threaded."""
    path = os.path.join(DATA, '02-five-functions-before-restart.xlsx')
    print('02 Five functions before restart (8+ thread generators, 6 recovered)')
    a, b, e = read_rows(path, 'A', 2), read_rows(path, 'B', 2), read_rows(path, 'E', 2)
    seeds = [1886277000, 1886283003, 1886283357, 4033771081, 4042149517, 1911423076]
    value_row = {v: r for r, v in a.items()}
    found = set()
    for seed in seeds:
        for r in draws(seed, 9000):
            row = value_row.get(rand_from_draw(r))
            if row:
                found.add(row)
    report('02', 'RAND cells on the 6 recovered generators', len(found), len(found))
    print(f'  {"(the other " + str(len(a) - len(found)) + " RAND cells sit on generators not recovered)":<58}')
    pred = excel_randarray(MT19937(1886277000).skip(7654), len(b))
    report('02', 'RANDARRAY(1000) values', sum(p == v for p, v in zip(pred, b.values())), len(b))
    # RANDBETWEEN(1,6) stripes: seed -> (first sheet row, draw where the stripe starts)
    stripes = {1886277000: (9, 7461), 1886283003: (11, 4723), 1886283357: (4, 5325),
               4033771081: (6, 5497), 4042149517: (10, 3742), 1911423076: (5, 2223)}
    ok = total = 0
    for seed, (row0, start) in stripes.items():
        rows = list(range(row0, 1002, 12))
        rs = draws(seed, len(rows), skip=start)
        for r, row in zip(rs, rows):
            total += 1
            ok += 1 + int(6 * rand_from_draw(r)) == e[row]
    report('02', 'RANDBETWEEN(1,6) cells on the 6 generators', ok, total)


def file3():
    """Five functions, single-threaded after a restart: one generator does everything."""
    path = os.path.join(DATA, '03-five-functions-single-thread.xlsx')
    print('03 Five functions, single thread (one generator, seed 944428713)')
    a, b, e = read_rows(path, 'A', 2), read_rows(path, 'B', 2), read_rows(path, 'E', 2)
    rs = draws(944428713, 6001)
    # Calculation order: rows 1001 up to 3, RANDBETWEEN then RAND on each row; then the arrays
    # in F, cell E2, the arrays in D and C, RANDARRAY in B, and finally A2.
    ok_e = sum(1 + int(6 * rand_from_draw(rs[2 * j])) == e[1001 - j] for j in range(999))
    ok_a = sum(rand_from_draw(rs[2 * j + 1]) == a[1001 - j] for j in range(999))
    ok_a += rand_from_draw(rs[6000]) == a[2]
    report('03', 'RAND cells', ok_a, len(a))
    report('03', 'RANDBETWEEN(1,6) cells, rows 3-1001', ok_e, 999)
    pred = excel_randarray(MT19937(944428713).skip(4999), len(b))
    report('03', 'RANDARRAY(1000) values (after 4,999 draws)', sum(p == v for p, v in zip(pred, b.values())), len(b))


def file4():
    """=RANDARRAY(1000) in A1 and =RANDARRAY(1000,1,0,1) in B1, on two threads."""
    path = os.path.join(DATA, '04-randarray-default-vs-0-to-1.xlsx')
    print('04 RANDARRAY(1000) vs RANDARRAY(1000,1,0,1)')
    a, b = read_rows(path, 'A', 1), read_rows(path, 'B', 1)
    pred = excel_randarray(MT19937(2777570232), len(a))
    report('04', 'RANDARRAY(1000) values (fresh generator)', sum(p == v for p, v in zip(pred, a.values())), len(a))
    pred = excel_randarray(MT19937(2427438849).skip(3000), len(b))
    report('04', 'RANDARRAY(1000,1,0,1) values (after 3,000 draws)', sum(p == v for p, v in zip(pred, b.values())), len(b))


if __name__ == '__main__':
    for f in (file1, file2, file3, file4):
        f()
        print()
    exact = sum(ok for _, _, ok, _ in results)
    print(f'Total values reproduced exactly: {exact:,}')
