CPU 286
BITS 16
ORG 100h
start:
 mov ah,0
 int 1ah
 mov [lo],dx
 mov [hi],cx
 mov dx,path
 mov ax,3d01h
 int 21h
 jnc short .ready
 cmp ax,2
 jne short error
 xor cx,cx
 mov ah,3ch
 int 21h
 jc short error
.ready:
 mov bx,ax
 xor cx,cx
 xor dx,dx
 mov ax,4202h
 int 21h
 jc short error
 mov dx,lo
 mov cx,4
 mov ah,40h
 int 21h
 jc short error
 cmp ax,4
 jne short error
 mov ah,3eh
 int 21h
 jc short error
 mov ax,4c00h
 int 21h
error:
 mov ax,4c01h
 int 21h
path db 'C:\TICKS.BIN',0
lo dw 0
hi dw 0
