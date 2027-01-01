from bl9 import build as before
from newseg import *
def build(src):
 b=before(src);c,r=segment(b,4);x=bytes.fromhex
 assert c[0xe63:0xe6f]==x('668b879600668946b68bdaad')
 assert not any(0xe63<=word(r,i+2)<0xe6c for i in range(0,len(r),8))
 n=len(c)
 c[0xe63:0xe6c]=jump(0xe63,n)+x('90')*6
 c+=x('8b879600 8b9f9800 8946b6 895eb8')
 c+=jump(len(c),0xe6c)
 return newseg(b,4,c,r)
