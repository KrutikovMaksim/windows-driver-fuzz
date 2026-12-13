#include <stdint.h>
#include "protocol.h"
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    unsigned long value;
    (void)protocol_parse(data,size,&value);
    return 0;
}
