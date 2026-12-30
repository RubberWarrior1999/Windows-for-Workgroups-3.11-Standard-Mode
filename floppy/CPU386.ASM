; Exit code 0 if real-mode FLAGS bits 12..14 are writable (386 or later).
; Conservatively refuse the enhanced profile in ambiguous environments.
bits 16
cpu 286
org 100h
pushf
pop dx
mov ax,dx
and ax,08fffh
push ax
popf
pushf
pop ax
test ax,07000h
jnz reject
mov ax,dx
or ax,07000h
push ax
popf
pushf
pop ax
and ax,07000h
cmp ax,07000h
jne reject
mov ax,04c00h
jmp short done
reject:
mov ax,04c01h
done:
push dx
popf
int 21h
