#include "protocol.h"
int protocol_parse(const unsigned char *p, size_t n, unsigned long *value) {
    size_t len, i; unsigned long v = 0;
    if (!p || !value || n < 4 || p[0] != 1 || p[1] > 1) return -1;
    len = (size_t)p[2] | ((size_t)p[3] << 8);
    if (len > 4096 || len != n - 4) return -1;
    for (i = 0; i < len; ++i) {
        if (p[1] == 0) v += p[4+i]; else v ^= p[4+i];
    }
    *value = v; return 0;
}
