cpu 286
bits 16
; Called in the existing ExtTextOut frame after clipping and cursor exclusion.
%define xpos word [bp-0x58]
%define ypos word [bp-0x5a]
%define pitch word [bp-0x5c]
%define base word [bp-0x5e]
%define video word [bp-0x60]
%define fore byte [bp-0x62]
%define back byte [bp-0x64]
%define opaque word [bp-0x66]
%define idx word [bp-0x68]
%define wide word [bp-0x6a]
%define bitmap word [bp-0x6c]
%define right word [bp-0x6e]
%define oldpage byte [bp-0x70]
cld
lds si,[bp+0x14]
mov ax,[si+2]
mov opaque,ax
mov al,[si+8]
mov fore,al
mov al,[si+4]
mov back,al
lds si,[bp+0x2a]
mov ax,[si+4]
cmp [bp-0x1c],ax
jle .bottom
mov [bp-0x1c],ax
.bottom:
mov ax,[si+6]
mov pitch,ax
mov ax,[si+0xa]
mov base,ax
mov es,[si+0xc]
mov ax,[si+2]
cmp ax,[bp-0x16]
jle .set
mov ax,[bp-0x16]
.set:
mov right,ax
mov ax,[si]
mov video,ax
or ax,ax
jz .init
db 0x9a,0x58,0x1b,0xff,0xff
mov dx,0x3ce
mov al,9
out dx,al
inc dx
in al,dx
mov oldpage,al
.init:
mov idx,0
mov ax,[bp+0x28]
mov xpos,ax
.next:
mov bx,idx
lds si,[bp+0x1e]
mov al,[si+bx]
mov ds,[bp+0x1a]
sub al,[0x5f]
cmp al,[bp-0x3b]
jbe .good
mov al,[0x61]
.good:
xor ah,ah
imul bx,ax,6
mov ax,[bx+0x94]
mov wide,ax
or ax,ax
jnz .visible
jmp .advance
.visible:
cmp word [bx+0x98],0
je .small
jmp .finish
.small:
mov ax,[bx+0x96]
add ax,[bp-0x3a]
mov bitmap,ax
mov ax,[bp-0x20]
test ax,ax
js .early
cmp ax,[bp-0x1c]
jl .startrow
.early:
jmp .advance
.startrow:
mov ypos,ax
.row:
mov ax,ypos
mul pitch
add ax,base
adc dx,0
mov cx,xpos
add ax,cx
adc dx,0
test cx,cx
jns .linear
dec dx
.linear:
mov di,ax
cmp video,0
je .memory
; Start the bank at the first visible byte of the row.
test cx,cx
jns .page
sub ax,cx
sbb dx,-1
.page:
shl dl,2
shr ah,6
or ah,dl
mov al,9
mov dx,0x3ce
out dx,ax
and di,0x3fff
test cx,cx
jns .memory
mov di,cx
.memory:
mov si,bitmap
mov bx,wide
.col:
mov ah,[si]
add si,[bp-0x4c]
mov dl,8
.pixel:
test cx,cx
js .skip
cmp cx,[bp-0x1a]
jl .skip
cmp cx,right
jge .endrow
mov al,fore
test ah,0x80
jnz .put
cmp opaque,2
jne .skip
mov al,back
.put:
mov [es:di],al
.skip:
inc cx
inc di
shl ah,1
dec bx
jz .endrow
dec dl
jnz .pixel
jmp .col
.endrow:
inc bitmap
inc ypos
mov ax,ypos
cmp ax,[bp-0x1c]
jge .advance
jmp .row
.advance:
mov ax,wide
add ax,[bp-8]
cmp word [bp+0xe],0
je .step
lds si,[bp+0xc]
mov bx,idx
shl bx,1
mov ax,[si+bx]
.step:
add xpos,ax
inc idx
mov ax,idx
cmp ax,[bp+0x1c]
jae .finish
jmp .next
.finish:
cmp video,0
je .done
mov al,9
mov ah,oldpage
mov dx,0x3ce
out dx,ax
.done:
mov bx,xpos
mov [bp-0x1e],bx
