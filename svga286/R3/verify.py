from pathlib import Path
import sys,struct,random,json,hashlib
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P))
from newseg import segment
import unicorn as u
from unicorn.x86_const import *
assert __debug__
rng=random.Random(286)
def machine(n,s):
 m=u.Uc(u.UC_ARCH_X86,u.UC_MODE_16)
 m.mem_map(0,0x60000)
 b=next((P/n).glob('*.DRV')).read_bytes()
 assert hashlib.sha256(b).hexdigest()==json.loads((P/n/'video.json').read_text())['extra']
 m.mem_write(0,bytes(segment(b,s)[0]))
 for r,v in [(UC_X86_REG_CS,0),(UC_X86_REG_DS,0x2000),(UC_X86_REG_ES,0x3000),(UC_X86_REG_SS,0x4000)]:m.reg_write(r,v)
 return m
regs=[UC_X86_REG_AX,UC_X86_REG_BX,UC_X86_REG_CX,UC_X86_REG_DX,UC_X86_REG_SI,UC_X86_REG_DI,UC_X86_REG_BP,UC_X86_REG_SP,UC_X86_REG_DS,UC_X86_REG_ES,UC_X86_REG_SS]
def state(m):return [m.reg_read(k)for k in regs]+[m.reg_read(UC_X86_REG_EFLAGS)&0xfd5]
def run(m,a,b):
 m.emu_start(a,b,count=100000)
 assert m.reg_read(UC_X86_REG_IP)==b
def stack():
 pair=[machine(v,2)for v in ('ms11','ms12')]
 for j in range(512):
  sp=[0x80,0x81,0x1234,0xfffe][j%4];flags=2|rng.getrandbits(12)&0xed5
  initial=rng.randbytes(32);middle=rng.randbytes(16);inner=rng.randbytes(16)
  r0=[rng.randrange(65536)for k in regs[:7]]+[sp]
  out=[]
  for m in pair:
   for k,v in zip(regs,r0):m.reg_write(k,v)
   m.reg_write(UC_X86_REG_EFLAGS,flags)
   m.mem_write(0x40000,initial);m.mem_write(0x40000+sp-40,b'X'*42)
   snaps=[]
   for a,b,buf,expected in [(0x1054,0x106c,initial[:16],sp-16),(0x1054,0x106c,middle,sp-32),(0x1137,0x114f,inner,sp-16),(0x1137,0x114f,middle,sp)]:
    m.mem_write(0x40000,buf)
    run(m,a,b)
    snaps.append((state(m),bytes(m.mem_read(0x40000,32)),bytes(m.mem_read(0x40000+sp-40,42))))
    assert m.reg_read(UC_X86_REG_SP)==expected
    if a==0x1137:assert bytes(m.mem_read(0x40000,16))==(middle if expected<sp else initial[:16])
   assert bytes(m.mem_read(0x40000,32))==initial
   out.append(snaps)
  assert out[0]==out[1]
 return j+1
if __name__=='__main__':print('stack',stack())
