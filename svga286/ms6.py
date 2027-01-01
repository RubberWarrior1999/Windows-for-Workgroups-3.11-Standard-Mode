from ms5 import build as before
from newseg import *
def build(src):
 b=bytearray(before(src))
 s,shift=hdr(b,1);off=word(b,s)<<shift
 # DS:SI bitmap descriptor to SS:DI. DF=0, valid and disjoint.
 at=off+0x1fd1
 assert b[at:at+8]==bytes.fromhex('66a583c608a5a5a5')
 b[at:at+2]=b'\xa5\xa5'
 return bytes(b)
