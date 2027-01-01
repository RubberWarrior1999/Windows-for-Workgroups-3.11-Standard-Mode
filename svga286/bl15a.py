from bl14 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),3)
 for a in [0x89b,0x8e2]:
  e.out(a,x('8bcaf366a5'),x('8bca03c9f3a5'))
 for a in [0x110,0x47f]:
  e.out(a,x('8bcac1e902f366a5'),x('8bca80e1fcd1e9f3a5'))
 return e.done()
