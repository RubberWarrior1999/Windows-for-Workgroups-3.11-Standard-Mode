"""Do not advertise the 386-only resident glyph accelerator. Driver can
decline ExtTextOut to request GDI software rasterization (80000000h).
No changes to the GDI entry points or their return values."""
from bl15a import build as prev
from rev3 import *
def build(src):
 b=bytearray(prev(src));t,k=hdr(b,11)
 assert word(b,t+2)>=0x1934
 pos=(word(b,t)<<k)+0x1932
 assert word(b,pos)==1
 struct.pack_into('<H',b,pos,0)
 return bytes(b)
