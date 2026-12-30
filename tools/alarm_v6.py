"""Chronological fixed alarm selection for English Schedule+ S99. 80286 only.
No change to NE layout, imports, offsets, segment allocation or format of calendars.
"""
from hashlib import sha256
from struct import pack
from ne_local import NE
PIN='f847484cff31fcf927842e3d4aac9af41704b2bb534bf7f0cdbf032a8a1571fb'
def fix(data):
 assert __debug__ and sha256(data).hexdigest()==PIN
 im=NE(data);start=im.segments[77]['offset'];out=bytearray(data)
 def patch(a,z,parts):
  b=bytearray()
  for item in parts:
   if isinstance(item,str):b.extend(bytes.fromhex(item))
   elif isinstance(item,int):b.extend(b'\xe9'+pack('<h',item-a-len(b)-3))
   else:
    op,dest=item;b.extend(bytes([op])+pack('<b',dest-a-len(b)-2))
  assert len(b)<=z-a,(hex(a),len(b),z-a)
  out[start+a:start+z]=b.ljust(z-a,b'\x90')
 # Two stack words are dead between recurrence scan and final merge.
 # Keep best month unsigned at BP-14h (FFFF means none), current at BP-16h.
 patch(0x290,0x293,[0x35d])
 patch(0x35d,0x368,['8946e8 c746ecffff',0x293])
 # ROL converts year | (month<<12) to (year<<4) | month.
 # Skip keys no better than the best and keep the original lower bound.
 patch(0x2cf,0x2f5,['8b8642fd c1c004 3b46ec',(0x73,0x293),'8946ea c45e0e 8cc2 09da',(0x74,0x2f5),
  '268b17 c1e204 26035702 3bc2',(0x72,0x293)])
 # Begin at the requested day only in the matching lower-bound month.
 patch(0x32f,0x353,['31c0 8b5610 0b560e',(0x74,0x353),'c45e0e 268b17 c1e204 26035702 3b56ea',(0x75,0x353),'268b4704 48'])
 patch(0x353,0x35d,['8986c2fc',0x4c7])
 # The first eligible record in a better month supersedes the prior ID.
 # On ties keep the program's exact ID comparator. Later times drain
 # this day's iterator normally so no cursor is lost on a month change.
 patch(0x40b,0x418,['8b46ea 3b46ec',(0x74,0x418),'8946ec',(0xeb,0x444)])
 patch(0x418,0x42b,['8b86d0fc 3a8670fd',(0x75,0x42b),'3aa672fd',(0x74,0x42e)])
 patch(0x42b,0x42e,[0x4a0])
 # A winner in this month ends its day loop. Resume the outer iterator.
 patch(0x4b9,0x4c3,['8b46ea 3b46ec',(0x74,0x4ce)])
 new=NE(out)
 assert im.segments==new.segments and im.resources==new.resources and len(out)==len(data)
 assert all(new.relocation_bytes(i)==im.relocation_bytes(i) for i in range(1,len(im.segments)+1))
 return bytes(out)
