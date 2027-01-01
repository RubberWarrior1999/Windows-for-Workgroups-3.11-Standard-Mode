from bl5 import build as prev
import struct
def build(src):
 b=bytearray(prev(src));x=bytes.fromhex
 w=lambda i:struct.unpack_from('<H',b,i)[0]
 h=struct.unpack_from('<I',b,60)[0];s=h+w(h+34)+8
 off=0x1f60;n=w(s+2);a=off+n;end=a+2+w(a)*8
 def jump(at,target):return b'\xe9'+struct.pack('<H',(target-at-3)&65535)
 for addr in (0xd72,0xdc3,0xdca,0xde4,0xdea):
  i=off+addr
  assert b[i]==15 and b[i+1]in(0x84,0x85,0x8c)and w(i+2)<126
  b[i:i+4]=bytes([b[i+1]-16,w(i+2)+2,144,144])
 assert b[off+0xdab:off+0xdaf]==x('0f85af00')
 b[off+0xdab:off+0xdaf]=jump(0xdab,n)+x('90')
 ext=x('7403')+jump(n+2,0xe5e)+jump(n+5,0xdaf)
 assert end+8<=0xa1c0 and not any(b[end:end+8])
 b[a+8:end+8]=b[a:end];b[a:a+8]=ext
 for pos in (2,6):struct.pack_into('<H',b,s+pos,n+8)
 # DX:AX is the full unsigned product. With SP=BP-12 save both words,
 # then subtract the product and 5000h from [bp-6]:0 with both borrows.
 i=off+0xe39
 old=x('66c1e2108bd0668bda8b46fa66c1e010662bc3662d0050000066536650')
 alt=x('52 50 ff76fa 8bd8 f7d8 1956ee 2d0050 835eee00 8bd3 50')
 assert len(old)==0xe56-0xe39 and b[i:i+len(old)]==old
 b[i:i+len(old)]=alt.ljust(len(old),b'\x90')
 return bytes(b)
