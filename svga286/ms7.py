from ms6 import build as before
from newseg import *
def build(src):
 b=before(src);c,r=segment(b,10)
 for a,op,dst in [(0x2a,0x84,0x125),(0x3c,0x84,0xdf),(0x46,0x84,0x103),(0x109,0x84,0x4a),(0x143,0x84,0x4a),(0x818,0x85,0x8c2),(0xfab,0x85,0xf27)]:
  assert c[a:a+2]==bytes([15,op]) and (a+4+word(c,a+2))&65535==dst
  assert all(not a<=word(r,k+2)<a+4 for k in range(0,len(r),8))
  n=len(c)
  c[a:a+4]=jump(a,n)+b'\x90'
  c+=bytes([op-16,3])+jump(n+2,a+4)+jump(n+5,dst)
 return newseg(b,10,c,r)
