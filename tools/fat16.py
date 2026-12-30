"""Small deterministic FAT16/MBR fixture builder and independent chain reader."""
import math,struct
SECTOR=512;START=63;SECTORS=65*16*63;TOTAL=SECTORS-START
SPC=4;CLUSTER=SECTOR*SPC;RESERVED=1;FATS=2;FAT_SECTORS=64;ROOT_ENTRIES=512
ROOT_START=RESERVED+FATS*FAT_SECTORS
DATA_START=ROOT_START+ROOT_ENTRIES*32//SECTOR
CLUSTERS=(TOTAL-DATA_START)//SPC
assert 4085<=CLUSTERS<65525

def short(name):
 stem,dot,ext=name.upper().partition('.')
 assert stem and len(stem)<=8 and len(ext)<=3 and '.' not in ext
 assert all(c.isascii() and (c.isalnum() or c in "_$~-!#%&'()@^`{}") for c in stem+ext),name
 return (stem.ljust(8)+ext.ljust(3)).encode('ascii')

def build(files,mbr):
 image=bytearray(SECTORS*SECTOR);assert len(mbr)==512
 image[:512]=mbr
 image[446:462]=struct.pack('<BBBBBBBBII',0x80,1,1,0,6,15,63,64,START,TOTAL)
 vol=START*SECTOR
 b=bytearray(512);b[:3]=b'\xeb\x3c\x90';b[3:11]=b'286LAB  '
 struct.pack_into('<HBHBHHBHHHII',b,11,512,SPC,RESERVED,FATS,ROOT_ENTRIES,TOTAL,0xf8,FAT_SECTORS,63,16,START,0)
 b[36]=0x80;b[38]=0x29;struct.pack_into('<I',b,39,0x2863110c)
 b[43:54]=b'WFW286LAB  ';b[54:62]=b'FAT16   '
 b[62:66]=b'\xfa\xf4\xeb\xfd';b[-2:]=b'\x55\xaa'
 image[vol:vol+512]=b
 fat=[0]*(FAT_SECTORS*256);fat[0]=0xfff8;fat[1]=0xffff;next_cluster=2
 root={'name':'','children':{},'parent':None,'first':0}
 nodes=[]
 for path,data in sorted(files.items()):
  parts=path.upper().split('/');node=root
  for part in parts[:-1]:
   short(part)
   if part not in node['children']:
    child={'name':part,'children':{},'parent':node};node['children'][part]=child;nodes.append(child)
   node=node['children'][part];assert 'children' in node
  short(parts[-1]);assert parts[-1] not in node['children']
  child={'name':parts[-1],'data':bytes(data),'parent':node};node['children'][parts[-1]]=child;nodes.append(child)
 def allocate(size):
  nonlocal next_cluster
  count=math.ceil(size/CLUSTER)
  if not count:return []
  chain=list(range(next_cluster,next_cluster+count));next_cluster+=count
  assert next_cluster-2<=CLUSTERS,'Volume full'
  for i,c in enumerate(chain):fat[c]=chain[i+1] if i+1<len(chain) else 0xffff
  return chain
 for node in nodes:
  node['size']=(len(node['children'])+2)*32 if 'children' in node else len(node['data'])
  node['chain']=allocate(node['size']);node['first']=node['chain'][0] if node['chain'] else 0
 def entry(name,first,size,attrs):
  e=bytearray(32)
  e[:11]=name if isinstance(name,bytes) else short(name);e[11]=attrs
  struct.pack_into('<H',e,24,((2026-1980)<<9)|(12<<5)|9)
  struct.pack_into('<H',e,26,first);struct.pack_into('<I',e,28,size)
  return e
 def directory(node):
  out=bytearray()
  if node is not root:
   out+=entry(b'.          ',node['first'],0,0x10)
   out+=entry(b'..         ',node['parent']['first'],0,0x10)
  for name,child in sorted(node['children'].items()):out+=entry(name,child['first'],0 if 'children' in child else child['size'],0x10 if 'children' in child else 0x20)
  return out
 for node in nodes:
  payload=directory(node) if 'children' in node else node['data']
  for i,c in enumerate(node['chain']):
   at=vol+(DATA_START+(c-2)*SPC)*SECTOR;chunk=payload[i*CLUSTER:(i+1)*CLUSTER];image[at:at+len(chunk)]=chunk
 root_data=directory(root);assert len(root_data)<=ROOT_ENTRIES*32
 at=vol+ROOT_START*SECTOR;image[at:at+len(root_data)]=root_data
 fat_bytes=struct.pack('<'+'H'*len(fat),*fat)
 for i in range(FATS):
  at=vol+(RESERVED+i*FAT_SECTORS)*SECTOR;image[at:at+len(fat_bytes)]=fat_bytes
 return bytes(image),{'files':len(files),'clusters_used':next_cluster-2,'clusters_free':CLUSTERS-(next_cluster-2),'volume_lba':START,'volume_sectors':TOTAL,'hdd_chs':[65,16,63]}

def read(image):
 start=struct.unpack_from('<I',image,454)[0]*512
 sec,spc,res,nf,root_n,total,media,fat_n,spt,heads=struct.unpack_from('<HBHBHHBHHH',image,start+11)
 assert sec==512 and nf==2 and image[510:512]==b'\x55\xaa'
 fat_start=start+res*sec;fat=image[fat_start:fat_start+fat_n*sec]
 assert fat==image[fat_start+fat_n*sec:fat_start+2*fat_n*sec]
 root_start=start+(res+nf*fat_n)*sec;data_start=root_start+math.ceil(root_n*32/sec)*sec
 seen_global=set()
 def chain(c):
  out=bytearray();seen=set()
  while c<0xfff8:
   assert c>=2 and c not in seen and c not in seen_global,(c,'duplicate or invalid cluster')
   seen.add(c);seen_global.add(c);at=data_start+(c-2)*spc*sec
   assert at+spc*sec<=start+total*sec
   out+=image[at:at+spc*sec];c=struct.unpack_from('<H',fat,c*2)[0]
  return out
 files={}
 def directory(data,prefix):
  for off in range(0,len(data),32):
   e=data[off:off+32]
   if not e or e[0]==0:break
   if e[0]==0xe5 or e[11]&8 or e[11]==0xf:continue
   name=e[:8].decode('ascii').rstrip();ext=e[8:11].decode('ascii').rstrip();name+=('.'+ext if ext else '')
   if name in ['.','..']:continue
   c=struct.unpack_from('<H',e,26)[0];size=struct.unpack_from('<I',e,28)[0]
   payload=chain(c) if c else b''
   if e[11]&0x10:directory(payload,prefix+name+'/')
   else:assert len(payload)>=size;files[prefix+name]=bytes(payload[:size])
 directory(image[root_start:root_start+root_n*32],'')
 return files
