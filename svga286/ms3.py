from stage2 import second
from newseg import *
def build(src):
 b=bytearray(second('ms',src));c,r=segment(b,2)
 x=bytes.fromhex
 assert c[0x37f:0x385]==x('665666576655')and c[0x42c:0x432]==x('665d665f665e')
 # Three emulated high words in the zero-initialized extension of DGROUP.
 # Preserve both halves of all saved registers in their original frame slots.
 d,_=hdr(b,17);hi=word(b,d+6);assert hi==6186
 struct.pack_into('<H',b,d+6,hi+6)
 start=len(c)
 c[0x37f:0x385]=jump(0x37f,start)+x('909090')
 for i,k in enumerate([6,7,5]):c+=x('ff36')+struct.pack('<H',hi+2*i)+bytes([0x50+k])
 c+=jump(len(c),0x385)
 exit=len(c)
 c[0x42c:0x432]=jump(0x42c,exit)+x('909090')
 # Load the selector via the existing internal relocation chain, not the
 # potentially changed DS of the text callback. Old SI is still stacked.
 assert c[0x376:0x378]==x('ffff')
 c[0x376:0x378]=struct.pack('<H',exit+1)
 c+=x('beffff8ede')
 for i,k in [(2,5),(1,7),(0,6)]:c+=bytes([0x58+k])+x('8f06')+struct.pack('<H',hi+2*i)
 c+=jump(len(c),0x432)
 return newseg(b,2,c,r)
