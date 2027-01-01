from pathlib import Path
import json,sys,hashlib,importlib
from newseg import *
P=Path(__file__).resolve().parent
x=bytes.fromhex
class Edit:
 def __init__(self,b,s):
  self.b=b;self.s=s;self.c,self.r=segment(b,s);self.changes=[]
 def put(self,a,old,new):
  c=self.c
  assert len(old)>=len(new) and c[a:a+len(old)]==old,(hex(a),old.hex(),c[a:a+len(old)].hex())
  assert not any(a<=word(self.r,i+2)<a+len(old) for i in range(0,len(self.r),8)),hex(a)
  c[a:a+len(old)]=new.ljust(len(old),b'\x90')
  self.changes.append((a,len(old)))
 def out(self,a,old,body):
  n=len(self.c)
  self.put(a,old,jump(a,n))
  self.c+=body+jump(n+len(body),a+len(old))
 def branch(self,a):
  c=self.c
  assert c[a]==15 and 128<=c[a+1]<144
  dst=(a+4+word(c,a+2))&65535
  if -128<=dst-a-2<=127:self.put(a,c[a:a+4],bytes([c[a+1]-16,(dst-a-2)&255]))
  else:self.out(a,c[a:a+4],bytes([c[a+1]-16,3])+jump(len(c)+2,a+4)+jump(len(c)+5,dst))
 def done(self):
  if len(self.c)==len(segment(self.b,self.s)[0]):
   t,k=hdr(self.b,self.s);a=word(self.b,t)<<k;b=bytearray(self.b);b[a:a+len(self.c)]=self.c;return bytes(b)
  return newseg(self.b,self.s,self.c,self.r)
