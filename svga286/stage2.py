from patch286 import *
def second(name,data):
 b=bytearray(apply(name+'1',data))
 h=int.from_bytes(b[60:64],'little')
 u=lambda p:struct.unpack_from('<H',b,p)[0]
 st=h+u(h+34);shift=u(h+50)
 def seg(i):return u(st+8*(i-1))<<shift
 def patch(i,at,old,new):
  a=seg(i)+at
  assert b[a:a+len(old)]==old and len(new)<=len(old)
  b[a:a+len(old)]=new.ljust(len(old),b'\x90')
 def near(at,dest):return b'\xe9'+struct.pack('<h',dest-at-3)
 x=bytes.fromhex
 if name=='ms':
  s=st+16;assert u(s+2)==u(s+6)==2327
  n=u(s+2);a=seg(3)+n;end=a+2+8*u(a)
  w=x('26 89 16 0200 26 a3 0400 26 89 16 0600')+near(n+14,0x50e)
  p=x('b82143 ba6587 26a30000')
  patch(3,0x4fe,x('66b8214365876626a300006626a30400'),p+near(0x4fe+len(p),n))
  # ZF of the two dword comparisons controls AL. Caller tests AL again.
  ck=x('baff00 32c0 2639160000 750e 26833e0200ff 7506')
  assert 0x54b+len(ck)==0x55f
  patch(3,0x54b,x('66baff00ffff32c0662639160000750a6626391604007502fec0'),ck+near(0x55f,n+len(w)))
  ext=w+x('2639160400 750a 26833e0600ff 7502 fec0 c3')
  assert len(ext)==35 and not any(b[end:end+len(ext)]) and end+len(ext)<=seg(4)
  b[a+len(ext):end+len(ext)]=b[a:end]
  b[a:a+len(ext)]=ext
  for k in (2,6):struct.pack_into('<H',b,s+k,n+len(ext))
 elif name=='cl':
  # Forward non-overlap: AX rounded down to even, then 1 or 2 bytes.
  patch(3,0x5dc,x('8bc8c1e902f366a58bc883e10341f3a4'),x('8bc8d1e9f3a58bc883e10141f3a4'))
 elif name=='bl':
  # No 67 prefix. This REP uses DI and CX, and POP CX follows immediately.
  patch(1,0x934,x('66b900700300'),x('b90070'))
 return bytes(b)
if __name__=='__main__':
 name,src,dst=sys.argv[1:]
 out=second(name,Path(src).read_bytes())
 with Path(dst).open('xb')as f:f.write(out)
 print(sha(out))
