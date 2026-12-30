"""Candidate for the specific English Win16 build. Never overwrites the source."""
from ne_image import NE
from hashlib import sha256
from pathlib import Path
import struct
if not __debug__:raise RuntimeError("Checks must be enabled")
S,M,R,D='SCHDPLUS.EXE','MSSCHED.DLL','MSREMIND.EXE','DEMILAYR.DLL'
PINS={S:'1db1054c843e71ba14f2ee1586a9767324265cf22d3101ad72f369265ea02987',
M:'643c5a52d4780ff7151ae165334d825b2b8cebcab04b4ec00fa3127c6ec41327',
R:'1c69599a08bbf60bb1d569ab203ec493182c9a00ae5394906b227268f3225056',
D:'6034e2c11512d698ce6671982a88b416be00d45b5031ba6387f630b6f4b7903b'}
def patch(original):
 images={};work={};edits=[]
 for name,pin in PINS.items():
  assert sha256(original[name]).hexdigest()==pin,name
  images[name]=NE(original[name]);work[name]=bytearray(original[name])
 def put(name,pos,old,new):
  b=work[name];assert len(old)==len(new) and b[pos:pos+len(old)]==old,(name,hex(pos),old.hex(),b[pos:pos+len(old)].hex())
  assert any(s['offset'] and not s['flags']&1 and s['offset']<=pos and pos+len(old)<=s['offset']+s['size'] for s in images[name].segments)
  b[pos:pos+len(old)]=new;edits.append((name,hex(pos),old.hex(),new.hex()))
 def code(name,k,addr,old,new):
  put(name,images[name].segments[k-1]['offset']+addr,bytes.fromhex(old),bytes.fromhex(new))
 def word(name,pos,a,b):put(name,pos,struct.pack('<H',a),struct.pack('<H',b))
 years={1920:1980,2019:2099,2020:2100,2021:2101}
 for line in Path(__file__).with_name('date-constants.txt').read_text().splitlines():
  t=line.split()
  if len(t)<6 or t[5] not in ('add','cmp','mov'):continue
  name=t[0];k=int(t[1][3:]);a=int(t[2],16);off=int(t[3][4:],16);op=bytes.fromhex(t[4])
  if name==M and (k,a) in {(16,0xa08),(67,0xe70),(67,0xe83)}:continue
  v=int.from_bytes(op[-2:],'little')
  if v in years:
   assert original[name][off:off+len(op)]==op
   word(name,off+len(op)-2,v,years[v])
 for v,addresses in [(1920,'c1d7 c773 24c3d 24dfa 24f03 2506d 2520f 264cb 26aad 26b6b 26c84 42ed0 44728 45920 459ba 5ce9b 65afc'),
 (2019,'c1da c77a 24c44 24e04 24f0b 25074 25217 264d2 26ab5 26b72 26c8b 2770b 278e1 28836 30aa4 30bd3 30bdb 32098 327cb 349e3 355f7 42eed 44751 45927 459c1 49a10 49aad 5ceb5 65b04')]:
  for x in addresses.split():word(S,int(x,16),v,years[v])
 word(D,0x8dd1,2079,2100)
 code(M,13,0x208,'3d6400','3d7800')
 code(S,9,0x18a3,'26804f1602','26806716fd')
 # Year combo uses a one-based exclusive end.
 code(S,16,0xccb,'056500','057900')
 # Reserve the weekday initial in the English M/d/yyyy spinner.
 # Keep the 7 weekday calls for keyboard lookup. Replace their old width
 # loop by a fixed column. Normal control flow skips the new near helper.
 code(S,9,0x1bc1,'0bfe7405b80100eb022bc0','26c687b30000b801009090')
 code(S,9,0x2046,'eb89c45e082683bfb600007406268387b60004','ebabc45e0826c787b6001000'+'90'*7)
 # Only widen field 3 of the date control. bx = object+9c, b0 = digit width.
 code(S,9,0xf30,'c1e605','e88f10')
 helper='83fe03751026837f1a107509268b4714d1e00146fac1e605c3'
 code(S,9,0x1fc2,'8ad82affd1e3c476fa268b000146fec45ee6ff46e6268a078846e40ac075e1c45e088b46fe263987b6007d05268987b600',helper+'90'*(49-len(helper)//2))
 # Route four-digit entry through the former two-digit pivot blocks.
 # Prefixes live in the unused pivot word, never in the committed date.
 def jump(at,to):return 'e9'+struct.pack('<h',to-at-3).hex()
 def pad(x,n):
  assert len(x)<=2*n
  return x+'90'*(n-len(x)//2)
 route='26817f0cbc077503'+jump(0x1fe3,0x99)+'26f6471640'+jump(0x1feb,0x582)
 code(S,9,0x1fdb,'90'*24,pad(route,24))
 code(S,9,0x57d,'26f6471640',jump(0x57d,0x1fdb)+'9090')
 prefix='26f64716407507266b4f180a03c126806716bf'+jump(0xac,0xff)
 code(S,9,0x97,'74168b46062689471a8b460826894718294606c746080000','eb16'+prefix)
 partial='3de803730726894718'+jump(0x108,0x56a)+'26c747180000'+jump(0x111,0x270)
 code(S,9,0xfd,'7416816e066c07837e06647c5c8b46062d6400894606eb51','eb16'+pad(partial,22))
 finish='3d33087603'+jump(0x275,0x563)+'8946fc'+jump(0x27b,0x59b)
 code(S,9,0x26e,'7414056c078946fe263b47187d2e0564008946feeb26','eb14'+pad(finish,20))
 # A later month may precede an earlier one across 2047/2048.
 # Continue the normal bounded iterator on an out-of-range future key.
 # Both loops still test their original end/error status at the tail.
 for a in (0x95d,0xaa8):code(M,61,a,'757b','eb7b')
 # Rebase the seven-bit year before setting month and day in the same word.
 for k,a,d in [(51,0x23e,'86fd'),(51,0x3a0,'8cfd'),(53,0x339,'f6fe'),(53,0xa73,'fcfe')]:
  code(M,k,a,'3286'+d+'257f003186'+d,'2c3c257f008986'+d+'9090')
 code(M,27,0x13c2,'26321783e27f263117','80ea3c83e27f268917')
 code(M,54,0x4c1,'c476ea268a148e46e826321783e27fc45eea263117','268a1780ea3c83e27fc476ea8bde26891790909090')
 for name,old in images.items():
  new=NE(work[name]);assert old.segments==new.segments and old.resources==new.resources
  for s in old.segments:
   k=s['index'];assert old.relocation_bytes(k)==new.relocation_bytes(k)
  for r in old.resources:
   a=r['offset'];z=a+r['size'];assert old.data[a:z]==new.data[a:z]
 return {n:bytes(b) for n,b in work.items()},edits
