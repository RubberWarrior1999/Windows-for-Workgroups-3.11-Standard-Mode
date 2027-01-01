from ms12 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),2)
 e.put(0x378,x('c8840000'),x('c8940000'))
 a=len(e.c)
 e.put(0x106c,x('36892e0e00'),jump(0x106c,a))
 code=(P/'R3/glyph2.bin').read_bytes()
 assert code.count(x('9a7228ffff'))==1
 e.r+=struct.pack('<BBHHH',2,0,a+code.index(x('9a7228ffff'))+3,1,0)
 e.c+=code+jump(a+len(code),0x1137)
 return e.done()
