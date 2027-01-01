from bl13 import build as before
from newseg import *
sites=[0x7370,0x7387,0x739f,0x73b6,0x73d4,0x73d8,0x73e3,0x73f0]
def build(src):
 b=bytearray(before(src));c,r=segment(b,2);t,k=hdr(b,2);pos=word(b,t)<<k
 for a in sites:
  assert c[a]==15 and c[a+1] in [0x84,0x85,0x89,0x86,0x83]
  assert not any(a<=word(r,i+2)<a+4 for i in range(0,len(r),8))
  offset=word(c,a+2)+2
  assert offset<128 and a+offset+2<=0x73f8
  b[pos+a:pos+a+4]=bytes([c[a+1]-16,offset,144,144])
 return bytes(b)
