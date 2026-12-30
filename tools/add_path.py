"""Add a private file/directory without relocating existing occupied clusters."""
import math,struct
from fat16 import read,short
def add_path(image,path,data):
 before=read(image);assert path not in before and data
 out=bytearray(image);v=struct.unpack_from('<I',image,454)[0]*512
 sec,spc,res,nf,rn,total,media,fn=struct.unpack_from('<HBHBHHBH',image,v+11);assert sec==512 and nf==2
 fs=v+res*sec;fat=bytearray(image[fs:fs+fn*sec]);assert fat==image[fs+fn*sec:fs+2*fn*sec]
 rs=v+(res+nf*fn)*sec;ds=rs+math.ceil(rn*32/sec)*sec;cs=spc*sec;maxc=(v+total*sec-ds)//cs+2
 def chain(c):
  a=[]
  while 2<=c<0xfff8:assert c not in a;a.append(c);c=struct.unpack_from('<H',fat,c*2)[0]
  return a
 def alloc(n):
  a=[c for c in range(2,maxc) if not struct.unpack_from('<H',fat,c*2)[0]][:n];assert len(a)==n
  for i,c in enumerate(a):struct.pack_into('<H',fat,c*2,a[i+1] if i+1<n else 0xffff);out[ds+(c-2)*cs:ds+(c-1)*cs]=b'\0'*cs
  return a
 def entry(name,c,size,attr):
  b=bytearray(32);b[:11]=short(name);b[11]=attr;struct.pack_into('<HI',b,26,c,size);return b
 current=0;directory_entry=None
 for i,name in enumerate(path.split('/')):
  clusters=chain(current);entries=[rs+j*32 for j in range(rn)] if not current else [ds+(c-2)*cs+j for c in clusters for j in range(0,cs,32)]
  found=[at for at in entries if out[at] not in (0,0xe5) and out[at:at+11]==short(name)]
  if found:
   assert i<len(path.split('/'))-1 and out[found[0]+11]&0x10
   directory_entry=found[0];current=struct.unpack_from('<H',out,directory_entry+26)[0];continue
  slots=[at for at in entries if out[at] in (0,0xe5)]
  if not slots:
   assert current;extra=alloc(1)[0];struct.pack_into('<H',fat,clusters[-1]*2,extra);slots=[ds+(extra-2)*cs]
  at=slots[0]
  if i<len(path.split('/'))-1:
   new=alloc(1)[0];out[at:at+32]=entry(name,new,0,0x10);d=ds+(new-2)*cs
   a=bytearray(32);a[:11]=b'.          ';a[11]=0x10;struct.pack_into('<H',a,26,new);out[d:d+32]=a
   a[:11]=b'..         ';struct.pack_into('<H',a,26,current);out[d+32:d+64]=a
   current=new;directory_entry=at
  else:
   a=alloc(math.ceil(len(data)/cs));out[at:at+32]=entry(name,a[0],len(data),0x20)
   for j,c in enumerate(a):out[ds+(c-2)*cs:ds+(c-1)*cs]=data[j*cs:(j+1)*cs].ljust(cs,b'\0')
 for j in range(nf):out[fs+j*fn*sec:fs+(j+1)*fn*sec]=fat
 assert out[:v+512]==image[:v+512] and read(out)==dict(before,**{path:data})
 return bytes(out)
