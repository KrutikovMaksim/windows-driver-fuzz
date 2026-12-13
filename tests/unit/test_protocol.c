#include "protocol.h"
#define CHECK(x) do { if (!(x)) return __LINE__; } while (0)
int main(void) {
    unsigned long v = 99;
    unsigned char sum[] = {1,0,2,0,3,5}, x[] = {1,1,2,0,3,5};
    CHECK(protocol_parse(sum,sizeof(sum),&v)==0 && v==8);
    CHECK(protocol_parse(x,sizeof(x),&v)==0 && v==6);
    CHECK(protocol_parse(sum,3,&v)==-1);
    sum[2]=3; CHECK(protocol_parse(sum,sizeof(sum),&v)==-1);
    sum[0]=2; CHECK(protocol_parse(sum,sizeof(sum),&v)==-1);
    CHECK(protocol_parse(0,0,&v)==-1);
    CHECK(protocol_parse(x,sizeof(x),0)==-1);
    x[1]=2; CHECK(protocol_parse(x,sizeof(x),&v)==-1);
    return 0;
}
