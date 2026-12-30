"""
Model of how Excel 365 (Windows, version 2605) makes RAND, RANDBETWEEN and RANDARRAY values.

Reverse-engineered from the workbooks in ../data. Every value listed in FINDINGS.md is
reproduced exactly by the functions below.

- Generator: standard MT19937 (Mersenne Twister), seeded with the reference
  init_genrand(seed) and a 32-bit seed. Each calculation thread has its own generator.
- One "draw" is a 64-bit word made from two consecutive 32-bit outputs, the first
  output being the low half: r = out1 | (out2 << 32).
- RAND()            = (r mod 2^53) / 2^53
- RANDBETWEEN(a, b) = a + INT((b - a + 1) * RAND())        (verified for 1..6)
- RANDARRAY()       = (r mod 2^52) / 2^52, but a draw whose top 12 bits are all 1
                      (r >> 52 == 0xFFF) is thrown away and the next one is used.
  RANDARRAY(n,1,0,1) is identical. Other min/max values and whole numbers are NOT
  covered: see FINDINGS.md, open questions.
"""

MASK32 = 0xFFFFFFFF
MASK52 = (1 << 52) - 1
MASK53 = (1 << 53) - 1


class MT19937:
    """Reference 32-bit Mersenne Twister (Matsumoto and Nishimura, 1997)."""

    N, M = 624, 397

    def __init__(self, seed):
        mt = [seed & MASK32]
        for i in range(1, self.N):
            mt.append((1812433253 * (mt[-1] ^ (mt[-1] >> 30)) + i) & MASK32)
        self.mt = mt
        self.index = self.N

    def _twist(self):
        mt, n, m = self.mt, self.N, self.M
        for k in range(n):
            y = (mt[k] & 0x80000000) | (mt[(k + 1) % n] & 0x7FFFFFFF)
            mt[k] = mt[(k + m) % n] ^ (y >> 1) ^ (0x9908B0DF if y & 1 else 0)
        self.index = 0

    def int32(self):
        if self.index >= self.N:
            self._twist()
        y = self.mt[self.index]
        self.index += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        return y & MASK32

    def draw64(self):
        lo = self.int32()
        hi = self.int32()
        return lo | (hi << 32)

    def skip(self, draws):
        for _ in range(draws):
            self.draw64()
        return self


def rand_from_draw(r):
    return (r & MASK53) / 2**53


def randarray_from_draw(r):
    return (r & MASK52) / 2**52


def randarray_rejects(r):
    return r >> 52 == 0xFFF


def excel_rand(g):
    return rand_from_draw(g.draw64())


def excel_randbetween(g, bottom, top):
    return bottom + int((top - bottom + 1) * excel_rand(g))


def excel_randarray_value(g):
    while True:
        r = g.draw64()
        if randarray_rejects(r):
            continue
        return randarray_from_draw(r)


def excel_randarray(g, n):
    return [excel_randarray_value(g) for _ in range(n)]
