"""Decline unsupported hardware stretching so GDI can rasterize it."""
from bl16 import build as prev
from rev3 import *
def build(src):
 e=Edit(prev(src),7)
 for a,t in [(0x13a8,0x137e),(0x9c1,0x997)]:
  assert e.c[t:t+3]==x('b8ffff')
  e.put(a,x('0fa06656'),jump(a,t))
 return e.done()
