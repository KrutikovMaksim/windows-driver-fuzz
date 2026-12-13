#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include "../../../src/common/protocol.h"
int main(int argc,char **argv) {
    unsigned char buf[4101]; unsigned long out=0; DWORD got=0,err;
    size_t n; FILE *f; HANDLE h; BOOL ok;
    if(argc!=3 || !(f=fopen(argv[2],"rb"))) return 2;
    n=fread(buf,1,sizeof(buf),f);
    if(ferror(f)) { fclose(f); return 2; } fclose(f);
    if(n==sizeof(buf)) return 2;
    h=CreateFileA(argv[1],GENERIC_READ|GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL);
    if(h==INVALID_HANDLE_VALUE) { fprintf(stderr,"open: %lu\n",GetLastError()); return 3; }
    ok=DeviceIoControl(h,TEMPLATE_IOCTL,buf,(DWORD)n,&out,sizeof(out),&got,NULL);
    err=ok?0:GetLastError(); CloseHandle(h);
    printf("{\"ok\":%s,\"error\":%lu,\"bytes\":%lu,\"value\":%lu}\n",ok?"true":"false",err,got,out);
    if(!ok && err!=ERROR_INVALID_PARAMETER && err!=ERROR_INSUFFICIENT_BUFFER) return 4;
    return 0;
}
