from ms9 import build as before
from newseg import *
def build(src):
 b=before(src);c,r=segment(b,1)
 n=len(c)
 assert c[0x2a56:0x2a59]==bytes.fromhex('0fb6ce')
 assert not any(0x2a56<=word(r,i+2)<0x2a59 for i in range(0,len(r),8))
 c[0x2a56:0x2a59]=jump(0x2a56,n)
 c+=bytes.fromhex('8ace b500')+jump(n+4,0x2a59)
 return newseg(b,1,c,r)
