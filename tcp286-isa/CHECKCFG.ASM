; Check the saved boot files before COPY and read back both live files after it.
; No writes. Exit 0 only for the exact accepted R5 startup pair.
bits 16
cpu 286
org 100h
start:
    cld
    push ds
    pop es
    mov dx, saved_cfg
    call check_cfg
    mov dx, saved_bat
    call check_bat
    cmp byte [80h], 0
    je readback
    cmp byte [80h], 2
    jne fail
    cmp word [81h], ' S'
    jne fail
    jmp short success
readback:
    mov dx, live_cfg
    call check_cfg
    mov dx, live_bat
    call check_bat
    cmp al, [variant]
    jne fail
success:
    mov ax, 4c00h
    int 21h
fail:
    mov ax, 4c01h
    int 21h
check_cfg:
    call load
    cmp ax, cfg_len
    jne fail
    mov si, cfg
    mov cx, cfg_len
    call compare
    jne fail
    ret
check_bat:
    call load
    cmp ax, bat_len
    jne fail
    mov si, bat1
    mov cx, bat_len
    call compare
    mov al, 1
    je .found
    mov si, bat2
    mov cx, bat_len
    call compare
    jne fail
    mov al, 2
.found:
    cmp byte [variant], 0
    jne .ret
    mov [variant], al
.ret:
    ret
compare:
    mov di, buffer
    cld
    repe cmpsb
    ret
load:
    mov ax, 3d00h
    int 21h
    jc fail
    mov bx, ax
    mov dx, buffer
    mov cx, 128
    mov ah, 3fh
    int 21h
    jc fail
    push ax
    mov ah, 3eh
    int 21h
    pop ax
    jc fail
    ret
variant db 0
saved_cfg db 'C:\TCP286\CONFIG.SAV',0
saved_bat db 'C:\TCP286\AUTOEXEC.SAV',0
live_cfg db 'C:\CONFIG.SYS',0
live_bat db 'C:\AUTOEXEC.BAT',0
cfg db 'DEVICE=C:\WINDOWS\HIMEM.SYS',13,10,'FILES=60',13,10,'BUFFERS=10',13,10,'LASTDRIVE=Z',13,10
cfg_len equ $-cfg
bat1 db '@ECHO OFF',13,10,'VER',13,10,'ECHO DOS_READY',13,10
bat_len equ $-bat1
bat2 db '@ECHO OFF    ',13,10,'CALL C:\WFW.BAT',13,10
buffer times 128 db 0
