"""Experimental SYSTEM.DRV drive-probe patch; exact input, no promotion.

Use documented DOS4409 block-device information before the original drive
classification. Avoid the temporary default-drive selection. Invalid-drive errors from either IOCTL return the existing unknown-drive result.
Other errors, including drive-not-ready21, retain
the existing4408 fallback. DOS/provider compatibility must be tested natively.

Only a patch tool is suitable for eventual redistribution, never its Microsoft
input/output binaries. The original file, exports, segment sizes and unrelated
relocations remain intact. The import chain is rebuilt, not padded or stubbed.
"""
from pathlib import Path
import hashlib,json,struct,sys
sys.dont_write_bytecode=True
import capstone
sha=lambda b:hashlib.sha256(b).hexdigest()
u16=lambda b,a:struct.unpack_from('<H',b,a)[0]
u32=lambda b,a:struct.unpack_from('<I',b,a)[0]

def ne_sections(b):
    ne=u32(b,0x3c);assert b[ne:ne+2]==b'NE'
    align=u16(b,ne+0x32);table=ne+u16(b,ne+0x22)
    segments=[]
    for i in range(u16(b,ne+0x1c)):
        sector,size,flags,minimum=struct.unpack_from('<4H',b,table+8*i)
        at=sector<<align;size=size or 65536
        segments.append(dict(index=i+1,at=at,size=size,flags=flags,code=b[at:at+size]))
    names={}
    for at in [ne+u16(b,ne+0x26),u32(b,ne+0x2c)]:
        while b[at]:
            length=b[at];names[u16(b,at+1+length)]=b[at+1:at+1+length].decode('ascii');at+=length+3
    entries={};at=ne+u16(b,ne+4);ordinal=1
    while b[at]:
        count,seg=b[at:at+2];at+=2
        if not seg:ordinal+=count;continue
        for _ in range(count):
            if seg==255:s=b[at+3];offset=u16(b,at+4);at+=6
            else:s=seg;offset=u16(b,at+1);at+=3
            entries[ordinal]=dict(segment=s,offset=offset);ordinal+=1
    imports={}
    for i in range(u16(b,ne+0x1e)):
        at=ne+u16(b,ne+0x2a)+u16(b,ne+u16(b,ne+0x28)+2*i)
        imports[i+1]=b[at+1:at+1+b[at]].decode('ascii')
    return ne,segments,names,entries,imports

def imported_call(b,ne,segment,imports,operand_offset):
    assert segment['flags']&0x100
    at=segment['at']+segment['size'];count=u16(b,at);at+=2
    matches=[]
    for i in range(count):
        typ,flags,source,module,target=struct.unpack_from('<BBHHH',b,at+8*i)
        if flags&3!=1:continue
        seen=set()
        while source!=0xffff:
            assert source not in seen and source+2<=len(segment['code'])
            seen.add(source)
            if source==operand_offset:
                matches.append(dict(source_type=typ,module=imports[module],ordinal=target))
            if flags&4:break
            source=u16(segment['code'],source)
    assert len(matches)==1,matches
    return matches[0]

EXPECTED='48badb96fe21a6e6cbf33f97889641443139b082bf78a8d52c0aaf6eae5612cc'


