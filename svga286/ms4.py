from ms3 import build as prev
from newseg import *
def build(src):
 b=prev(src);c,r=segment(b,2);x=bytes.fromhex
 assert c[0x4e1:0x4ed]==x('668b849600668946cebe6d00')
 assert c[0x11e:0x122]==x('0f84defe')
 assert not any(0x4e1<=word(r,k+2)<0x4ea or 0x11e<=word(r,k+2)<0x122 for k in range(0,len(r),8))
 n=len(c)
 c[0x4e1:0x4ea]=jump(0x4e1,n)+x('90')*6
 # Load both words before the first store. SI replaced immediately on return.
 c+=x('8b849600 8bb49800 8946ce 8976d0')
 c+=jump(len(c),0x4ea)
 m=len(c)
 c[0x11e:0x122]=jump(0x11e,m)+x('90')
 c+=x('7403')+jump(m+2,0x122)+jump(m+5,0)
 return newseg(b,2,c,r)
