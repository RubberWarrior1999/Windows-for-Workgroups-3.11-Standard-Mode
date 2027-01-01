from verify import *
def test():
 m=machine('ms16',2)
 ss=0x40000
 def w(a,v):m.mem_write(ss+a,struct.pack('<H',v&65535))
 def a16(reg):return m.reg_read(reg)
 # Substitute the external bank device only. Execute the actual 286 caller.
 def bank(m,pc,size,_):
  if size==5 and m.mem_read(pc,5)==b'\x9a\x72\x28\xff\xff':
   calls.append(a16(UC_X86_REG_DX))
   m.mem_write(ss,marker)
   m.reg_write(UC_X86_REG_IP,pc+5)
 def touch(m,access,addr,size,value,_):
  raise ValueError((access,addr,size))
 m.hook_add(u.UC_HOOK_CODE,bank)
 m.hook_add(u.UC_HOOK_MEM_WRITE|u.UC_HOOK_MEM_READ,touch,begin=ss,end=ss+15)
 for j in range(256):
  calls=[];marker=rng.randbytes(16)
  bp=0x1800+2*j;sp=bp-0x220
  for reg,v in [(UC_X86_REG_BP,bp),(UC_X86_REG_SP,sp),(UC_X86_REG_EFLAGS,0x202)]:m.reg_write(reg,v)
  width=j%8+1; start=65536-(1+j//8%8); fg=j%254+1
  mode=1+(j//64)%2
  bits=rng.randrange(256)
  m.mem_write(ss,bytes(16))
  m.mem_write(0x30000,b'Q'*65536)
  m.mem_write(0x20100,bytes([bits]))
  m.mem_write(0x20200,struct.pack('<7H',1,640,480,640,0,0,0x3000))
  m.mem_write(0x20302,struct.pack('<H',mode))
  for off,value in [(0x14,0x300),(0x16,0x2000),(0x2a,0x200),(0x2c,0x2000),(-0x40,0x2000),(-0x5c,start%640),(-0x5a,start//640),(-0x2e,sp+10),(-0x2a,1),(-0x54,0),(-0x50,640),(-10,fg),(-8,0)]:w(bp+off,value)
  for off,val in [(10,width),(8,0),(6,0x100),(4,65535),(0,0x9000)]:w(sp+off,val)
  m.mem_write(ss+sp-32,b'Y'*12)
  run(m,0x1054,0x9000)
  assert a16(UC_X86_REG_SP)==sp+2 and a16(UC_X86_REG_BP)==bp
  assert m.mem_read(ss,16)==marker and m.mem_read(ss+sp-32,12)==b'Y'*12
  assert calls==([0,1] if start+width>65536 else [0]),(calls,start,width)
  for p in range(width):
   expect=fg if (bits&(128>>p)) else (0 if mode==2 else 81)
   assert m.mem_read(0x30000+((start+p)&65535),1)[0]==expect
 return j+1
if __name__=='__main__':print('text',test())
