// Given 624 untempered words x[0..623] (stdin, text), write tempered outputs for
// indices -NB..NF-1 to a binary file of uint32.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define MA 0x9908b0dfu
static uint32_t temper(uint32_t y){y^=y>>11;y^=(y<<7)&0x9d2c5680u;y^=(y<<15)&0xefc60000u;y^=y>>18;return y;}
static uint32_t invA(uint32_t t){uint32_t bit=t>>31; uint32_t s=bit? t^MA : t; return (s<<1)|bit;}
int main(int argc,char**argv){
  long NB=atol(argv[1]), NF=atol(argv[2]);
  long tot=NB+NF+700; uint32_t *x=malloc(tot*4); long off=NB; // x[i] stored at x[i+off]
  for(int i=0;i<624;i++){unsigned v; if(scanf("%u",&v)!=1) return 1; x[i+off]=v;}
  for(long i=624;i<NF;i++){uint32_t y=(x[i-624+off]&0x80000000u)|(x[i-623+off]&0x7fffffffu);
    x[i+off]=x[i-227+off]^(y>>1)^((y&1)?MA:0);}
  for(long k=-1;k>=-NB;k--){
    uint32_t y2=invA(x[k+624+off]^x[k+397+off]);       // upper(x[k]) | lower(x[k+1])
    uint32_t y1=invA(x[k+623+off]^x[k+396+off]);       // upper(x[k-1]) | lower(x[k])
    x[k+off]=(y2&0x80000000u)|(y1&0x7fffffffu);
  }
  FILE*f=fopen(argv[3],"wb");
  for(long i=-NB;i<NF;i++){uint32_t t=temper(x[i+off]); fwrite(&t,4,1,f);}
  fclose(f); return 0;
}
