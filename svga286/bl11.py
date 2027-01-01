from bl10 import build as before
from newseg import *
sites=[0x7288,0x72ad,0x72be,0x72c4,0x72cd,0x72d6,0x72e4,0x733d]
def build(src):
 b=before(src);c,r=segment(b,2)
 for a in sites:
  assert c[a]==15 and c[a+1]in (0x84,0x85)
  assert not any(a<=word(r,i+2)<a+4 for i in range(0,len(r),8))
  op=c[a+1]-16;dest=a+4+word(c,a+2)
  if dest<=a+129:c[a:a+4]=bytes([op,dest-a-2,144,144])
  else:
   n=len(c);c[a:a+4]=jump(a,n)+b'\x90'
   c+=bytes([op,3])+jump(n+2,a+4)+jump(n+5,dest)
 return newseg(b,2,c,r)
