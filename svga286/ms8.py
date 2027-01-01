"""286 ET4000 experiment. Return 'not accelerated' via Microsoft's CLC/RETF path.
The original generic BitBlt software rasterizer at 1:192C must still run.
No return-success stub. This experiment does not claim generated code is 286-safe.
"""
from ms7 import build as prev
from newseg import *
def build(src):
 b=bytearray(prev(src))
 main,_=segment(b,1);assert main[0x1926:0x192c]==bytes.fromhex('ff9e1cff7248')
 c,r=segment(b,10);s,k=hdr(b,10);pos=word(b,s)<<k
 assert c[0x16:0x19]==bytes.fromhex('8a4610') and c[0x4a:0x4c]==bytes.fromhex('f8cb')
 assert not any(0x16<=word(r,j+2)<0x19 for j in range(0,len(r),8))
 b[pos+0x16:pos+0x19]=jump(0x16,0x4a)
 return bytes(b)
