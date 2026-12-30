"""Build IPX286 Win16 and its own recovery programs using Open Watcom."""
from pathlib import Path
import os, subprocess, argparse, hashlib, struct, json, shutil

KIT=Path(__file__).resolve().parent

def ne(data):
    u=lambda i: struct.unpack_from('<H',data,i)[0]
    h=struct.unpack_from('<I',data,0x3c)[0]
    if data[:2]!=b'MZ' or data[h:h+2]!=b'NE' or data[h+54]!=2:
        raise ValueError('Expected Windows NE')
    offset=h+u(h+40)
    def string(pos):
        return data[pos+1:pos+1+data[pos]].decode('ascii')
    imports=[string(h+u(h+42)+u(offset+2*i)) for i in range(u(h+30))]
    exports={}
    name=string(h+u(h+38))
    for p in [h+u(h+38),struct.unpack_from('<I',data,h+44)[0]]:
        while p and data[p]:
            s=string(p)
            ord_=u(p+1+data[p])
            if ord_: exports[s]=ord_
            p+=3+data[p]
    return dict(module=name,flags=hex(u(h+12)),dll=bool(u(h+12)&0x8000),
                segments=u(h+28),imports=imports,exports=exports,
                bytes=len(data),sha256=hashlib.sha256(data).hexdigest())

def build(wat,out):
    out=out.resolve()
    out.mkdir()
    wat=wat.resolve()
    env=dict(os.environ,WATCOM=str(wat),INCLUDE=';'.join(str(i) for i in (out,wat/'h',wat/'h/win')),
             PATH=str(wat/'binnt64')+os.pathsep+os.environ['PATH'])
    for root in ['src','tests']:
        for f in (KIT/root).iterdir():
            if f.suffix in ('.H','.C','.INC'):
                shutil.copyfile(f,out/f.name)
    def run(exe,args,log):
        with (out/log).open('xb') as stream:
            subprocess.run([str(wat/'binnt64'/exe)]+args,cwd=out,env=env,stdout=stream,
                           stderr=subprocess.STDOUT,timeout=60,check=True)
    inventory={}
    for name,src,opts in [('IPX286.DLL','IPX286.C',['-l=windows_dll','-bd','-zu',str(wat/'lib286/win/toolhelp.lib')]),
                           ('IX286SRV.EXE','IX286SRV.C',[]),('R7RECOV.EXE','R7RECOV.C',[]),
                           ('R8LIVE.EXE','R8LIVE.C',['-dRESPONDER=0']),
                           ('R8ECHO.EXE','R8LIVE.C',['-dRESPONDER=1']),
                           ('IXEXIT.EXE','IXEXIT.C',[])]:
        run('wcl.exe',['-bt=windows','-ml','-2','-w4','-we','-fe='+name,src]+
            ([] if name.endswith('.DLL') else ['-l=windows'])+opts,name+'.log')
        info=ne((out/name).read_bytes())
        inventory[name]=info
        print(name,info['module'],info['bytes'],info['sha256'])
    dll=inventory['IPX286.DLL']
    if not dll['dll'] or dll['module']!='IPX286' or not set(dll['imports'])<={'KERNEL','USER','TOOLHELP','GDI'}:
        raise ValueError(dll)
    required='IPX286VERSION IPXINITIALIZE IPXOPENSOCKET IPXCLOSESOCKET IPXGETINTERNETWORKADDRESS IPXGETLOCALTARGET IPXSENDPACKET IPXLISTENFORPACKET IPXCANCELEVENT IPXRELINQUISHCONTROL IPXYIELD IPXGETMAXPACKETSIZE IPX286SHUTDOWN R5TERMINATE R5QUERY WEP'
    if set(required.split())-set(dll['exports']):raise ValueError(dll)
    (out/'NE.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('watcom',type=Path)
    parser.add_argument('output',type=Path)
    p=parser.parse_args()
    build(p.watcom,p.output)
