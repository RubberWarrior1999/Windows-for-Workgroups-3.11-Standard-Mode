"""R4. Return the vertically clipped BI_RGB height on completed scan conversion."""
from ms16 import build as previous
from rev3 import *
def build(src):
 e=Edit(previous(src),9)
 # Height in BP-6 is dead after the bounds checks at 1326. BP+18
 # now contains clipped scanlines and is consumed by the row loop.
 assert e.c[0xe11:0xe14]==x('e80900')
 assert e.c[0xf22:0xf27]==x('e80104 72eb')
 assert e.c[0x13b6:0x13b9]==x('897e18')
 assert e.c[0x1061:0x1066]==x('ff4e18 7422')
 assert e.c[0x1088:0x108b]==x('e98802')
 e.out(0xf27,x('8b4e2a'),x('8b4e18 894efa 8b4e2a'))
 # Only change the direct caller. Keep flags and any other caller's Boolean.
 # Failure, empty intersection and compressed images all exit via 131B.
 e.out(0x1318,x('b80100'),x('9c 817e02140e b80100 7503 8b46fa 9d'))
 return e.done()
