#ifndef PROTOCOL_H
#define PROTOCOL_H
#include <stddef.h>
#define TEMPLATE_IOCTL 0x0022e000u /* FILE_DEVICE_UNKNOWN, 0x800, BUFFERED, READ|WRITE */
/* Wire: version=1, operation (0=sum,1=xor), payload length LE16, payload. */
int protocol_parse(const unsigned char *data, size_t size, unsigned long *value);
#endif
