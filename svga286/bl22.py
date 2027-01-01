from native20 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),4)
 e.put(0xc91,x('b85400'),x('b87000'))
 n=len(e.c)
 e.put(0xd70,x('b8c710ffd0'),jump(0xd70,n))
 code=(P/'R3/cltext2.bin').read_bytes()
 assert code.count(x('9a581bffff'))==1
 e.r+=struct.pack('<BBHHH',2,0,n+code.index(x('9a581bffff'))+3,2,0)
 e.c+=code+jump(n+len(code),0xd75)
 return e.done()
