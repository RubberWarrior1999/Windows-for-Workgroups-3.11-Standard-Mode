"""Experimental ownership repair for exact English WfW3.11 ClipBook, not an RC.

Originals are required, never embedded. No export or original code offset moves.
Two small 286 cleanup paths fit in existing file alignment space after segment12.
"""
from pathlib import Path
import argparse,hashlib,json,struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_16

ORIGINAL_SHA='9d1a75d49f7dadbfcb75e266df6cb8b8a65330ac9e51375cd8001f7121e74e41'
sha=lambda b:hashlib.sha256(b).hexdigest()

def patch(original):
 assert sha(original)==ORIGINAL_SHA,'Exact original English ClipBook required'
 b=bytearray(original);ne=struct.unpack_from('<I',b,60)[0]
 u=lambda at:struct.unpack_from('<H',b,at)[0]
 st=ne+u(ne+34);shift=u(ne+50);segtable=st+8*11
 units,length,flags,minimum=struct.unpack_from('<4H',b,segtable)
 base=units<<shift;assert base==0xae00 and length==minimum==0xa5c and flags==0x1d50
 count=u(base+length);assert count==28
 records=bytes(b[base+length+2:base+length+2+8*count])
 following=min((u(st+8*i)<<shift)for i in range(u(ne+28))if u(st+8*i)and(u(st+8*i)<<shift)>base)
 old_end=base+length+2+8*count
 assert following==0xba00 and not any(b[old_end:following]),'Alignment area must be unused zero padding'
 mt=ne+u(ne+40);it=ne+u(ne+42);modules=[]
 for i in range(u(ne+30)):
  at=it+u(mt+2*i);modules.append(bytes(b[at+1:at+1+b[at]]))
 dde=modules.index(b'DDEML')+1
 # Both paths preserve GP registers, DS and ES across cleanup calls.
 pushes=bytes.fromhex('5053515256571E06');pops=bytes.fromhex('071F5F5E5A595B58')
 code=bytearray();new_relocs=[]
 def far_api(ordinal):
  source=length+len(code)+1;code.extend(bytes.fromhex('9AFFFF0000'))
  new_relocs.append(struct.pack('<BB3H',3,1,source,dde,ordinal))
 def jmp(target):
  here=length+len(code);code.extend(b'\xe9'+struct.pack('<h',target-(here+3)))
 # Owner path replaces ADD SP,6. At entry SP is unchanged; perform the original
 # ADD on that exact SP after cleanup, restoring its arithmetic FLAGS as well.
 owner=length+len(code);code.extend(b'\x9c'+pushes);code.extend(bytes.fromhex('FF76FCFF76FA'))
 far_api(19);code.extend(pops+b'\x9d');code.extend(bytes.fromhex('83C406'));jmp(0x20a)
 # Consumer data also comes from callback-owned transactions. Balance AccessData
 # here but never free its callback data. Post-access error paths join separately.
 success=length+len(code);code.extend(bytes.fromhex('B80100EB02'))
 failure=length+len(code);code.extend(bytes.fromhex('33C0'))
 code.extend(b'\x9c'+pushes);code.extend(bytes.fromhex('FF760AFF7608'))
 far_api(18);code.extend(pops+b'\x9d');jmp(0x5b8)
 assert len(code)==74 and len(new_relocs)==2
 replacements={0x202:(bytes.fromhex('83C406'),owner),0x5b1:(bytes.fromhex('B80100'),success),0x44c:(bytes.fromhex('E96701'),failure),0x4a2:(bytes.fromhex('E91101'),failure)}
 changes=[]
 for offset,(before,target)in replacements.items():
  assert b[base+offset:base+offset+3]==before,(hex(offset),b[base+offset:base+offset+3].hex())
  after=b'\xe9'+struct.pack('<h',target-(offset+3));b[base+offset:base+offset+3]=after
  changes.append(dict(segment=12,offset=offset,before=before.hex(),after=after.hex(),target=target))
 new_length=length+len(code);new_end=base+new_length+2+8*(count+2);assert new_end<=following
 b[base+length:base+new_length]=code
 b[base+new_length:new_end]=struct.pack('<H',count+2)+records+b''.join(new_relocs)
 struct.pack_into('<H',b,segtable+2,new_length);struct.pack_into('<H',b,segtable+6,new_length)
 assert len(b)==len(original)
 # All original fixup records remain byte exact and all old code offsets stable.
 assert bytes(b[base+new_length+2:base+new_length+2+len(records)])==records
 permitted=set(range(base+length,new_end))|set(range(segtable+2,segtable+4))|set(range(segtable+6,segtable+8))
 for offset in replacements:permitted.update(range(base+offset,base+offset+3))
 assert all(i in permitted for i,(x,y)in enumerate(zip(original,b))if x!=y)
 decoded=list(Cs(CS_ARCH_X86,CS_MODE_16).disasm(bytes(code),length))
 assert sum(i.size for i in decoded)==len(code) and not any(i.mnemonic.startswith('int')for i in decoded)
 proof=dict(PASS=True,scope='Experimental original ClipBook synchronous Topics data ownership repair; native regression required, no RC/reference promotion.',original_sha256=sha(original),candidate_sha256=sha(b),file_bytes=len(b),file_size_change=0,code_added_bytes=len(code),original_fixup_records_preserved=count,new_import_fixups=2,imports_added=[19,18],original_entries_exports_offsets_preserved=True,original_module_names_preserved=True,alignment_space_used_bytes=new_end-old_end,remaining_alignment_bytes=following-new_end,replacements=changes,owner_cleanup_entry=owner,consumer_success_cleanup_entry=success,consumer_failure_cleanup_entry=failure,contracts=['Only synchronous owner frees the request result after consumer returns.','Callback consumer balances successful AccessData and post-access failures, never frees callback-owned data.','Pre-access failure branches remain unchanged.','Owner restores registers and executes original ADD SP,6 on identical SP before original epilogue, preserving arithmetic FLAGS.','Consumer preserves incoming FLAGS (or original XOR AX,AX failure FLAGS) around added UnaccessData, then executes original epilogue.','Original code offsets, entries, exports, old fixup records, segment positions and file length unchanged.','No NOP fill, stubs, synthesized DDE data, suppression of original error handling, CPU extension or forced service shutdown.'],helper_instructions=[dict(offset=i.address,bytes=i.bytes.hex(),mnemonic=i.mnemonic,operands=i.op_str)for i in decoded],native='PENDING')
 return bytes(b),proof

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('original',type=Path);p.add_argument('output',type=Path);p.add_argument('--proof',type=Path,required=True);a=p.parse_args()
 assert not a.output.exists()and not a.proof.exists(),'Refuse overwrites; keep original for rollback'
 data,proof=patch(a.original.read_bytes());a.output.write_bytes(data);a.proof.write_text(json.dumps(proof,indent=2),encoding='utf8')
 print(json.dumps({k:proof[k]for k in['PASS','candidate_sha256','file_size_change','code_added_bytes','native']}))
if __name__=='__main__':main()
