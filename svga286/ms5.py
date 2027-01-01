"""Laboratory-only expansion of the BitBlt save frame. 286 high words modelled by DGROUP slots."""
from ms4 import build as prev
from newseg import *
def build(src):
 b=bytearray(prev(src));c,r=segment(b,1);x=bytes.fromhex
 h=struct.unpack_from('<I',b,60)[0]
 assert b[h+55]==8
 b[h+55:h+60]=bytes(5)
 assert c[0x16a0:0x16b2]==x('8cd89045558bec1e8ed881ece40066576656')
 assert c[0x16ba:0x16c3]==x('66a124186689861cff')
 assert c[0x197b:0x1983]==x('665e665f8d66fe1f')
 assert word(b,hdr(b,17)[0]+6)==6192
 # Save EDI then ESI, preserving original offsets of all saved low/high words.
 n=len(c)
 c[0x16ae:0x16b2]=jump(0x16ae,n)+x('90')
 c+=x('ff362c18 57 ff362a18 56')
 c+=jump(len(c),0x16b2)
 # DS:1824 is stable between reads. Restore SI from the original frame.
 n=len(c)
 c[0x16ba:0x16c3]=jump(0x16ba,n)+x('90')*6
 c+=x('a12418 8b362618 89861cff 89b61eff 8bb612ff')
 c+=jump(len(c),0x16c3)
 n=len(c)
 c[0x197b:0x197f]=jump(0x197b,n)+x('90')
 c+=x('beffff 8ede 5e 8f062a18 5f 8f062c18')
 c+=jump(len(c),0x197f)
 r+=struct.pack('<BBHHH',2,0,n+1,17,0)
 return newseg(b,1,c,r)
