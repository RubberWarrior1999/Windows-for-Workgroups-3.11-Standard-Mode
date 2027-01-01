from bl6 import build as before
from newseg import *
def build(src):
 import capstone,keystone
 b=before(src);c,r=segment(b,1)
 asm=keystone.Ks(keystone.KS_ARCH_X86,keystone.KS_MODE_16)
 def emit(line):return bytes(asm.asm(line)[0])
 def store(a,lo,hi):return emit('mov word ptr ['+a+'],'+lo+';mov word ptr ['+a+'+2],'+hi)
 cap=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16)
 assert all(not 0xc00<=word(r,j+2)<0xd4c for j in range(0,len(r),8))
 seq=bytearray();loop=None
 for i in cap.disasm(bytes(c[0xc00:0xd4c]),0xc00):
  a=i.address
  if a==0xcf6:loop=len(seq)
  if a==0xd1e:
   assert i.mnemonic=='jne' and -128<=loop-len(seq)-2<0
   seq+=bytes([0x75,(loop-len(seq)-2)&255])
  elif a==0xc54:seq+=emit('mov ax,[bp+10];mov dx,[bp+12]')
  elif a==0xc58:seq+=emit('add ax,3;adc dx,0')
  elif i.bytes[0]==0x66:
   if i.mnemonic=='sub' and i.op_str=='eax, eax':seq+=emit('sub ax,ax')
   else:
    assert i.mnemonic=='mov' and i.op_str.startswith('dword ptr [')
    addr,value=i.op_str[11:].split('], ')
    if value=='eax':seq+=store(addr,'ax','dx' if a==0xc60 else 'ax')
    else:
     v=int(value,0);seq+=store(addr,str(v&65535),str((v>>16)&65535))
  else:seq+=i.bytes
 assert a==0xd48
 c[0xc00:0xc03]=jump(0xc00,len(c))
 c+=seq+jump(len(c)+len(seq),0xd4c)
 return newseg(b,1,c,r)
