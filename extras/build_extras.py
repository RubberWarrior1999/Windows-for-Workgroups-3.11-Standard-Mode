"""Make a private add-on disk from two local originals and WEB286 3."""
from pathlib import Path
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from floppies import GEOMETRY, floppy, read_floppy

def build(a):
    if not __debug__:
        raise RuntimeError("Use Python without -O")
    a.out.mkdir()
    wc=a.watcom.resolve()
    nasm=a.nasm.resolve(strict=True)
    env=dict(os.environ,WATCOM=str(wc),INCLUDE=str(wc/'h'),
             PATH=str(wc/'binnt64')+os.pathsep+os.environ['PATH'])
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        def run(*args):
            subprocess.run(args,cwd=d,env=env,check=True)
        run(sys.executable,'-B',ROOT/'web286/src/build.py',wc,d/'web')
        _,label,rows=read_floppy(d/'web/WSWEB.IMG')
        assert label.strip()=='WSWEB'
        files=dict(rows)
        assert len(files)==10
        defs=[]
        for profile,src,name in [('ms17',a.microsoft,'MS'),('bl22',a.cirrus,'BL')]:
            drv=name+'286.DRV'
            run(sys.executable,'-B',ROOT/'svga286/build.py',profile,src.resolve(),drv,'--nasm',nasm)
            files[drv]=(d/drv).read_bytes()
            defs.append('#define %s_CRC 0x%08xUL\n'%(name,zlib.crc32(files[drv])))
        (d/'drivers.h').write_bytes(''.join(defs).encode())
        (d/'video.c').write_bytes((ROOT/'extras/video.c').read_bytes())
        run(wc/'binnt64/wcl.exe','-q','-bt=dos','-ms','-2','-w4','-we','-os','video.c')
        files['VIDEO.EXE']=(d/'video.exe').read_bytes()
        files['EXTRAS.TXT']=(ROOT/'extras/EXTRAS.TXT').read_text(encoding='ascii').replace('\n','\r\n').encode()
        sums=[]
        for size,geo in GEOMETRY.items():
            raw=bytearray(floppy(geo,1,files))
            offset=(1+2*geo[4])*512
            raw[43:54]=raw[offset:offset+11]=b'EXTRAS286  '
            path=a.out/('EXTRA%d.IMG'%size)
            path.write_bytes(raw)
            _,label,rows=read_floppy(path)
            assert label.strip()=='EXTRAS286' and files==dict(rows)
            sums.append(hashlib.sha256(raw).hexdigest()+'  '+path.name)
        (a.out/'SHA256SUMS.txt').write_bytes(('\n'.join(sums)+'\n').encode())
        print('\n'.join(sums))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('microsoft','cirrus','watcom','nasm','out'):
        p.add_argument(arg,type=Path)
    build(p.parse_args())
