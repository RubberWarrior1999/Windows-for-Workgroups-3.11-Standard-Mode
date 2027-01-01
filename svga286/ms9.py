"""Cursor masks. Store all bits of FFFFFFFF and 00000000 in the same order."""
from ms8 import build as before
from newseg import *
def build(src):
 b=bytearray(before(src))
 c,r=segment(b,1);s,k=hdr(b,1);pos=word(b,s)<<k
 a=0x2c6b
 old=bytes.fromhex('66b8ffffffff e80600 6633c0 bf1c17 66ab ab b91000 aa 66a5 ab 66a5 aa e2f7 66ab ab c3')
 new=bytes.fromhex('b8ffff909090 e80600 33c090 bf1c17 abab ab b91000 aa a5a5 ab a5a5 aa e2f7 abab ab c3')
 assert len(old)==len(new) and c[a:a+len(old)]==old
 assert not any(a<=word(r,i+2)<a+len(old) for i in range(0,len(r),8))
 b[pos+a:pos+a+len(old)]=new
 return bytes(b)
