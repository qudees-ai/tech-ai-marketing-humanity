// Online GF(2) elimination: reads rows (NW words of coefficients + 1 word rhs),
// reports rank, first inconsistent row, and writes a solution (free vars = 0).
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usage: %s eqfile nvars solfile\n", argv[0]); return 1; }
    int nvars = atoi(argv[2]);
    int NW = (nvars + 63) / 64;
    FILE *f = fopen(argv[1], "rb");
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    long rowbytes = (long)(NW + 1) * 8;
    long nrows = sz / rowbytes;
    uint64_t **piv = calloc(nvars, sizeof(uint64_t *));
    uint64_t *row = malloc(rowbytes);
    long rank = 0, incons = 0, first_incons = -1;
    for (long r = 0; r < nrows; r++) {
        if (fread(row, 8, NW + 1, f) != (size_t)(NW + 1)) break;
        int lead = -1;
        for (int w = 0; w < NW; w++) {
            while (row[w]) {
                int b = __builtin_ctzll(row[w]);
                int c = w * 64 + b;
                if (piv[c]) {
                    uint64_t *p = piv[c];
                    for (int k = w; k <= NW; k++) row[k] ^= p[k];
                } else { lead = c; break; }
            }
            if (lead >= 0) break;
        }
        if (lead < 0) {
            if (row[NW] & 1) { incons++; if (first_incons < 0) first_incons = r; }
            continue;
        }
        // finish reducing above lead so stored row has lowest bit = lead (already true)
        piv[lead] = malloc(rowbytes);
        memcpy(piv[lead], row, rowbytes);
        rank++;
    }
    fclose(f);
    // back substitution
    uint8_t *sol = calloc(nvars, 1);
    uint64_t *solw = calloc(NW, 8);
    for (int c = nvars - 1; c >= 0; c--) {
        if (!piv[c]) continue;
        uint64_t *p = piv[c];
        int par = p[NW] & 1;
        for (int w = c / 64; w < NW; w++) {
            uint64_t m = p[w] & solw[w];
            if (w == c / 64) m &= ~(1ULL << (c % 64)) ; // exclude self
            par ^= __builtin_parityll(m);
        }
        if (par) { sol[c] = 1; solw[c / 64] |= 1ULL << (c % 64); }
    }
    FILE *g = fopen(argv[3], "wb"); fwrite(sol, 1, nvars, g); fclose(g);
    printf("rows=%ld rank=%ld inconsistent=%ld first_incons_row=%ld\n", nrows, rank, incons, first_incons);
    return 0;
}
