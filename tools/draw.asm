push cs
pop ds
mov si,0x576
mov dx,0x3ce
mov ax,0x0005
out dx,ax
mov ax,0x0003
out dx,ax
mov ax,0x0001
out dx,ax
mov ax,0xff08
out dx,ax
mov dx,0x3c4
mov bl,1
plane:
mov ah,bl
mov al,2
out dx,ax
mov di,35857

mov cx,425
row:
push cx
xor cx,cx
packet:
lodsb
test al,al
jz next
js run
mov cl,al
rep movsb
jmp packet
run:
and al,0x7f
mov cl,al
lodsb
rep stosb
jmp packet
next:
sub di,125
pop cx
loop row
shl bl,1
cmp bl,16
jb plane
mov bx,0xff00


