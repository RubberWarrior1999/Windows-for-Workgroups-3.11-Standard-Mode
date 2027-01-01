from verify import *
def tests():
 m=machine('bl22',2)
 w=lambda x:struct.pack('<H',x)
 wr=m.reg_write;rd=m.reg_read
 n=0
 for a in [0x13f6,0x15e9]:
  for mode in (0,2):
   for page in range(64):
    for off in (0,1,0x3ffe,0x3fff):
     wr(UC_X86_REG_AX,0xaa00|page);wr(UC_X86_REG_BX,off);wr(UC_X86_REG_DI,mode)
     run(m,a,a+36)
     bank=rd(UC_X86_REG_AX)&255;pos=rd(UC_X86_REG_BX)
     assert bank*16384+pos==page*16384+off and pos<(32768 if mode else 65536)
     n+=1
 values=[-2147483648,-65537,-65536,-1,0,1,65535,65536,65537,2147483647]
 values+=[rng.randint(-2**31,2**31-1) for _ in range(10)]
 for old in values:
  for new in values:
   wr(UC_X86_REG_SI,0x100)
   m.mem_write(0x20100,struct.pack('<i',old))
   wr(UC_X86_REG_CX,(new>>16)&65535);wr(UC_X86_REG_DX,new&65535)
   run(m,0x220e,0x2250 if old>=new else 0x2216)
 seen=[]
 def watch(m,access,addr,size,value,_):
  seen.append((addr,size,m.reg_read(UC_X86_REG_EFLAGS)&512))
 m.hook_add(u.UC_HOOK_MEM_WRITE,watch,begin=0x217b8,end=0x217bb)
 for j in range(256):
  flags=0x3002|(rng.getrandbits(12)&0xed5)
  wr(UC_X86_REG_EFLAGS,flags);wr(UC_X86_REG_SP,0x900);wr(UC_X86_REG_DS,0x2000)
  wr(UC_X86_REG_AX,0x100+j);wr(UC_X86_REG_DX,0x3000)
  run(m,0x2239,0x2250)
  assert m.mem_read(0x217b8,4)==w(0x100+j)+w(0x3000)
  assert m.mem_read(0x30108+j,4)==w(0x2261)+w(0)
  assert rd(UC_X86_REG_SP)==0x900 and rd(UC_X86_REG_EFLAGS)&0x3fff==flags
  wr(UC_X86_REG_ES,0x2000)
  run(m,0x2272,0x227f)
  assert m.mem_read(0x217b8,4)==bytes(4) and rd(UC_X86_REG_DS)==0x3000 and rd(UC_X86_REG_SI)==0x100+j
  assert rd(UC_X86_REG_SP)==0x900 and rd(UC_X86_REG_EFLAGS)&512==flags&512
 assert seen==[(0x217b8,2,0),(0x217ba,2,0)]*512
 return dict(bank=n,comparison=len(values)**2,pointer=j+1)
if __name__=='__main__':print(tests())
