"""Build an additional private floppy. Requires the verified S2 floppy and Open Watcom."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys, tempfile, zlib, struct
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def oem_card(path,files):
    """Explicit OEM profile for one additional 16-bit NDIS2 MAC. No probing or execution."""
    import re
    obj=json.loads(path.read_text(encoding='utf-8-sig'))
    def field(key,pattern):
        value=obj[key]
        if not isinstance(value,str) or not re.fullmatch(pattern,value):
            raise ValueError('Invalid OEM field: '+key)
        return value
    stem=field('file',r'[A-Z0-9_]{1,8}\.DOS')
    title=field('title',r'[A-Za-z0-9 /()._-]{1,32}')
    driver=field('driver',r'[A-Z0-9_]{1,8}\$')
    section=field('section',r'[A-Z0-9_$]{1,16}')
    if stem in files or section in {'NETWORK','PROTMAN','TCPIP_XIF','TCPGLOBAL','SOCKETS','DNR'}:
        raise ValueError('MAC name conflict')
    data=path.with_name(stem).read_bytes()
    if not data or len(data)>131072 or sha(data)!=field('sha256','[a-f0-9]{64}'):
        raise ValueError('OEM driver integrity')
    lines=[]
    for key,value in obj['settings'].items():
        if not re.fullmatch('[A-Z0-9_]{1,20}',key) or key=='DRIVERNAME' or not re.fullmatch('[a-zA-Z0-9 _.,()-]{1,32}',value):
            raise ValueError('Invalid NDIS setting')
        lines.append(key+'='+value+'\r\n')
    options=''.join(lines)
    if len(options)>250:raise ValueError('Too many parameters')
    files[stem]=data
    return '#define OEM_ENTRY ,{%s}\n#define OEM_PARAMS %s\n'%(
         ','.join(json.dumps(s) for s in [title,stem,section,driver,'','']),json.dumps(options))

def make(base,project,wc,out,msclient,oem=None,nasm='nasm'):
    sys.path[:0]=[str(project),str(project/'tools')]
    from floppies import floppy, GEOMETRY, read_floppy
    if sha(base.read_bytes())!='7a23d2206404eacb9e52365bb840c5004352fb2e86922c798387b5052f05599a':
        raise ValueError('Se requiere el disquete TCP286 de Upgrade286 S2')
    files=dict(read_floppy(base)[2])
    from fat12_szdd import szdd
    pins=json.loads((project/'tools/MSCLIENT-SETUP-SOURCES.json').read_bytes())
    def original(name):
        b=(msclient/name).read_bytes()
        if sha(b)!=pins[name]['sha256']:raise ValueError(name)
        return b
    inf=original('WCNET.INF').decode('cp437').upper()
    for stem,section,driver in [('NE1000','NE1000','MS1000'),('ELNK16','ELNK16','ELNK16'),('ELNK3','ELNK3','ELNK3'),('EXP16','EE16','EXP16')]:
        entry=inf.split('[MS$'+section+'_NIF]')[1].split('[')[0]
        if 'DRIVERNAME='+driver+'$' not in entry:raise ValueError(stem)
        files[stem+'.DOS']=szdd(original(stem+'.DO_'))
    for stem,section,expected in [('ELNKII','ELNKII','00393df1d45856d8ca8ea6028bc71710bec2f2d7ceb8c436ffe432eeff651ea6'),('SMCMAC','WD80XX','d35a00c7e73c335dafa8ba69ef62064b9c85ce4cd47d4ff86f78a94d768f3b1a')]:
        entry=inf.split('[MS$'+section+'_NIF]')[1].split('[')[0]
        data=szdd(original(stem+'.DO_'))
        if 'DRIVERNAME='+stem+'$' not in entry or sha(data)!=expected: raise ValueError(stem)
        files[stem+'.DOS']=data
    env=dict(os.environ,WATCOM=str(wc),INCLUDE=str(wc/'h')+';'+str(wc/'h/win'),PATH=str(wc/'binnt64')+';'+os.environ['PATH'])
    def run(name,*args):
        subprocess.run([wc/'binnt64'/(name+'.exe'),*args],check=True,env=env,cwd=d)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for name in ('SETUP.C','SETUP.RC'):
            (d/name).write_bytes((ROOT/name).read_bytes())
        (d/"OEM.H").write_text(oem_card(oem,files) if oem else "#define OEM_ENTRY\n",encoding="ascii")
        subprocess.run([nasm,'-f','bin',ROOT/'CHECKCFG.ASM','-o',d/'CHECKCFG.COM'],check=True)
        files['CHECKCFG.COM']=(d/'CHECKCFG.COM').read_bytes()
        lines=['{"%s",%dUL,0x%08xUL},'%(k,len(v),zlib.crc32(v)) for k,v in files.items() if k not in ('TCPSET.BAT','TCP286.TXT')]
        (d/'MEDIA.H').write_text('\n'.join(lines)+'\n',encoding='ascii')
        run('wcl','-q','-bt=windows','-l=windows','-ml','-2','-w4','-we','-fe=SETUP.EXE','SETUP.C')
        run('wrc','-q','-bt=windows','SETUP.RC','SETUP.EXE')
        exe=(d/'SETUP.EXE').read_bytes()
        off=struct.unpack_from('<I',exe,60)[0]
        if exe[off:off+2]!=b'NE' or exe[off+54]!=2:raise ValueError('Not Windows NE')
    files['SETUP.EXE']=exe
    files['LEEME.TXT']=(ROOT/'LEEME.TXT').read_text(encoding='ascii').replace('\n','\r\n').encode()
    raw=bytearray(floppy(GEOMETRY[1440],1,files))
    root=(1+2*GEOMETRY[1440][4])*512
    raw[43:54]=raw[root:root+11]=b'TCP286     '
    out.mkdir(exist_ok=False)
    img=out/'TCP286.IMG'
    img.write_bytes(raw)
    _,label,rows=read_floppy(img)
    if label.strip()!='TCP286' or dict(rows)!=files:raise ValueError('FAT12 readback failed')
    (out/'FILES.json').write_text(json.dumps({k:sha(v)for k,v in files.items()},indent=2))
    (out/'SHA256SUMS.txt').write_bytes(''.join(sha(f.read_bytes())+'  '+f.name+'\n' for f in sorted(out.iterdir())).encode())
    print(img,len(files),len(exe),sha(raw))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('base','project','wc','out','msclient'):p.add_argument(key,type=Path)
    p.add_argument('--nasm',default='nasm')
    p.add_argument('--oem',type=Path,help='Additional local NDIS 2 driver profile (JSON)')
    a=p.parse_args()
    make(a.base.resolve(),a.project.resolve(),a.wc.resolve(),a.out.resolve(),a.msclient.resolve(),a.oem,a.nasm)
