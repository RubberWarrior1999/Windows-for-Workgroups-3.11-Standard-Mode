"""Generate independent, fingerprinted lab variants only. Never patch in place."""
from pathlib import Path
import hashlib,struct,sys,json
def sha(b):return hashlib.sha256(b).hexdigest()
sources={'ms1':'86f6ab101d879806c62f4e9b172bffb7caa8796be7e04773fa2a0932dc343d0d',
 'cl1':'5c5c81bcbca8c80eaef79044d5b230e911d833a4fc0597c61c9934f4eb6abeb5',
 'bl1':'f676a7736f0d224f5147adb15c51c8a11f26f456a600db9c9acf22440c6daada'}
def apply(name,data):
 if sha(data)!=sources[name]:raise ValueError('original incompatible')
 b=bytearray(data)
 h=int.from_bytes(b[60:64],'little')
 u=lambda p:struct.unpack_from('<H',b,p)[0]
 st=h+u(h+34);shift=u(h+50)
 def seg(i):return u(st+8*(i-1))<<shift
 def change(i,p,old,new):
  start=seg(i)+p;orig=bytes.fromhex(old);alt=bytes.fromhex(new)
  if b[start:start+len(orig)]!=orig or len(orig)!=len(alt):raise ValueError(hex(start))
  b[start:start+len(orig)]=alt
 if name=='ms1':
  # INQUIRE: valid non-overlapping 4-byte output, Win16 DF=0.
  change(4,0x2f7,'66a5','a5a5')
 if name=='cl1':
  # Keep PUSH/POP AX, 8 paths through the unrolled vertical fill.
  change(2,0xe52,'66c1c010','90909090')
  for row in range(8):
   change(2,0xe85+28*row,'d1e9f366ab13c9f3ab','f3abeb059090909090')
 if name=='bl1':
  # Expand NE segment inside verified file alignment padding only.
  base=seg(1);n=u(st+2);a=base+n;end=a+2+8*u(a)
  if u(st+6)!=n or n!=4072 or seg(2)<end+8 or any(b[end:end+8]):raise ValueError('NE layout')
  def near(at,dest):return b'\xe9'+struct.pack('<h',dest-at-3)
  change(1,0x75c,'0f85c200',(near(0x75c,n)+b'\x90').hex())
  b[a+8:end+8]=b[a:end]
  b[a:a+8]=b'\x74\x03'+near(n+2,0x822)+near(n+5,0x760)
  for p in (st+2,st+6):struct.pack_into('<H',b,p,n+8)
 if len(b)!=len(data):raise ValueError('tamano')
 return bytes(b)
if __name__=='__main__':
 name,src,dst=sys.argv[1:]
 val=apply(name,Path(src).read_bytes())
 with Path(dst).open('xb') as f:f.write(val)
 print(sha(val))
