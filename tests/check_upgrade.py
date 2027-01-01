"""Run the DOS installer in the INT 21h model, with user-supplied legacy files."""
from pathlib import Path
import struct
import sys
import json
import argparse
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR
from unicorn.x86_const import (UC_X86_REG_AX as AX, UC_X86_REG_BX as BX,
    UC_X86_REG_CX as CX, UC_X86_REG_DX as DX, UC_X86_REG_DS as DS,
    UC_X86_REG_CS as CS, UC_X86_REG_SP as SP, UC_X86_REG_SS as SS,
    UC_X86_REG_ES as ES, UC_X86_REG_DI as DI, UC_X86_REG_EFLAGS as FLAGS)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from floppies import read_floppy,sha
from fat16 import short

def execute(directory, original, keys, *, failure="", initial_dirs=()):
    disks = [dict(read_floppy(p)[2]) for p in sorted(directory.glob("WFW*.IMG"))]
    exe = disks[0]["INSTALL.EXE"]
    if failure=="media":
        bad=bytearray(disks[0]["R5D01.PAK"])
        bad[4]^=1
        disks[0]["R5D01.PAK"]=bad
    cpu=Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 1024*1024)
    base=0x1000
    h=struct.unpack_from("<14H",exe)
    assert h[0]==0x5a4d
    code=bytearray(exe[h[4]*16:])
    for i in range(h[3]):
        o,s=struct.unpack_from("<HH",exe,h[12]+4*i)
        at=o+16*s
        value,=struct.unpack_from("<H",code,at)
        struct.pack_into("<H",code,at,value+base)
    cpu.mem_write(base*16,bytes(code))
    get,put=cpu.reg_read,cpu.reg_write
    put(SS,base+h[7]);put(SP,h[8]);put(CS,base+h[11])
    handles={};dest=dict(original);folders=set(initial_dirs)
    for path in dest:
        parts=path.split("/")
        folders.update("/".join(parts[:i]) for i in range(1,len(parts)))
    disk,status=0,None
    prompts=list(keys);log=[]
    def path(addr):
        p=bytes(cpu.mem_read(addr,128)).split(b"\0")[0].decode('ascii').upper().replace("\\","/")
        assert p[:3] in ("C:/","A:/") and ".." not in p
        for component in p[3:].split("/"):
            short(component)
        return p[:1],p[3:]
    def err(rc=5):
        put(FLAGS,get(FLAGS)|1);put(AX,rc)
    def interrupt(uc,num,opaque):
        nonlocal disk,status
        assert num==0x21
        fn,bx,cx=get(AX)>>8,get(BX),get(CX)
        addr=get(DS)*16+get(DX)
        put(FLAGS,get(FLAGS)&~1)
        if fn==9:
            line=bytes(uc.mem_read(addr,256)).split(b'$')[0]
            if line!=b'.':log.append(line.decode('cp437'))
        elif fn==8:
            if prompts:put(AX,ord(prompts.pop(0)))
            else:
                disk+=1;assert disk<len(disks)
                put(AX,13)
        elif fn in [0x39,0x3d,0x5b,0x43,0x56]:
            drive,name=path(addr)
            volume=dest if drive=='C' else disks[disk]
            if fn==0x43:
                if name in folders:put(CX,16)
                elif name in dest:put(CX,32)
                else:err(2)
            elif fn==0x56:
                d2,to=path(get(ES)*16+get(DI))
                assert drive==d2=='C' and ("/" not in to or to.rpartition("/")[0] in folders)
                if to in folders or to in dest or (failure=='switch' and name=='R5WIN'):return err()
                if name in folders:
                    assert name.rpartition('/')[0]==to.rpartition('/')[0]
                    paths=[p for p in dest if p.startswith(name+'/')]
                    for p in paths:dest[to+p[len(name):]]=dest.pop(p)
                    for p in list(folders):
                        if p==name or p.startswith(name+'/'):
                            folders.remove(p);folders.add(to+p[len(name):])
                elif name in dest:dest[to]=dest.pop(name)
                else:err(2)
            elif fn==0x39:
                if name in folders or name in dest:return err()
                assert "/" not in name or name.rpartition("/")[0] in folders
                folders.add(name)
            else:
                if fn==0x5b:
                    assert drive=='C'
                    if 'U' in keys:
                        assert name.startswith(('R5STAGE/','R5WIN/','R5NET/','R5TEMP/'))
                    else:
                        assert name in allowed
                    assert '/' not in name or name.rpartition("/")[0] in folders
                    if name in dest:return err()
                    dest[name]=bytearray()
                if name not in volume:return err(2)
                fd=next(i for i in range(5,60)if i not in handles)
                handles[fd]=[volume[name],0,fn==0x5b]
                put(AX,fd)
        elif fn==0x3e:del handles[bx]
        elif fn==0x3f:
            data,pos,_=handles[bx]
            chunk=bytes(data[pos:pos+cx])
            if chunk:uc.mem_write(addr,chunk)
            handles[bx][1]+=len(chunk);put(AX,len(chunk))
        elif fn==0x40:
            data,pos,writable=handles[bx];assert writable
            data.extend(uc.mem_read(addr,cx));put(AX,cx)
        elif fn==0x4c:
            status=get(AX)&255;uc.emu_stop()
        else:raise RuntimeError(hex(fn))
    allowed=set(json.loads((directory/'FILES.json').read_bytes())['files'])|{'WINDOWS/SYSTEM.S3'}
    cpu.hook_add(UC_HOOK_INTR,interrupt)
    cpu.emu_start(get(CS)*16+h[10],0xfffff,timeout=600_000_000)
    assert status in (0,1)
    if status==0:assert not handles
    return status,{p:bytes(v)for p,v in dest.items()},folders,disk+1,''.join(log)

