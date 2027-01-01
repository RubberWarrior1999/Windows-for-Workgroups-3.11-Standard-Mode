from bl7 import build as prev
from newseg import *
def build(src):
 b=bytearray(prev(src));h=struct.unpack_from('<I',b,60)[0]
 # Preload segment 1 is now after the linker fast-load range.
 assert b[h+55]==8
 b[h+55]=0
 b[h+56:h+60]=bytes(4)
 return bytes(b)
