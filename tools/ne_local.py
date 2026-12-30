"""Read and append to local Win16 NE code without changing existing offsets.
Only explicit code edits and file-layout metadata may differ. No new imports.
"""
import struct
U16=lambda b,o:struct.unpack_from('<H',b,o)[0]
U32=lambda b,o:struct.unpack_from('<I',b,o)[0]
class NE:
 def __init__(self,data):
  self.data=bytes(data);b=self.data;assert b[:2]==b'MZ'
  self.ne=n=U32(b,60);assert b[n:n+2]==b'NE'
  self.shift=U16(b,n+50)or 9;assert 0<self.shift<=12
  self.tab=n+U16(b,n+34);self.segments=[]
  for k in range(U16(b,n+28)):
   sector,size,flags,alloc=struct.unpack_from('<HHHH',b,self.tab+k*8)
   self.segments.append(dict(index=k+1,offset=sector<<self.shift if sector else 0,size=size or 65536,flags=flags,alloc=alloc or 65536))
  self.resources=[];at=n+U16(b,n+36);self.rshift=0
  if at<n+U16(b,n+38):
   self.rshift=U16(b,at);at+=2;assert self.rshift<=12
   while U16(b,at):
    count=U16(b,at+2);at+=8
    for _ in range(count):
     self.resources.append(dict(entry=at,offset=U16(b,at)<<self.rshift,size=U16(b,at+2)<<self.rshift));at+=12
 def segment(self,k):
  s=self.segments[k-1]
  if not s['offset']:return b'' # no on-disk bytes in a BSS segment
  return self.data[s['offset']:s['offset']+s['size']]
 def relocation_bytes(self,k):
  s=self.segments[k-1]
  if not s['flags']&0x100:return b''
  at=s['offset']+s['size'];count=U16(self.data,at)
  return self.data[at:at+2+count*8]
 def rebuild(self,replacements,append):
  b=bytearray(self.data);insert=[];unit=1<<max(self.shift,self.rshift)
  assert set(replacements)|set(append)<=set(range(1,len(self.segments)+1))
  for k,code in replacements.items():
   s=self.segments[k-1];assert s['offset']and not s['flags']&1 and len(code)==s['size']
   b[s['offset']:s['offset']+s['size']]=code
  for k,payload in append.items():
   s=self.segments[k-1];assert s['offset']and not s['flags']&1 and payload
   pad=(-len(payload))%unit;payload=payload+b'\x90'*pad
   assert s['size']+len(payload)<65536
   insert.append((s['offset']+s['size'],payload,k))
  insert.sort();assert len(set(x[0]for x in insert))==len(insert)
  def moved(pos):return pos+sum(len(payload)for at,payload,k in insert if at<=pos)
  out=bytearray();last=0
  for at,payload,k in insert:out.extend(b[last:at]);out.extend(payload);last=at
  out.extend(b[last:])
  for s in self.segments:
   pos=self.tab+8*(s['index']-1);extra=next((len(x[1])for x in insert if x[2]==s['index']),0)
   if s['offset']:struct.pack_into('<H',out,pos,moved(s['offset'])>>self.shift)
   if extra:
    struct.pack_into('<H',out,pos+2,s['size']+extra)
    if s['alloc']<s['size']+extra:struct.pack_into('<H',out,pos+6,s['size']+extra)
  for r in self.resources:
   assert moved(r['offset'])%(1<<self.rshift)==0
   struct.pack_into('<H',out,r['entry'],moved(r['offset'])>>self.rshift)
  n=self.ne;nonres=U32(b,n+44)
  if nonres:struct.pack_into('<I',out,n+44,moved(nonres))
  if b[n+55]&8:
   at,length=U16(b,n+56)<<self.shift,U16(b,n+58)<<self.shift
   if length:struct.pack_into('<HH',out,n+56,moved(at)>>self.shift,(moved(at+length)-moved(at))>>self.shift)
  struct.pack_into('<I',out,n+8,0) # no stale optional NE checksum
  new=NE(out)
  for s in self.segments:
   k=s['index'];expected=replacements.get(k,self.segment(k))
   assert new.segment(k).startswith(expected)
   assert new.relocation_bytes(k)==self.relocation_bytes(k)
  for old,newres in zip(self.resources,new.resources):
   assert self.data[old['offset']:old['offset']+old['size']]==out[newres['offset']:newres['offset']+newres['size']]
  return bytes(out)
