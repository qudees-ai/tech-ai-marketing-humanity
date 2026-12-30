// Walk MT19937 backwards from untempered window x[0..623] looking for the
// init_genrand signature x[j+i] = 1812433253*(x[j+i-1]^(x[j+i-1]>>30)) + i.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define MA 0x9908b0dfu
#define R 2048
#define IDX(k) ((((k)%R)+R)%R)
static uint32_t invA(uint32_t t){uint32_t bit=t>>31; uint32_t s=bit? t^MA : t; return (s<<1)|bit;}
int main(int argc,char**argv){
  long NB=atol(argv[1]); uint32_t x[R];
  for(int i=0;i<624;i++){unsigned v; if(scanf("%u",&v)!=1) return 1; x[IDX(i)]=v;}
  for(long k=-1;k>=-NB;k--){
    uint32_t y2=invA(x[IDX(k+624)]^x[IDX(k+397)]);
    uint32_t y1=invA(x[IDX(k+623)]^x[IDX(k+396)]);
    x[IDX(k)]=(y2&0x80000000u)|(y1&0x7fffffffu);
    // candidate: j = k, check i=2..
    uint32_t p=x[IDX(k+1)];
    if (x[IDX(k+2)] == (uint32_t)(1812433253u*(p^(p>>30))+2u)) {
      int ok=1; for(int i=3;i<624;i++){uint32_t q=x[IDX(k+i-1)]; if(x[IDX(k+i)]!=(uint32_t)(1812433253u*(q^(q>>30))+(uint32_t)i)){ok=0;break;}}
      if(ok){ // recover seed: x[j+1] = f(seed)+1 -> invert f: seed^(seed>>30) = (x1-1)*inv(1812433253)
        uint32_t inv=1; uint32_t a=1812433253u; for(int t=0;t<5;t++) inv*=2-a*inv; // Newton for odd a mod 2^32
        uint32_t s=(x[IDX(k+1)]-1u)*inv; s^=s>>30;
        printf("FOUND init_genrand window at position %ld (outputs consumed since seeding: %ld), seed=%u (0x%08x)\n",k,-k-624,s,s);
        return 0;}
    }
  }
  printf("not found within %ld outputs\n",NB); return 0;
}
