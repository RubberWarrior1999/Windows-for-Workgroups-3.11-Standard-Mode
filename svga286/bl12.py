from bl11 import build as before
from newseg import *
sites=[0x7400,0x7417,0x742a,0x7438,0x7442,0x7448,0x7452,0x7466,0x7477,0x7487,0x7492,0x749c,0x74ac,0x74bc,0x74cc,0x74f3,0x750d]
def build(src):
 b=bytearray(before(src));c,r=segment(b,2);t,k=hdr(b,2);pos=word(b,t)<<k
 for a in sites:
  assert c[a]==15 and c[a+1] in [0x84,0x85,0x8d,0x8e,0x8f]
  assert not any(a<=word(r,i+2)<a+4 for i in range(0,len(r),8))
  offset=word(c,a+2)+2
  assert offset<128 and a+offset+2<=0x7516
  b[pos+a:pos+a+4]=bytes([c[a+1]-16,offset,144,144])
 return bytes(b)
