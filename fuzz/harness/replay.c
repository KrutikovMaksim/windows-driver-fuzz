#include <stdio.h>
#include "protocol.h"
int main(int argc,char **argv) {
    unsigned char buf[4101]; size_t n; FILE *f; unsigned long v;
    if(argc!=2 || !(f=fopen(argv[1],"rb"))) return 2;
    n=fread(buf,1,sizeof(buf),f);
    if(ferror(f)) { fclose(f); return 2; } fclose(f);
    if(n==sizeof(buf)) return 2;
    /* Rejected malformed packets are normal outcomes, not crashes. */
    (void)protocol_parse(buf,n,&v); return 0;
}
