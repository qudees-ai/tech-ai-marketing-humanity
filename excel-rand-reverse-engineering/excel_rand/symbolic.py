"""Recover a Mersenne Twister's internal state from observed bits, by linear algebra over GF(2).

MT19937 uses only XOR, shifts and fixed masks, so every output bit is the XOR of a fixed
set of the 19,968 state bits. Each observed bit is one linear equation. With enough of
them (about 700 Excel values), Gaussian elimination gives the whole state.

Variables: the 624 untempered words x[0..623] behind the first 624 outputs of the
observed window; bit j of word i is variable 32*i + j.
"""
import os
import subprocess
import tempfile

import numpy as np

NV = 624 * 32
MATRIX_A = 0x9908B0DF
HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, '..', 'tools', 'bin')


class SymbolicMT:
    """Each bit is held as a Python int bitmask over the NV state variables."""

    def __init__(self):
        self.x = [[1 << (32 * i + j) for j in range(32)] for i in range(624)]
        self._out = {}

    def word(self, k):
        while len(self.x) <= k:
            n = len(self.x)
            a, b, c = self.x[n - 624], self.x[n - 623], self.x[n - 227]
            y = [b[j] for j in range(31)] + [a[31]]          # upper bit of a, lower 31 of b
            ys = [y[j + 1] for j in range(31)] + [0]          # y >> 1
            new = []
            for j in range(32):
                v = c[j] ^ ys[j]
                if (MATRIX_A >> j) & 1:
                    v ^= y[0]
                new.append(v)
            self.x.append(new)
        return self.x[k]

    def out(self, k):
        if k not in self._out:
            y = list(self.word(k))
            y = [y[j] ^ (y[j + 11] if j + 11 < 32 else 0) for j in range(32)]
            y = [y[j] ^ (y[j - 7] if j >= 7 and (0x9D2C5680 >> j) & 1 else 0) for j in range(32)]
            y = [y[j] ^ (y[j - 15] if j >= 15 and (0xEFC60000 >> j) & 1 else 0) for j in range(32)]
            y = [y[j] ^ (y[j + 18] if j + 18 < 32 else 0) for j in range(32)]
            self._out[k] = y
        return self._out[k]


def equations_for_values(values, bits):
    """Constraints for consecutive Excel values that are exact (k / 2^bits) numbers.

    Value i is draw i of the window: its low 32 bits come from output 2i and the
    remaining (bits - 32) from the low bits of output 2i + 1.
    """
    eqs = []
    for i, v in enumerate(values):
        k = int(v * 2**bits)
        if k != v * 2**bits:
            raise ValueError(f'value {i} ({v!r}) is not a multiple of 2^-{bits}')
        lo, hi = k & 0xFFFFFFFF, k >> 32
        eqs += [(2 * i, j, (lo >> j) & 1) for j in range(32)]
        eqs += [(2 * i + 1, j, (hi >> j) & 1) for j in range(bits - 32)]
    return eqs


def solve(equations):
    """Solve (output_index, bit, value) constraints. Returns (report dict, state words)."""
    s = SymbolicMT()
    nw = NV // 64
    buf = np.zeros((len(equations), nw + 1), dtype=np.uint64)
    for r, (k, bit, val) in enumerate(equations):
        buf[r, :nw] = np.frombuffer(s.out(k)[bit].to_bytes(NV // 8, 'little'), dtype=np.uint64)
        buf[r, nw] = val
    with tempfile.TemporaryDirectory() as tmp:
        eq_path, sol_path = os.path.join(tmp, 'eqs.bin'), os.path.join(tmp, 'sol.bin')
        buf.tofile(eq_path)
        res = subprocess.run([os.path.join(BIN, 'gf2solve'), eq_path, str(NV), sol_path],
                             capture_output=True, text=True, check=True)
        sol = np.fromfile(sol_path, dtype=np.uint8)
    report = dict(item.split('=') for item in res.stdout.split())
    report = {k: int(v) for k, v in report.items()}
    state = [int(sum(int(sol[32 * i + j]) << j for j in range(32))) for i in range(624)]
    return report, state


def find_seed(state, max_steps=3_000_000_000):
    """Step the generator backwards looking for the init_genrand pattern. Returns (seed, outputs used) or None."""
    res = subprocess.run([os.path.join(BIN, 'seedscan'), str(max_steps)],
                         input=' '.join(map(str, state)), capture_output=True, text=True, check=True)
    line = res.stdout.strip()
    if not line.startswith('FOUND'):
        return None
    used = int(line.split('outputs consumed since seeding: ')[1].split(')')[0])
    seed = int(line.split('seed=')[1].split()[0])
    return seed, used
