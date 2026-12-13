#include <ntddk.h>
#include <wdmsec.h>
#include "../common/protocol.h"
static UNICODE_STRING linkName = RTL_CONSTANT_STRING(L"\\DosDevices\\FuzzTemplate");
/* Private class GUID for this educational control device. */
static const GUID deviceClass={0xcdf32d71,0x564c,0x45cf,{0xa2,0xc5,0x0d,0xf5,0x8e,0xa3,0x79,0x52}};
DRIVER_INITIALIZE DriverEntry;
DRIVER_UNLOAD Unload;
DRIVER_DISPATCH Dispatch;
NTSTATUS Dispatch(PDEVICE_OBJECT device,PIRP irp) {
    PIO_STACK_LOCATION s=IoGetCurrentIrpStackLocation(irp);
    NTSTATUS status=STATUS_SUCCESS; ULONG_PTR info=0; unsigned long value=0;
    UNREFERENCED_PARAMETER(device);
    if(s->MajorFunction==IRP_MJ_DEVICE_CONTROL) {
        if(s->Parameters.DeviceIoControl.IoControlCode!=TEMPLATE_IOCTL) status=STATUS_INVALID_DEVICE_REQUEST;
        else if(s->Parameters.DeviceIoControl.OutputBufferLength<sizeof(value)) status=STATUS_BUFFER_TOO_SMALL;
        else if(protocol_parse(irp->AssociatedIrp.SystemBuffer,s->Parameters.DeviceIoControl.InputBufferLength,&value)) status=STATUS_INVALID_PARAMETER;
        else { RtlCopyMemory(irp->AssociatedIrp.SystemBuffer,&value,sizeof(value)); info=sizeof(value); }
    } else if(s->MajorFunction!=IRP_MJ_CREATE && s->MajorFunction!=IRP_MJ_CLOSE) status=STATUS_INVALID_DEVICE_REQUEST;
    irp->IoStatus.Status=status; irp->IoStatus.Information=info;
    IoCompleteRequest(irp,IO_NO_INCREMENT); return status;
}
VOID Unload(PDRIVER_OBJECT obj) { IoDeleteSymbolicLink(&linkName); IoDeleteDevice(obj->DeviceObject); }
NTSTATUS DriverEntry(PDRIVER_OBJECT obj,PUNICODE_STRING registry) {
    UNICODE_STRING name=RTL_CONSTANT_STRING(L"\\Device\\FuzzTemplate");
    UNICODE_STRING acl=RTL_CONSTANT_STRING(L"D:P(A;;GA;;;SY)(A;;GA;;;BA)");
    PDEVICE_OBJECT device=NULL; NTSTATUS status; unsigned int i;
    UNREFERENCED_PARAMETER(registry);
    status=IoCreateDeviceSecure(obj,0,&name,FILE_DEVICE_UNKNOWN,FILE_DEVICE_SECURE_OPEN,FALSE,&acl,&deviceClass,&device);
    if(!NT_SUCCESS(status)) return status;
    for(i=0;i<=IRP_MJ_MAXIMUM_FUNCTION;i++) obj->MajorFunction[i]=Dispatch;
    obj->DriverUnload=Unload;
    status=IoCreateSymbolicLink(&linkName,&name);
    if(!NT_SUCCESS(status)) { IoDeleteDevice(device); return status; }
    device->Flags &= ~DO_DEVICE_INITIALIZING;
    return STATUS_SUCCESS;
}
