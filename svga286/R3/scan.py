"""Isolated execution of the actual NE 9 clipping, row copies and return.
No vendor code is embedded. Uses the same local fixtures as R3/verify.py."""
from verify import *
def check(name='ms17'):
 m=machine(name,9)
 bp=0x3000;sp=0x2800;put=m.mem_write;rd=m.reg_read;wr=m.reg_write
 def w(off,val):put(0x40000+bp+off,struct.pack('<H',val&65535))
 def get(off):return struct.unpack('<H',m.mem_read(0x40000+bp+off,2))[0]
 for j in range(384):
  wr(UC_X86_REG_EFLAGS,0x3202) # CLD at 0e27
  h=j%32+1
  top=(j//32)%4
  bottom=(j//128)*3
  visible=max(h-top-bottom,0)
  wr(UC_X86_REG_SP,sp);wr(UC_X86_REG_BP,bp)
  wr(UC_X86_REG_ES,0x3000);wr(UC_X86_REG_DI,0x100)
  put(0x30100,struct.pack('<HHH',1,640,480))
  put(0x20100,struct.pack('<HHHH',0,40+top,639,40+h-bottom))
  put(0x40000+sp,struct.pack('<H',0x9000))
  for off,val in [(8,0x100),(10,0x2000),(-4,8),(-6,h),(0x28,40),(0x2a,20),(0x1c,0),(0x1e,0),(0x18,h),(0x1a,8)]:w(off,val)
  run(m,0x1326,0x9000)
  assert (rd(UC_X86_REG_EFLAGS)&1)==int(visible==0)
  if not visible:
   run(m,0xf12,0x131b);assert rd(UC_X86_REG_AX)==0
   continue
  assert get(0x18)==visible and get(0x1c)==bottom
  run(m,0xf27,0xf2a)
  assert get(-6)==visible and rd(UC_X86_REG_CX)==20
  src=bytes((q*17+j)%256 for q in range(8*h))
  put(0x20200,src);put(0x30200,b'X'*(8*h))
  for off,val in [(0x20,0x200+8*bottom),(0x22,0x2000),(-14,0x200+8*(h-1-bottom)),(-12,0x3000),(-0x116,0x11c0),(-16,15),(-10,1)]:w(off,val)
  run(m,0x1050,0x1313)
  assert get(0x18)==0
  expected=b'X'*(8*top)+b''.join(src[8*i:8*i+8]for i in reversed(range(bottom,h-top)))+b'X'*(8*bottom)
  assert m.mem_read(0x30200,h*8)==expected,(j,h,visible)
  for caller in [0xe14,0x1234]:
   w(2,caller)
   flags=0x3202|rng.getrandbits(12)&0xcd5
   wr(UC_X86_REG_EFLAGS,flags);start=state(m)
   run(m,0x1318,0x131b)
   assert rd(UC_X86_REG_AX)==(visible if caller==0xe14 else 1)
   assert state(m)[1:]==start[1:]
  run(m,0xe39,0x131b);assert rd(UC_X86_REG_AX)==65535
 return j+1
if __name__=='__main__':print(check())
