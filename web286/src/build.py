"""Rebuild from this folder. python build.py <OpenWatcom directory> <new folder>"""
from pathlib import Path
import os,sys,struct,shutil,subprocess,hashlib
def build(wc,d):
    src=Path(__file__).resolve().parent
    d.mkdir()
    env=dict(os.environ,WATCOM=str(wc),INCLUDE=str(wc/'h')+';'+str(wc/'h/win'))
    env['PATH']=str(wc/'binnt64')+';'+env['PATH']
    for name in ('WINSOCK.C','WEBVIEW.C','api.lnk','WEBCHK.C'):
        shutil.copyfile(src/name,d/name)
    def run(cmd,*args):
        subprocess.run([wc/'binnt64'/(cmd+'.exe'),*args],cwd=d,env=env,check=True)
    opts=['-ml','-2','-w4','-we','-os']
    run('wcc','-q','-bt=windows','-bd','-zu',*opts,'WINSOCK.C')
    run('wlink','system','windows_dll','name','WS286.DLL','file','WINSOCK.obj','@api.lnk')
    run('wlib','-q','-n','ws286.lib','+WS286.DLL')
    run('wcl','-q','-bt=windows',*opts,'-l=windows','-fe=TCPTEST.EXE','ws286.lib','WEBVIEW.C')
    (d/'TCPTEST.EXE').rename(d/'WEBVIEW.EXE')
    env['INCLUDE']=str(wc/'h')
    run('wcl','-q','-bt=dos','-ms','-0','-w4','-we','-os','WEBCHK.C')
    files={}
    for nm in ('CONFIG.TCP','AUTO.TCP','WEBSET.BAT','WEB.BAT','WEBVIEW.EXE','WS286.DLL','LEEME.TXT','WEBCHK.EXE','DNS.INI','DNS.BAT'):
        if nm.endswith(('.DLL','.EXE')):
            files[nm]=(d/nm).read_bytes()
        else:
            files[nm]=('\r\n'.join((src/nm).read_text(encoding='ascii').splitlines())+'\r\n').encode('ascii')
    raw=bytearray(floppy((2880,18,1,224,9,240),1,files))
    raw[43:54]=raw[19*512:19*512+11]=b'WSWEB      '
    (d/'WSWEB.IMG').write_bytes(raw)
    print('SHA-256',hashlib.sha256(raw).hexdigest())


def short(name):
 stem,dot,ext=name.upper().partition('.')
 assert stem and len(stem)<=8 and len(ext)<=3 and '.' not in ext
 assert all(c.isascii() and (c.isalnum() or c in "_$~-!#%&'()@^`{}") for c in stem+ext),name
 return (stem.ljust(8)+ext.ljust(3)).encode('ascii')


def floppy(geometry, index, files):
    sectors, track, spc, entries, fatsz, media = geometry
    b = bytearray(512 * sectors)
    label = ("WFW286D%02d" % index).ljust(11).encode()
    struct.pack_into("<3s8sHBHBHHBHHHII3BI11s8s", b, 0, b"\xeb\x3c\x90", b"WFW286  ",
                     512, spc, 1, 2, entries, sectors, media, fatsz, track, 2, 0, 0,
                     0, 0, 0x29, 0x28600000 + index, label, b"FAT12   ")
    b[62:66] = b"\xcd\x18\xeb\xfc"
    b[510:512] = b"\x55\xaa"
    root = (1 + 2 * fatsz) * 512
    b[root:root+12] = label + b"\x08"
    start = root + entries * 32
    fat = bytearray(fatsz * 512)
    fat[:3] = bytes([media, 255, 255])
    cluster = 2
    for num, (name, data) in enumerate(files.items(), 1):
        size = spc * 512
        n = (len(data) + size - 1) // size
        offset = start + (cluster - 2) * size
        assert offset + n * size <= len(b) and num < entries
        b[offset:offset+len(data)] = data
        struct.pack_into("<11sB10xHHHI", b, root + num * 32, short(name), 32,
                         0, 0x1c21, cluster, len(data))
        for i in range(n):
            off = cluster * 3 // 2
            val = cluster + 1 if i + 1 < n else 0xfff
            pair, = struct.unpack_from("<H", fat, off)
            pair = (pair & 15) | (val << 4) if cluster & 1 else (pair & 0xf000) | val
            struct.pack_into("<H", fat, off, pair)
            cluster += 1
    b[512:root] = fat * 2
    return b


if __name__=='__main__':build(*(Path(s).resolve()for s in sys.argv[1:]))
