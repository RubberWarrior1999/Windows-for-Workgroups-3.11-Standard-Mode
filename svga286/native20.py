from native19 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),1)
 # DWORD equality. Low half unequal short-circuits the comparison.
 for a,old,body in [(0xd69,'66837f0cff','837f0cff7504837f0eff'),(0xd7e,'6626837c0800','26837c0800750526837c0a00'),(0xd9c,'6626837d0cff','26837d0cff750526837d0eff')]:
  e.out(a,x(old),x(body))
 return e.done()
