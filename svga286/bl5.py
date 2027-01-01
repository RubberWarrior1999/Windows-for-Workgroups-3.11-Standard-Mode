"""Experimental. For isolated, single-CPU 286, IOPL 3, TF clear and valid writable 4-byte DGROUP slot."""
from stage4 import fourth
import struct
def build(src):
 b=bytearray(fourth(src))
 w=lambda i:struct.unpack_from('<H',b,i)[0]
 h=struct.unpack_from('<I',b,60)[0]
 s=h+w(h+34)+8;off=w(s)<<w(h+50);n=w(s+2)
 assert off==0x1f60 and n==w(s+6)==33124
 a=off+n;end=a+2+w(a)*8
 def jmp(at,target):return b'\xe9'+struct.pack('<H',(target-at-3)&65535)
 x=bytes.fromhex
 at=off+0x2272
 assert b[at:at+13]==x('6633c026c536b8172666a3b817')
 code=x('33c0 26c536b817')+jmp(0x2279,n)+x('909090')
 # Only the two stores are protected from maskable IRQs. Preserve all flags.
 ext=x('9c fa 26a3b817 26a3ba17 9d')+jmp(n+11,0x227f)
 assert len(code)==13 and len(ext)==14
 assert end+len(ext)<=0xa1c0 and not any(b[end:end+len(ext)])
 b[at:at+13]=code
 b[a+len(ext):end+len(ext)]=b[a:end]
 b[a:a+len(ext)]=ext
 for i in (2,6):struct.pack_into('<H',b,s+i,n+len(ext))
 return bytes(b)
