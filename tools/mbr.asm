CPU 286
BITS 16
ORG 0x600
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    cld
    mov si,0x7c00
    mov di,0x600
    mov cx,256
    rep movsw
    jmp 0:relocated
relocated:
    sti
    mov [drive],dl
    mov bx,0x7c00
    mov ax,0x0201
    mov cx,1
    mov dh,1
    mov dl,[drive]
    int 0x13
    jc error
    cmp word [0x7dfe],0xaa55
    jne error
    mov dl,[drive]
    jmp 0:0x7c00
error:
    mov si,message
.next:
    lodsb
    test al,al
    jz .stop
    mov ah,0x0e
    mov bx,7
    int 0x10
    jmp .next
.stop:
    cli
    hlt
    jmp .stop
drive db 0x80
message db 'S286 MBR read error',0
times 446-($-$$) db 0
times 64 db 0
dw 0xaa55
