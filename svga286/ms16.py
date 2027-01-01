from ms12 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),2)
 e.put(0x378,x('c8840000'),x('c8960000'))
 a=len(e.c)
 # Entry and exit use no shared SS scratch and never restore stale SS data.
 assert e.c[0x1054]==0xe9 and e.c[0x114f]==0xc3
 e.put(0x1054,e.c[0x1054:0x106c],jump(0x1054,a))
 code=(P/'R3/glyph3.bin').read_bytes()
 sig=x('9a7228ffff')
 assert code.count(sig)==2
 for i in (code.index(sig),code.rindex(sig)):
  e.r+=struct.pack('<BBHHH',2,0,a+i+3,1,0)
 e.c+=code+jump(a+len(code),0x114f)
 return e.done()
