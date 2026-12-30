"""R5 transformations on pinned English V6 components. Use build.py."""
from pathlib import Path
import capstone, keystone, hashlib, struct
if not __debug__:
 raise RuntimeError("Run without -O")
W=Path(__file__).resolve().parent
def digest(data):
 return hashlib.sha256(data).hexdigest()
def u16(b,i):
 return struct.unpack_from('<H',b,i)[0]


def at(b,i):
 u=lambda x:struct.unpack_from('<H',b,x)[0]
 h=u(60);s=h+u(h+34)+8*(i-1)
 return u(s)<<u(h+50),u(s+2)or 65536,s

def assemble(src):
 raw=bytes(keystone.Ks(keystone.KS_ARCH_X86,keystone.KS_MODE_16).asm(src)[0])
 ins=list(capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16).disasm(raw,0))
 assert sum(x.size for x in ins)==len(raw)
 assert all(x.bytes[0] not in (0x66,0x67) and (x.bytes[0]!=15 or x.mnemonic in ('verw','lsl')) for x in ins)
 return raw

def jump(i,j):
 return b'\xe9'+struct.pack('<h',j-i-3)

def fill(data):
 assert digest(data)=='53312ed013bda513c74e33659f4ee7d1b4f2b1cf1a06aed672432a8fbc4a820a'
 b=bytearray(data)
 a,n,s=at(b,1);u=lambda x:struct.unpack_from('<H',b,x)[0]
 h=u(60);end=a+n;last=end+2+8*u(end)
 assert (a,n,last,at(b,4)[0],u(h+50))==(2112,12842,15012,15040,4)
 assert b[a+0x6a9:a+0x6ae]==bytes.fromhex('83c4208bfc')
 assert (u(h+56),u(h+58))==(130,2200)
 # Private stack already allocated. Use the native clipping, device and stack
 # checks. Restrict to ordinary one-plane DDBs and complete unpadded scan lines.
 body=assemble("""
 add sp,32
 mov di,sp
 pushf
 pusha
 cmp byte ptr [bp-7],0
 jne slow
 cmp word ptr [bp-70],0
 jne slow
 cmp word ptr [bp+32],0
 jne slow
 mov al,[bp+16]
 inc al
 cmp al,1
 ja slow
 mov dx,[bp-78]
 test dx,0xe001
 jnz slow
 shl dx,3
 cmp dx,[bp+20]
 jne slow
 cmp dx,[bp-82]
 jne slow
 mov ax,[bp+18]
 mov cx,ax
 add cx,[bp+30]
 jc slow
 cmp cx,[bp-80]
 ja slow
 mul word ptr [bp-78]
 jc slow
 mov cx,ax
 add ax,[bp-76]
 jc slow
 dec ax
 verw word ptr [bp-74]
 jnz slow
 lsl dx, word ptr [bp-74]
 jnz slow
 cmp ax,dx
 ja slow
 shr cx,1
 les di,[bp-76]
 mov ax,[bp+16]
 cbw
 cld
 rep stosw
 popa
 popf
 nop
 nop
 nop
 slow:
 popa
 popf
 """)
 code=body[:-5]+jump(n+len(body)-5,0x6e3)+body[-2:]+jump(n+len(body),0x6ae)
 assert body[-5:-2]==b'\x90'*3 and len(code)<=124,len(code)
 # Move segment 1 back four paragraphs. Segment 4 has room to move forward
 # two paragraphs. The end of the preload range remains unchanged.
 new=a-64
 assert struct.unpack_from('<I',b,h+44)[0]+u(h+32)<=new
 assert not any(b[new:a]+b[last:15040]+b[16438:16480])
 a4,n4,s4=at(b,4);assert a4+n4+2+8*u(a4+n4)==16438
 b[a4:16480]=bytes(32)+data[a4:16438]+bytes(10)
 struct.pack_into('<H',b,s4,(a4+32)//16)
 b[a+0x6a9:a+0x6ae]=jump(0x6a9,n)+b'\x90\x90'
 b[new:a4+32]=b[a:end]+code+b[end:last]+bytes(a4+32-new-(last-a)-len(code))
 struct.pack_into('<H',b,s,new//16)
 for x in [s+2,s+6]:struct.pack_into('<H',b,x,n+len(code))
 struct.pack_into('<HH',b,h+56,128,2202)
 assert len(b)==len(data) and b[16480:]==data[16480:]
 assert b[new+n+len(code):new+n+len(code)+last-end]==data[end:last]
 assert b[a4+32:16470]==data[a4:16438]
 return bytes(b)

def split(raw):
 start=raw.rfind(b'BM')
 assert start==15120 and len(raw)==50904
 assert struct.unpack_from('<IIIHHI',raw,start+14)==(40,355,425,1,4,2)
 return start,raw[start+118:]

def decode(data):
 pos=0;line=bytearray();rows=[];nr=na=0
 while pos<len(data):
  n,k=data[pos:pos+2];pos+=2
  if n:
   nr+=1;line.extend((bytes((k>>4,k&15))*((n+1)//2))[:n])
  elif k>=3:
   na+=1
   for j in range(k):
    b=data[pos+j//2];line.append((b&15) if j%2 else b>>4)
   pos+=2*((k+3)//4)
  else:
   assert k==int(len(rows)==424) and len(line)==360
   rows.append(bytes(line));line.clear()
   if k:break
 assert len(rows)==425 and pos==len(data)
 return rows,dict(commands=na+nr,encoded=nr,absolute=na,length=pos)

def packed(x):
 out=bytearray()
 # Each line is 45 bytes. Encode runs with the high bit and literals without it.
 data=bytearray()
 def flush():
  if data:out.append(len(data));out.extend(data);data.clear()
 i=0
 while i<len(x):
  j=i+1
  while j<len(x)and x[j]==x[i]:j+=1
  if j-i>=4:
   flush();out.extend([128+j-i,x[i]])
  else:data.extend(x[i:j])
  i=j
 flush()
 return out

def raster(w):
 rows,info=decode(split(w)[1])
 assert len(rows)==425 and digest(b''.join(rows))=='97993a3874220557640b8761692916faebe477a2cef76e66066395706863fbbc'
 z=bytearray()
 for plane in range(4):
  for pixels in rows:
   x=bytes(sum(((k>>plane)&1)<<(7-i) for i,k in enumerate(pixels[j:j+8]))for j in range(0,360,8))
   z.extend(packed(x));z.append(0)
 return bytes(z),rows

def make(w):
 assert digest(w)=='24116bf9e6e79e1dbee0473ffef8c6960ebd84244ab89da7963a436fd199d7a3'
 z,rows=raster(w)
 # CS begins at byte 3610h of the COM. Preserve the complete header and DAC table.
 code=assemble((W/'draw.asm').read_text())
 assert len(code)<=0x38bf-0x382e and w[0x382b:0x382e]==bytes.fromhex('c47eee')
 out=w[:0x382e]+code+bytes([0x90])*(0x38bf-0x382e-len(code))+w[0x38bf:0x3b86]+z
 assert len(out)<=len(w)and len(out)<65280
 return out,dict(code=len(code),planar_stream=len(z),length=len(out),previous=len(w),image=digest(b''.join(rows)),input=digest(w),output=digest(out))

def reserve(original,kernel):
 assert __debug__ and digest(original)=='928b30373155e71219715cb961952b9ec4e158ec88a74a57b6280ffa550b37b5'
 b=bytearray(original)
 u=lambda at:struct.unpack_from('<H',b,at)[0]
 h=u(60);s=h+u(h+34)+8;a=u(s)<<u(h+50);length=u(s+2);end=a+length
 last=end+2+8*u(end)
 assert (h,a,length,u(s+4),u(s+6),u(end),u(h+16))==(1024,40096,5418,0x1d50,5418,41,10000)
 assert u(h+22)==2 and u(h+20)==115 and b[last:last+44]==bytes(44)
 assert b[a+0x96:a+0x99]==bytes.fromhex('e8c603') and b[a+0xae:a+0xb1]==bytes.fromhex('a3db02')
 assert u(a+0xa6)==65535 and b[a+0xa0:a+0xa6]==bytes.fromhex('6a426800019a')
 imp=h+u(h+42)+u(h+u(h+40))
 assert b[imp:imp+7]==b'\x06KERNEL'
 # KERNEL.310 is LocalHandleDelta. Use the original kernel entry for both calls.
 assert digest(kernel)=='09a8119b4140b9350c7d79bdd6b3ba7434f3f523dfb3d7d11b2a0a78fce163dd'
 # Save state around the Win16 call, then perform the original action.
 # Existing NE import fixups are unchanged. New sites form a single chain.
 first=bytes.fromhex('9c6068a0019affff0000619de9')+struct.pack('<h',0x45f-(length+15))
 second=bytes.fromhex('a3db029c606a209a')+struct.pack('<H',length+6)+bytes.fromhex('0000619dc3')
 assert len(first)==len(second)==15
 code=first+second
 assert len(code)+8<=44
 relocs=original[end+2:last]
 relocation=struct.pack('<BBHHH',3,1,length+15+8,1,310)
 assert length+len(code)<65536
 for p in [s+2,s+6]:struct.pack_into('<H',b,p,length+len(code))
 struct.pack_into('<H',b,h+16,19312)
 for ip,dest in [(0x96,length),(0xae,length+len(first))]:
  b[a+ip:a+ip+3]=b'\xe8'+struct.pack('<h',dest-ip-3)
 b[end:last+len(code)+8]=code+struct.pack('<H',42)+relocs+relocation
 assert b[last+38:]==original[last+38:] and len(b)==len(original)
 assert u(end+6)==65535 and u(end+23)==length+6
 cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16)
 ins=[(x.mnemonic,x.op_str)for x in cs.disasm(code,length)]
 assert len(ins)==15 and ins[6]==('jmp','0x45f')and ins[-1][0]=='ret'
 return bytes(b)

def hysteresis(g,minimum):
 # Only three shrink paths. Preserve existing growth and all logical region lengths.
 assert minimum in (96,104,112)
 u=lambda x:struct.unpack_from('<H',g,x)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<u(h+50);length=u(s+2);end=a+length;last=end+2+u(end)*8
 assert (a,length,u(s+6),u(end))==(7712,31774,31774,71) and g[last:last+40]==bytes(40)
 def jmp(src,dst):return b'\xe9'+struct.pack('<h',dst-src-3)
 def change(off,b,z):
  b=bytes.fromhex(b);assert len(z)==len(b)and g[a+off:a+off+len(b)]==b
  g[a+off:a+off+len(b)]=z
 # At 5798h, CX holds the excess over the logical result length in AX.
 # Keep all logical data. The new request cannot exceed the prior capacity on this branch.
 code=bytes.fromhex('83f8')+bytes([minimum])+bytes.fromhex('7303b8')+bytes([minimum,0])+bytes.fromhex('8b7e0c')
 code+=jmp(length+len(code),0x57a0)
 change(0x5798,'83f948',bytes([0x83,0xf9,minimum]))
 change(0x579d,'8b7e0c',jmp(0x579d,length))
 # Empty and copied regions likewise keep slack only when the allocator would otherwise shrink them.
 change(0x589d,'83f96c',bytes([0x83,0xf9,minimum+12]))
 change(0x58a5,'6a24',bytes([0x6a,minimum]))
 change(0x58d8,'3d4800',bytes([0x3d,minimum,0]))
 change(0x58dd,'83f924',bytes([0x83,0xf9,minimum]))
 change(0x58e2,'b92400',bytes([0xb9,minimum,0]))
 g[end:last+len(code)]=code+g[end:last]
 for offset in [s+2,s+6]:struct.pack_into('<H',g,offset,length+len(code))
 return g

def restore(buf):
 g=bytearray(buf)
 u=lambda x:struct.unpack_from('<H',g,x)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<u(h+50);length=u(s+2);end=a+length;last=end+2+u(end)*8
 assert a==7712 and u(s+6)==length and u(end)==71 and u(h+50)==4 and length in [31774,31788,31812]
 assert struct.unpack_from('<I',g,h+44)[0]+u(h+32)<=a-64
 limit=u(s+8)<<4
 assert g[a-64:a]==bytes(64)and not any(g[last:limit])
 def branch(src,dst,op=0xe9):return bytes([op])+struct.pack('<h',dst-src-3)
 # BX already addresses the current region, CX is the saved handle. Require the current
 # selection to be the only lock and saved to have none. The GDI region helper never
 # reallocates for 0..71 bytes of slack. The comparison also rejects unsigned underflow.
 assert g[a+0x7eb:a+0x7f1]==bytes.fromhex('8b1d533b5c1e')
 assert g[a+0x58ce:a+0x58dd]==bytes.fromhex('8b4c0a8b45fc2bc72bc13d48007224') or g[a+0x58ce:a+0x58dd]==bytes.fromhex('8b4c0a8b45fc2bc72bc13d68007224')
 c=assemble("""mov dx,ds
 mov ax,es
 cmp ax,dx
 jne slow
 mov dx,[bx-4]
 sub dx,bx
 mov bx,cx
 cmp byte ptr [bx+3],0
 jne slow
 mov bx,[bx]
 sub dx,[bx+10]
 cmp dx,72
 jae slow
 mov bx,[di]
 cmp bx,[si+30]
 jne slow
 cmp byte ptr [bx+3],1
 jne slow
 push cx
 push bx
 push cx
 jmp copy
 slow:
 mov bx,[di]
 push bx
 nop
 nop
 nop
 copy:
 """)
 assert c[-6:]==bytes.fromhex('8b1d53909090')
 c=c[:-3]+branch(length+len(c)-3,0x7ee)
 c+=branch(length+len(c),0x58b3,0xe8)
 c+=branch(length+len(c),0x803)
 assert len(c)<=limit-last+64,(len(c),limit-last)
 g[a+0x7eb:a+0x7ee]=branch(0x7eb,length)
 new=a-64
 orig=bytes(g)
 g[new:limit]=orig[a:end]+c+orig[end:last]+bytes(limit-last+64-len(c))
 struct.pack_into('<H',g,s,new>>4)
 for i in (s+2,s+6):struct.pack_into('<H',g,i,length+len(c))
 assert len(g)==len(buf) and g[limit:]==buf[limit:] and g[new+length+len(c):new+length+len(c)+last-end]==buf[end:last]
 assert (u(h+56),u(h+58))==(480,7416)
 assert new<16*u(h+56)
 limit=16*(u(h+56)+u(h+58))
 struct.pack_into('<HH',g,h+56,new>>4,(limit-new)>>4)
 assert 16*(u(h+56)+u(h+58))==limit
 return bytes(g)

def vacant(buf):
 g=bytearray(buf)
 u=lambda x:struct.unpack_from('<H',g,x)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<u(h+50);length=u(s+2);end=a+length;last=end+2+u(end)*8
 limit=u(s+8)<<4
 assert (a,u(end),u(h+50))==(7648,71,4)and u(s+6)==length
 assert g[a+0x5930:a+0x5940]==bytes.fromhex('bf1800ad3b44027d07ad3b4402bf2400')
 assert g[a+0x595a:a+0x595f]==bytes.fromhex('6a026a249a')
 def jump(src,dst):return b'\xe9'+struct.pack('<h',dst-src-3)
 # Reserve for empty or wide regions, leave small nonempty rectangles at 36.
 # Preserve flags and DS. BX and AX are volatile at the immediately following
 # KERNEL LocalAlloc. AX holds the capacity, DI still holds the logical size.
 c=bytes.fromhex('9c1ec55e048b47042b071f4883f83fb868007302b0249d6a02')
 c+=jump(length+len(c),0x595d)
 assert len(c)<=limit-last and not any(g[last:limit])
 g[a+0x595a:a+0x595e]=jump(0x595a,length)+b'\x50'
 g[end:last+len(c)]=c+g[end:last]
 for i in (s+2,s+6):struct.pack_into('<H',g,i,length+len(c))
 assert len(buf)==len(g)
 return bytes(g)

def heap(data,mode='P'):
 assert digest(data)=='bb0d4a021f652ac0482e7888a1633b96f0aab0ee803cc258b1f234ac08462c47'
 b=bytearray(data);h=struct.unpack_from('<H',b,60)[0];a,n,s=at(b,1)
 u=lambda x:struct.unpack_from('<H',b,x)[0]
 assert b[a+0x1fec:a+0x1ff1].hex()=='3d00307615'
 assert u(h+16)==21600 and u(h+50)==4
 # A successful return to the region workspace's normal size may leave
 # space stranded above the last live object. Invoke KERNEL's normal
 # no-target compaction at that boundary. Never call on a failed shrink.
 gate,handles={'P':(4096,391),'K':(4096,394),'L':(4096,392)}[mode]
 assert b[a+0x57fd:a+0x5805]==bytes.fromhex('9aa5570000585f5e')
 assert u(a+0x58aa)==0x57fe
 assert b[a+n+2+8*8:a+n+2+8*9]==bytes.fromhex('0301f25d01000600')
 c=bytes.fromhex('9aa5570000e30d9c60066a009affff000007619de9')
 c+=struct.pack('<h',0x5802-n-len(c)-2)
 assert len(c)==23 and c[20]==0xe9
 end=a+n;last=end+2+8*u(end)
 assert (a,n,last)==(7648,31877,40095)
 for i in [4,3,2]:
  start,size,head=at(data,i);p=start+size;finish=p+2+8*u(p)
  limit=at(data,(i+1 if i!=4 else 11))[0]
  assert not any(data[finish:limit]) and finish+32<=(limit+32 if i!=4 else limit)
  b[start+32:finish+32]=data[start:finish]
  struct.pack_into('<H',b,head,(start+32)//16)
  b[start:start+32]=bytes(32)
 assert data[end+2+27*8:end+2+28*8]==bytes.fromhex('0301e81f0100a100')
 rel=struct.pack('<BBHHH',3,1,n+13,1,13)
 b[end:last+len(c)+8]=c+struct.pack('<H',u(end)+1)+data[end+2:last]+rel
 struct.pack_into('<HHHH',b,s,a//16,n+len(c),u(s+4),n+len(c))
 struct.pack_into('<H',b,a+0x1fed,gate)
 b[a+0x57fd:a+0x5802]=bytes([233])+struct.pack('<h',n-0x5800)+bytes([144,144])
 struct.pack_into('<H',b,a+0x58aa,n+1)
 struct.pack_into('<H',b,h+16,21440)
 for i in [2,3,4]:
  t,l,head=at(data,i);z=t+l+2+8*struct.unpack_from('<H',data,t+l)[0]
  assert b[t+32:z+32]==data[t:z]
 assert len(data)==len(b) and b[61504:]==data[61504:]
 a2=at(b,2)[0]
 assert u(a2+5421)==416
 struct.pack_into('<H',b,a2+5421,handles)
 return bytes(b)


def gdi(original,kernel):
 g=bytearray(reserve(original,kernel))
 struct.pack_into('<H',g,u16(g,60)+16,21600)
 g=bytearray(vacant(restore(hysteresis(g,104))))
 assert digest(g)=='45265a17a4d472d6690a4e749b852184fe41ed39b33c3efc8076730a53f4f9c6',digest(g)
 g[at(g,1)[0]+0x1fee]=0x30
 return heap(bytes(g),'P')

def finish_empty(original):
 assert __debug__ and digest(original)=='1003f14e6e693de7be6dd197b4bde25b7ad8658ed609a061e32fd8e3ae7a96ce'
 b=bytearray(original)
 u=lambda off:struct.unpack_from('<H',b,off)[0]
 h=u(60);s=h+u(h+34)+13*8
 start=u(s)<<u(h+50);length=u(s+2);end=start+length
 nextseg=u(s+8)<<u(h+50)
 assert (length,u(s+6),u(s+4),u(end),u(h+16))==(4398,4398,0x1d50,14,5500)
 last=end+2+8*u(end)
 assert b[last:nextseg]==bytes(32)
 x=b[start:end]
 assert x[0x573:0x586]==bytes.fromhex('833e74010075106a406a049affff0000a37401')
 assert x[0x5a9:0x5b1]==bytes.fromhex('0bc075090bf67544')
 assert x[0x5dd:0x5f5]==bytes.fromhex('833e760100754aff3674019affff0000c70674010000eb39')
 assert x[0x54d:0x552]==bytes.fromhex('c746fc0000')
 assert x[0x62e:0x637]==bytes.fromhex('837efc007503e97aff')
 # Only a miss with SI=0 reaches the new count test. Nonzero SI keeps the normal insertion path.
 # Slot count zero uses USER's existing LocalFree and clearing code. No new imported call or stack words.
 def jump(at,target):return b'\xe9'+struct.pack('<h',target-(at+3))
 code=bytes.fromhex('0bf67403')+jump(length+4,0x5f5)+bytes.fromhex('833e7601007503')+jump(length+14,0x5e4)+jump(length+17,0x5b1)
 assert len(code)==20
 b[start+0x5ad:start+0x5b1]=jump(0x5ad,length)+b'\x90'
 b[end:last+len(code)]=code+original[end:last]
 for off in [s+2,s+6]:struct.pack_into('<H',b,off,length+len(code))
 assert b[nextseg:]==original[nextseg:]and len(b)==len(original)
 cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16)
 ins=list(cs.disasm(code,length))
 assert [i.mnemonic for i in ins]==['or','je','jmp','cmp','jne','jmp','jmp']
 assert [int(i.op_str,16) for i in ins if i.mnemonic.startswith('j')]==[length+7,0x5f5,length+17,0x5e4,0x5b1]
 return bytes(b)

def prefer_low(buf):
 b=bytearray(buf)
 u=lambda i:struct.unpack_from('<H',b,i)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<u(h+50);sz=u(s+2);end=a+sz;last=end+2+u(end)*8
 assert (a,sz,u(s+6),u(h+50))==(11072,47662,47662,4)
 assert struct.unpack_from('<I',b,h+44)[0]+u(h+32)<=a-16
 assert b[a-16:a]==bytes(16)and b[last:last+24]==bytes(24)
 assert b[a+0x64df:a+0x64ee]==bytes.fromhex('833ef400007506893ef400eb06579a')
 # The old branch to LocalFree already means USER has one idle window list.
 # With equal usable extents leave the lower block cached. Never touch the active chain.
 def jump(off,dst):return b'\xe9'+struct.pack('<h',dst-off-3)
 c=assemble("""mov bx,word ptr [0xf4]
 cmp di,bx
 jae done
 mov ax,word ptr [bx+2]
 sub ax,bx
 add ax,di
 cmp ax,word ptr [di+2]
 jne done
 xchg word ptr [0xf4],di
 done:
 """)
 c+=jump(sz+len(c),0x64ec)
 assert len(c)<=40
 # Place the empty-cache update inline and branch to the comparison only for a non-empty cache.
 # 64df: compare; if nonempty jump to the new path; if empty take the original assignment.
 # Relocate the original comparison in front of the comparison block.
 original=bytes(b[a+0x64df:a+0x64e4])
 c=original+bytes.fromhex('7503')+jump(sz+7,0x64e6)+c[:-3]
 c+=jump(sz+len(c),0x64ec)
 assert len(c)<=40
 b[a+0x64df:a+0x64e4]=jump(0x64df,sz)+bytes.fromhex('9090')
 old=bytes(b);newa=a-16
 b[newa:last+24]=old[a:end]+c+old[end:last]+bytes(40-len(c))
 struct.pack_into('<H',b,s,u(s)-1)
 for i in (s+2,s+6):struct.pack_into('<H',b,i,sz+len(c))
 assert len(b)==len(buf)and b[last+24:]==buf[last+24:]and b[newa+sz+len(c):newa+sz+len(c)+last-end]==buf[end:last]
 return bytes(b)

def near16(src,dst):
 return b'\xe9'+struct.pack('<H',(dst-src-3)&65535)

def adaptive(data,ref):
 b=bytearray(data);u=lambda i:struct.unpack_from('<H',b,i)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<4;length=u(s+2);end=a+length;last=end+2+8*u(end);limit=u(s+8)<<4
 assert (u(h+50),a,length,u(s+6),limit-last,u(h+16))==(4,11056,47699,47699,3,7452)
 for o in (0x2391,0x23a4,0x23b8,0x23c6):
  i=(u(s+16)<<4)+o
  b[i:i+2]=ref[i:i+2]
 assert [i for i,(x,y) in enumerate(zip(ref,b)) if x!=y]==[h+16,h+17,a+0x7ef2,a+0x7ef3]
 assert struct.unpack_from('<I',b,h+44)[0]+u(h+32)==11018<=a-32
 assert not any(b[last:limit]+b[a-32:a]) and (u(h+56),u(h+58))==(690,10164)
 assert b[a+0xd54:a+0xd6a].hex()=='ff36c4016a009a660d0000ff36c6016a009affff0000'

 c=b''
 for off,floor in [(0xd54,5120),(0xd5f,2752)]:

  src=length+len(c)
  part=bytes(b[a+off:a+off+4])+b'\x68'+struct.pack('<H',floor)
  c+=part+near16(src+7,off+6)
  b[a+off:a+off+6]=near16(off,src)+b'\x90'*3
 assert len(c)==20
 old=bytes(b);new=a-32
 b[new:limit]=old[a:end]+c+old[end:last]+bytes(limit-last+32-len(c))
 struct.pack_into('<HH',b,s,new>>4,length+len(c))
 struct.pack_into('<H',b,s+6,length+len(c))
 struct.pack_into('<HH',b,h+56,689,10165)
 assert len(b)==len(ref) and b[new+length+20:new+length+20+last-end]==ref[end:last] and b[limit:]==ref[limit:]
 return bytes(b)

def demand(data,ref,first=5120,second=2752):
 b=bytearray(adaptive(data,ref))
 assert digest(b)=='d527b0f3c31a535676d0e6c1acd493b653db2b0dd89cae05c808df0d068efee9'
 u=lambda i:struct.unpack_from('<H',b,i)[0]
 h=u(60);s=h+u(h+34);a=u(s)<<4;length=u(s+2);end=a+length;last=end+2+8*u(end)
 a2=u(s+8)<<4;e2=a2+u(s+10);l2=e2+2+8*u(e2);a3=u(s+16)<<4
 assert (a,length,a2-last,a3-l2)==(11024,47719,15,19) and not any(b[last:a2]+b[l2:a3])
 assert 2048<second<first<8192 and u(h+56)<<4==a
 # Load handle into AX. Near call keeps the original LocalShrink relocation intact.
 start=length-20
 for off,disp in [(0xd54,0x1c4),(0xd5f,0x1c6)]:
  b[a+off:a+off+6]=struct.pack('<BHBH',0xa1,disp,0xe8,(start-off-6)&65535)
 # Stack at entry: return address. Save handle below the continuation and
 # give GlobalSize its own argument. Restore the original Pascal argument
 # order. No data reads from the target selector or internal heap structures.
 c=bytes.fromhex('5a5052509affff00005a3d0008720e81fa5a0db8')+struct.pack('<H',first)+bytes.fromhex('7407b8')+struct.pack('<H',second)+bytes.fromhex('eb0231c05052c3')
 assert len(c)==34
 # JB to XOR at 29. JE to PUSH at 31.
 assert c[29:]==bytes.fromhex('31c05052c3')
 assert bytes.fromhex('0301500d01007900')in b[end+2:last]
 rel=struct.pack('<BBHHH',3,1,start+5,1,20)
 old=bytes(b)
 moved=c+struct.pack('<H',u(end)+1)+old[end+2:last]+rel
 gap=a2+16-(a+start+len(moved))
 assert gap>=0
 b[a+start:a3]=moved+bytes(gap)+old[a2:l2]+bytes(a3-l2-16)
 for i in (s+2,s+6):struct.pack_into('<H',b,i,start+len(c))
 struct.pack_into('<H',b,s+8,(a2+16)>>4)
 assert len(old)==len(b) and old[a3:]==b[a3:]and b[a2+16:l2+16]==old[a2:l2]
 return bytes(b)


def user(original):
 b=bytearray(prefer_low(finish_empty(original)))
 h=u16(b,60)
 struct.pack_into('<H',b,h+16,6748)
 a=at(b,1)[0]
 b[a+0x7c76]=0xeb
 ref=bytes(b)
 assert digest(ref)=='e18cf25fac47b20248fc169af8a7a7c8b499fb4ba563fed28b1fe1911781bf03',digest(ref)
 struct.pack_into('<H',b,h+16,7452)
 assert b[a+0x7ef2:a+0x7ef4]==bytes.fromhex('e308')
 b[a+0x7ef2:a+0x7ef4]=bytes.fromhex('9090')
 return demand(bytes(b),ref)
