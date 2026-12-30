// Brute-force MT19937 seeds: for each seed = (upper16 << 16) | low16, generate NDRAW 64-bit draws
// (lo | hi<<32) and count how many (r mod 2^53) values appear in a target set.
// Used for generators with too few values to solve by linear algebra (a thread stripe of ~80 cells).
// Usage: seedsearch targets.txt ndraw minhits upper16 [upper16 ...]
//   targets.txt = one integer per line, each RAND value times 2^53.
//   Each upper16 (e.g. 0x706E) searches all 65,536 seeds that start with it.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define N 624
#define M 397
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
int main(int argc,char**argv){
  // args: targetfile ndraw minhits upper16list...
  FILE*f=fopen(argv[1],"r"); uint64_t tg[20000]; int nt=0; unsigned long long v;
  while(fscanf(f,"%llu",&v)==1) tg[nt++]=v; fclose(f);
  qsort(tg,nt,8,cmp);
  int ndraw=atoi(argv[2]), minhits=atoi(argv[3]);
  int nu=argc-4; unsigned *ups=malloc(nu*sizeof(unsigned));
  for(int i=0;i<nu;i++) ups[i]=strtoul(argv[4+i],0,0);
  long total=(long)nu*65536;
  #pragma omp parallel for schedule(dynamic,256)
  for(long t=0;t<total;t++){
    uint32_t seed=(ups[t/65536]<<16)|(uint32_t)(t%65536);
    uint32_t mt[N]; mt[0]=seed;
    for(int i=1;i<N;i++) mt[i]=1812433253u*(mt[i-1]^(mt[i-1]>>30))+i;
    int idx=N, hits=0, first=-1, last=-1;
    for(int d=0; d<ndraw; d++){
      uint32_t w[2];
      for(int h=0;h<2;h++){
        if(idx>=N){
          for(int k=0;k<N;k++){uint32_t y=(mt[k]&0x80000000u)|(mt[(k+1)%N]&0x7fffffffu);
            mt[k]=mt[(k+M)%N]^(y>>1)^((y&1)?0x9908b0dfu:0);}
          idx=0;}
        uint32_t y=mt[idx++]; y^=y>>11; y^=(y<<7)&0x9d2c5680u; y^=(y<<15)&0xefc60000u; y^=y>>18; w[h]=y;
      }
      uint64_t r=((uint64_t)w[1]<<32)|w[0]; uint64_t k53=r&((1ULL<<53)-1);
      if(bsearch(&k53,tg,nt,8,cmp)){hits++; if(first<0)first=d; last=d;}
    }
    if(hits>=minhits){
      #pragma omp critical
      {printf("seed %u (0x%08x) hits %d draws %d..%d\n",seed,seed,hits,first,last); fflush(stdout);}
    }
  }
  return 0;
}
