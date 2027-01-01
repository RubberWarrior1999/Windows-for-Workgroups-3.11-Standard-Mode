from verify import *
def check():
 pair=[machine(k,3) for k in ('bl14','bl22')];n=0
 for width in (1,2,3,4,5,7,8,9,11,16,64,320,640,1024):
  for gap in (0,1,2,3,4,7,16):
   for parity in (0,1):
    for reverse in (False,True):
     a=256+parity;b=a+gap
     if not reverse:a,b=b,a
     base=rng.randbytes(2048)
     expected=bytearray(base);expected[b:b+width]=base[a:a+width]
     out=[]
     for m in pair:
      m.reg_write(UC_X86_REG_ES,0x2000)
      end=width-1 if reverse else 0
      for reg,val in zip(regs,[7,8,9,width,a+end,b+end,0x800,0x900]):m.reg_write(reg,val)
      m.reg_write(UC_X86_REG_EFLAGS,0x202)
      m.mem_write(0x20000,base)
      m.mem_write(0x40800-10,struct.pack('<4H',0,1,0,1))
      m.mem_write(0x40900,b'\x00\x90')
      run(m,0x8b6 if reverse else 0x885,0x9000)
      assert m.mem_read(0x20000,2048)==expected,(a,b,width,reverse)
      out.append(state(m))
     assert out[0]==out[1]
     n+=1
 return n
if __name__=='__main__':print('overlap',check())
