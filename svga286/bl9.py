from bl8 import build as before
from newseg import *
def build(src):
 b=bytearray(before(src));c,r=segment(b,2)
 d,_=hdr(b,11);base=word(b,d+6);assert base==29668
 struct.pack_into('<H',b,d+6,base+4)
 assert c[0x4b56:0x4b5a]==bytes.fromhex('66576656')
 assert c[0x61a4:0x61aa]==bytes.fromhex('665e665f8d66')
 n=len(c);c[0x4b56:0x4b5a]=jump(0x4b56,n)+b'\x90'
 for k in (7,6):c+=bytes.fromhex('ff36')+struct.pack('<H',base+2*(k-6))+bytes([0x50+k])
 c+=jump(len(c),0x4b5a)
 n=len(c);c[0x61a4:0x61a8]=jump(0x61a4,n)+b'\x90'
 c+=bytes.fromhex('beffff 8ede')
 r+=struct.pack('<BBHHH',2,0,n+1,11,0)
 for k in (6,7):c+=bytes([0x58+k])+bytes.fromhex('8f06')+struct.pack('<H',base+2*(k-6))
 c+=jump(len(c),0x61a8)
 for a in [0x4b5f,0x4b67,0x4b72,0x4b88,0x4b8c,0x4b9a,0x4ba2,0x4bf1,0x6197]:
  dst=(a+4+word(c,a+2))&65535
  assert c[a]==15 and dst in [0x616f,0x6181,0x4c13,0x4c04,0x61a0] and 128<=c[a+1]<144
  assert not any(a<=word(r,j+2)<a+4 for j in range(0,len(r),8))
  n=len(c);c+=bytes([c[a+1]-16,3])+jump(n+2,a+4)+jump(n+5,dst)
  c[a:a+4]=jump(a,n)+b'\x90'
 return newseg(b,2,c,r)
