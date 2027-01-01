from stage2 import second as before
import struct
def second(name,data):
 b=bytearray(before(name,data))
 x=bytes.fromhex
 def change(off,old,new):
  assert len(new)<=len(old) and b[off:off+len(old)]==old
  b[off:off+len(old)]=new.ljust(len(old),b'\x90')
 def jump(at,dest):return b'\xe9'+struct.pack('<h',dest-at-3)
 if name=='cl':
  # Common forward, non-overlapping, DF=0 copy with DX length. Both
  # original tails set CX=DX&3 before MOVSB and near RET.
  start=0x5ae0
  orig=x('8bcac1e902f366a58bca83e103f3a4c3')
  assert all(b[start+i:start+i+16]==orig for i in [0x110,0x47f])
  change(start+0x110,orig[:15],x('8bca80e1fcd1e9f3a5')+jump(0x119,0x487))
  change(start+0x47f,orig[:8],jump(0x47f,0x110))
 if name=='bl':
  h=int.from_bytes(b[60:64],'little');st=h+int.from_bytes(b[h+34:h+36],'little')
  n=int.from_bytes(b[st+2:st+4],'little');assert n==4080
  a=0xee0+n;end=a+2+8*int.from_bytes(b[a:a+2],'little')
  assert not any(b[end:end+8]) and end+8<=0x1f60
  change(0xee0+0x2d0,x('0f848f003d80020f84c400'),jump(0x2d0,n)+x('3d80027503')+jump(0x2d8,0x39f))
  b[a+8:end+8]=b[a:end]
  b[a:a+8]=x('7403')+jump(n+2,0x2d3)+jump(n+5,0x363)
  for k in (2,6):struct.pack_into('<H',b,st+k,n+8)
 return bytes(b)
