CC ?= gcc
CFLAGS ?= -O3 -march=native

all: bin/gf2solve bin/seedscan bin/mtwalk bin/seedsearch

bin:
	mkdir -p bin

bin/gf2solve: gf2solve.c | bin
	$(CC) $(CFLAGS) -o $@ $<

bin/seedscan: seedscan.c | bin
	$(CC) $(CFLAGS) -o $@ $<

bin/mtwalk: mtwalk.c | bin
	$(CC) $(CFLAGS) -o $@ $<

bin/seedsearch: seedsearch.c | bin
	$(CC) $(CFLAGS) -fopenmp -o $@ $<

clean:
	rm -rf bin

.PHONY: all clean
