from verify import *
def check(k):
 pair=[machine(v,3) for v in ('bl14',k)]
 n=0
 for width in [*range(1,33),63,64,127,128,255,256,511,640,800,1024,1280]:
  for odd in range(2):
   for rows,budget in [(1,1),(3,2),(4,5)]:
    r=[rng.randrange(65536) for i in range(3)]+[width,0x101,0x200+odd,0x800,0x900]
    data=rng.randbytes(8192)
    pitch=width+4+(width&1)
    gap=pitch-width
    out=[]
    for m in pair:
     for reg,val in zip(regs,r):m.reg_write(reg,val)
     m.reg_write(UC_X86_REG_EFLAGS,0x202)
     m.mem_write(0x20000,data);m.mem_write(0x30000,b'x'*8192)
     m.mem_write(0x40800-10,struct.pack('<4H',gap,budget,gap,rows))
     m.mem_write(0x40900,b'\x00\x90')
     run(m,0x885,0x9000)
     actual=bytes(m.mem_read(0x30000,8192))
     expected=bytearray(b'x'*8192)
     for i in range(min(rows,budget)):
      a=r[4]+i*pitch;b=r[5]+i*pitch
      expected[b:b+width]=data[a:a+width]
     assert expected==actual,(width,odd,rows,budget)
     out.append((state(m),actual,bytes(m.mem_read(0x407e0,320))))
    assert out[0]==out[1]
    n+=1
 return n
if __name__=='__main__':print('copies',check(sys.argv[1]))
