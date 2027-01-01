cpu 286
bits 16
; Existing frame and clipped glyph spans built by the Microsoft front end.
; Only private locals. SS:0..15 remains live for Windows throughout.
%define x0 word [bp-0x86]
%define y0 word [bp-0x88]
%define pitch word [bp-0x8a]
%define base word [bp-0x8c]
%define mode word [bp-0x8e]
%define nrow word [bp-0x90]
%define bank word [bp-0x92]
%define width word [bp-0x94]
cld
lds si,[bp+0x14]
mov ax,[si+2]
mov mode,ax
lds si,[bp+0x2a]
mov ax,[si+6]
mov pitch,ax
mov ax,[si+0xa]
mov base,ax
mov ax,[si+0xc]
mov es,ax
mov ax,[si]
mov bank,ax
mov ds,[bp-0x40]
mov ax,[bp-0x5c]
mov x0,ax
mov bx,[bp-0x2e]
.next:
mov cx,[ss:bx]
test cx,0x8000
jz .have
jmp .done
.have:
xor ch,ch
jcxz .empty
mov width,cx
cmp word [bp-0x2a],0
jle .empty
cmp word [ss:bx-2],0
je .valid
.empty:
jmp .done
.valid:
mov si,[ss:bx-4]
mov ax,[bp-0x5a]
mov y0,ax
mov ax,[bp-0x2a]
mov nrow,ax
.row:
mov ax,y0
mul pitch
add ax,base
adc dx,0
add ax,x0
adc dx,0
mov di,ax
mov [bp-0x96],dx
cmp bank,0
je .memory
db 0x9a,0x72,0x28,0xff,0xff
.memory:
mov ah,[si]
inc si
mov cx,width
mov dx,x0
.pixel:
cmp dx,[bp-0x54]
jl .skip
cmp dx,[bp-0x50]
jge .skip
mov al,[bp-0xa]
test ah,0x80
jnz .write
cmp mode,2
jne .skip
mov al,[bp-8]
.write:
mov [es:di],al
.skip:
inc di
jnz .same
cmp bank,0
je .same
cmp cx,1
je .same
push ax
push cx
push dx
mov dx,[bp-0x96]
inc dx
db 0x9a,0x72,0x28,0xff,0xff
pop dx
pop cx
pop ax
.same:
inc dx
shl ah,1
loop .pixel
inc y0
dec nrow
jnz .row
mov ax,width
add x0,ax
sub bx,6
jmp .next
.done:
; jump to original restore block appended by the linker
