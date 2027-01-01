from bl12 import build as before
from newseg import *
def build(src):
 b=bytearray(before(src));c,r=segment(b,2);s,k=hdr(b,2);off=word(b,s)<<k
 x=bytes.fromhex
 assert c[0x2674:0x2681]==x('8a46088ae08bd066c1c0108bc2')
 assert not any(0x2674<=word(r,i+2)<0x278c for i in range(0,len(r),8))
 b[off+0x267b:off+0x267f]=x('90909090')
 for row in range(8):
  a=0x26af+28*row
  assert c[a:a+9]==x('d1e9f366ab13c9f3ab')
  b[off+a:off+a+9]=x('f3abeb059090909090')
 return bytes(b)