def check_audio(files,port=220,irq=5):
    template=files['WINDOWS/SYSTEM.S2']
    key=b'[drivers]\r\n'
    assert template.count(key)==1
    ini=template.replace(key,key+b'wave=sndblst2.drv\r\nmidi=sndblst2.drv\r\n')
    ini+=f'\r\n[sndblst.drv]\r\nport={port}\r\nint={irq}\r\ndmachannel=1\r\n'.encode()
    assert files['WINDOWS/SYSTEM.INI']==ini and 'WINDOWS/SYSTEM.S3' not in files
    assert b'systemstart=chimes.wav' in files['WINDOWS/WIN.INI'].lower()
    assert b'beep=yes' in files['WINDOWS/WIN.INI'].lower()

def check(directory,files,failures=True):
    status,d,dirs,_,_=execute(directory,files,"UN")
    assert status==1 and d==files
    status,d,dirs,_,_=execute(directory,{**files,'WINOLD/BLOCK':b'keep'},"UY")
    assert status==1 and d=={**files,'WINOLD/BLOCK':b'keep'}
    if failures:
        for mode in ('media','switch'):
            status,d,dirs,_,_=execute(directory,files,"UY",failure=mode)
            assert status==1 and all(d.get(q)==v for q,v in files.items())
            print(mode,'PASS',flush=True)
    status,d,dirs,n,log=execute(directory,files,"UY")
    print(log[-285:],flush=True)
    assert status==0 and n==len(list(directory.glob('WFW*.IMG')))
    for q,v in files.items():
        key='WINOLD/'+q[8:] if q.startswith('WINDOWS/') else q
        assert d[key]==v,key
    manifest=json.loads((directory/'FILES.json').read_bytes())['files']
    check_audio(d)
    for q,digest in manifest.items():
        key=q
        if q=='WINDOWS/SYSTEM.INI':key='WINDOWS/SYSTEM.S2'
        if q=='WINDOWS/WIN.INI':key='R5STAGE/WIN.BAS' if 'R5STAGE/WIN.BAS' in d else q
        if q.partition('/')[0] in ('NET','TEMP') and any(p.startswith(q.partition('/')[0]+'/')for p in files):
            key='R5'+q
        assert sha(d[key])==digest,key
    status,restored,_,_,_=execute(directory,d,"RY",initial_dirs=dirs)
    assert status==0 and all(restored.get(q)==v for q,v in files.items())
    print('upgrade/restore PASS',n,len(manifest),flush=True)
    return d

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("legacy",type=Path,help="Copy of a legacy WINDOWS folder")
    args=p.parse_args()
    old={'WINDOWS/'+q.relative_to(args.legacy).as_posix().upper():q.read_bytes()
         for q in args.legacy.rglob('*') if q.is_file()}
    check(args.directory,old)
