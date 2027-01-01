"""Private glyph offsets. Keep the high half of EBX in a new local word."""
from ms10 import build as before
from newseg import *
def build(src):
 b=before(src);c,r=segment(b,2);x=bytes.fromhex
 assert c[0x378:0x37c]==x('c8820000')
 c[0x379]=0x84
 def expand(a,old,new):
  assert c[a:a+len(old)]==old and len(old)>=3
  assert not any(a<=word(r,i+2)<a+len(old) for i in range(0,len(r),8))
  n=len(c)
  c[a:a+len(old)]=jump(a,n).ljust(len(old),b'\x90')
  c.extend(new+jump(n+len(new),a+len(old)))
 n=len(c)
 expand(0xa3e,x('0f848600'),x('7503')+jump(n+2,0xac8))
 for a in [0xa81,0xae0,0xbd9,0xc84,0xdcb,0xe6e]:
  # AX is live. Keep the low word on the stack across the high read.
  expand(a,x('66268b9f9600'),x('26ffb79600 268b9f9800 899e7cff 5b'))
 for a in [0xbd1,0xcd2]:
  expand(a,x('668b5ece'),x('8b5ed0 899e7cff 8b5ece'))
 for a in [0xa8c,0xaa7,0xaef,0xb16,0xbe4,0xc03,0xc8f,0xcb9,0xdd6,0xdf5,0xe79]:
  # Only the upper word is affected. Downstream arithmetic regenerates flags.
  assert c[a:a+7]==x('6681c300000100')
  c[a:a+7]=x('83867cff01 9090')
 for a in [0xb0b,0xb24,0xcae,0xcc7,0xceb,0xcf8]:
  assert c[a]in (80,82)
  expand(a,c[a:a+1]+x('6653'),c[a:a+1]+x('ffb67cff53'))
 return newseg(b,2,c,r)
