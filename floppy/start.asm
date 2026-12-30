bits 16
cpu 286
segment _TEXT public align=16 class=CODE use16
extern install_
..start:
    mov ax,DGROUP
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,stack_end wrt DGROUP
    cld
    call install_
    mov ax,4c00h
    int 21h
segment _DATA public align=2 class=DATA use16
segment CONST public align=2 class=DATA use16
segment CONST2 public align=2 class=DATA use16
segment _BSS public align=2 class=BSS use16
segment STACK stack align=16 class=STACK use16
    resb 3072
stack_end:
group DGROUP _DATA CONST CONST2 _BSS STACK