def candidate(original):
    assert sha(original)==EXPECTED,'Exact original SYSTEM.DRV required'
    ne,segs,names,exports,imports=ne_sections(original)
    segment=segs[0];code=segment['code'];start=segment['at']
    assert len(code)==0x3c7 and names[1]=='INQUIRESYSTEM'
    assert exports[1]==dict(segment=1,offset=2)
    old={0x32,0x43,0x4a,0x54}
    for source in old:
        assert imported_call(original,ne,segment,imports,source)==dict(source_type=3,module='KERNEL',ordinal=101)
    #32 bytes; the unentered remainder of the original probe stays unchanged.
    #37..3A is a genuine NE FAR import operand, resolved by the normal loader.
    block=bytes.fromhex('b809448b5e06439affff000073223d0f007503e91901eb4b3d0f0074f6e99600')
    assert len(block)==32
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16)
    instructions=list(md.disasm(block,0x2f))
    assert sum(x.size for x in instructions)==len(block)
    expected={0x3b:0x5f,0x40:0x45,0x42:0x15e,0x45:0x92,0x4a:0x42,0x4c:0xe5}
    md.detail=True
    for x in md.disasm(block,0x2f):
        if x.address in expected:assert x.operands[0].imm==expected[x.address]
    out=bytearray(original);out[start+0x2f:start+0x2f+len(block)]=block
    assert code[0x9e:0xa0]==bytes.fromhex('7245')
    out[start+0x9f]=0xa7 # Existing CF from4408 -> invalid-drive guard at47.
    reloc_at=start+segment['size'];count=struct.unpack_from('<H',original,reloc_at)[0]
    matching=[];all_sources=[]
    for i in range(count):
        at=reloc_at+2+i*8
        typ,flags,source,module,target=struct.unpack_from('<BBHHH',original,at)
        sources=[];seen=set()
        while source!=0xffff:
            assert source not in seen and source+2<=segment['size']
            seen.add(source);sources.append(source)
            if flags&4:break
            source=struct.unpack_from('<H',code,source)[0]
        all_sources.extend(sources)
        if old.intersection(sources):
            assert typ==3 and flags&3==1 and not flags&4
            assert imports[module]=='KERNEL' and target==101
            assert old.issubset(sources)
            matching.append((at,sources))
    assert len(matching)==1
    assert {x for x in all_sources if 0x2f<=x<0x5f}==old
    at,sources=matching[0]
    new=[0x37]+[x for x in sources if x not in old]
    assert len(new)==len(sources)-3 and len(new)==len(set(new))
    struct.pack_into('<H',out,at+2,new[0])
    for i,source in enumerate(new):
        struct.pack_into('<H',out,start+source,new[i+1] if i+1<len(new) else 0xffff)
    struct.pack_into('<H',out,start+0x39,0) # FAR segment addend, normal import fixup.
    patched=bytes(out)
    ne2,segs2,names2,exports2,imports2=ne_sections(patched)
    assert len(patched)==len(original) and ne2==ne
    assert names2==names and exports2==exports and imports2==imports
    assert [(s['at'],s['size'],s['flags'])for s in segs2]==[(s['at'],s['size'],s['flags'])for s in segs]
    assert imported_call(patched,ne2,segs2[0],imports2,0x37)==dict(source_type=3,module='KERNEL',ordinal=101)
    for source in sources:
        if source not in old:
            assert imported_call(patched,ne2,segs2[0],imports2,source)==dict(source_type=3,module='KERNEL',ordinal=101)
    changed=[i for i,(a,b)in enumerate(zip(original,patched))if a!=b]
    allowed=set(range(start+0x2f,start+0x2f+len(block)))|set(range(at+2,at+4))|{start+0x9f}
    for source in new:allowed.update(range(start+source,start+source+2))
    assert set(changed)<=allowed
    return patched,dict(input_sha256=sha(original),output_sha256=sha(patched),
        candidate_version=2,error21_preserves_existing_fallback=True,
        invalid_drive0F_checked_on_both_IOCTLs=True,
        changed_bytes=len(changed),changed_file_offsets=changed,
        segment=1,probe_start=0x2f,new_code_bytes=len(block),
        removed_old_probe_import_operands=sorted(old),new_import_operand=0x37,
        surviving_same_import_operands=[x for x in sources if x not in old],
        exports_and_file_and_segment_sizes_unchanged=True,
        native_functional_or_DOS_provider_compatibility_verified=False,
        references=['https://fd.lod.bz/rbil/interrup/dos_kernel/214409.html',
                    'https://fd.lod.bz/rbil/interrup/dos_kernel/214408.html'])


if __name__=='__main__':
    source,destination=map(Path,sys.argv[1:3]);assert source.resolve()!=destination.resolve()
    assert not destination.exists()
    data,receipt=candidate(source.read_bytes())
    destination.write_bytes(data)
    destination.with_name(destination.name+'.patch-input.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    print(json.dumps(receipt))
