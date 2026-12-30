"""Prepare original network setup or documented16bit configuration on a COPY.

Never parses/rewrites protected policy or mailbox formats. No credentials or
remote mappings are embedded. Close the source VM before using its disk.
"""
import argparse,datetime,hashlib,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
from fat16 import read
from fat12_szdd import read_floppy
from add_path import add_path
from replace_path import replace_path
from core_component_assembly import resolve_source
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()

def set_ini(data,section,key,value):
    lines=data.decode('ascii').splitlines();start=next((i for i,s in enumerate(lines)if s.strip().lower()=='['+section.lower()+']'),None)
    if start is None:lines+=['','['+section+']',key+'='+value]
    else:
        end=next((i for i in range(start+1,len(lines))if lines[i].strip().startswith('[')),len(lines))
        matches=[i for i in range(start+1,end)if '='in lines[i]and lines[i].partition('=')[0].strip().lower()==key.lower()]
        if len(matches)>1:raise ValueError('Ambiguous duplicate INI key')
        if matches:lines[matches[0]]=key+'='+value
        else:lines.insert(end,key+'='+value)
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=['setup-media','configure'])
    p.add_argument('--disk',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--msclient-disk1',type=Path)
    p.add_argument('--msclient-disk2',type=Path)
    p.add_argument('--wg1049',type=Path)
    p.add_argument('--dos622-disk2',type=Path)
    p.add_argument('--dos622-supplement',type=Path)
    a=p.parse_args();src=a.disk.resolve(strict=True);target=a.output.resolve()
    if target.exists():raise FileExistsError('Output must be new')
    if target==src or target.is_relative_to(HERE)or HERE.is_relative_to(target):raise ValueError('Output must be separate from input/tools')
    supplied=[x.resolve(strict=True)for x in[a.msclient_disk1,a.msclient_disk2,a.wg1049,a.dos622_disk2,a.dos622_supplement]if x is not None]
    if any(target.is_relative_to(x)or x.is_relative_to(target)for x in supplied):raise ValueError('Output overlaps original media')
    base=src.read_bytes();before=read(base);raw=base;changed=set();added=[]
    if a.phase=='setup-media':
        if not a.msclient_disk1 or not a.msclient_disk2:p.error('setup-media needs both original expanded compressed-source disks')
        if any(x in before for x in['NET/WFWSYS.CFG','NET/SHARES.PWL'])or any(x.startswith('NCSOURCE/')for x in before):raise ValueError('Fresh setup requires no previous private policy or source directory')
        pinned=json.loads((HERE/'MSCLIENT-SETUP-SOURCES.json').read_bytes());sources={}
        for directory in[a.msclient_disk1,a.msclient_disk2]:
            for file in directory.iterdir():
                if file.is_file():
                    name=file.name.upper();data=file.read_bytes()
                    if name in sources and sources[name]!=data:raise ValueError('Divergent original setup duplicate')
                    sources[name]=data
        if set(sources)!=set(pinned):raise ValueError('Wrong original setup file set')
        for name,data in sorted(sources.items()):
            if sha(data)!=pinned[name]['sha256']or len(data)!=pinned[name]['bytes']:raise ValueError('Wrong original setup content: '+name)
            raw=add_path(raw,'NCSOURCE/'+name,data);added.append('NCSOURCE/'+name)
        batch=b'@ECHO OFF\r\nPATH C:\\NCSOURCE;C:\\WINDOWS;C:\\WINDOWS\\SYSTEM;C:\\\r\nC:\r\nCD \\NCSOURCE\r\nSETUP\r\nECHO ORIGINAL_SETUP_RETURNED>C:\\NCSETUP.OK\r\nCD \\\r\n'
        raw=replace_path(raw,'AUTOEXEC.BAT',batch);changed.add('AUTOEXEC.BAT')
    else:
        if not all([a.wg1049,a.dos622_disk2,a.dos622_supplement]):p.error('configure needs WG1049 and originalDOS disk2/supplement')
        for name in['NET/WFWSYS.CFG','NET/SHARES.PWL','NET/SYSTEM.INI','NET/PROTOCOL.INI']:
            if not before.get(name):raise ValueError('Run original network setup first: '+name)
        ini=before['NET/SYSTEM.INI'];names=re.findall(rb'^\s*computername\s*=\s*([^\r\n]+)',ini,re.I|re.M)
        if len(names)!=1 or not re.fullmatch(rb'[A-Za-z0-9_-]{1,15}',names[0].strip()):raise ValueError('Ambiguous/unsupported original computer identity')
        computer=names[0].strip().decode('ascii')
        recipe=json.loads((HERE/'COMPONENT-RECIPE.json').read_bytes())
        for name in['NET.EXE','NET.MSG','NETH.MSG']:
            row=next(x for x in recipe['original_files']if x['path']=='NET/'+name)
            data=resolve_source(a.wg1049.resolve(strict=True),name,row['bytes'],row['sha256']);raw=replace_path(raw,'NET/'+name,data);changed.add('NET/'+name)
        for section,key,value in [('network','filesharing','yes'),('network','printsharing','yes'),('network','autologon','no'),('network','reconnect','no'),('network','lmlogon','0'),('network','logondomain',''),('network','autostart','full'),('network','preferredredir','full'),('network','maxconnections','4'),('network drivers','netcard','NE2000.DOS'),('network drivers','transport','ndishlp.sys,*netbeui'),('network drivers','devdir','C:\\NET'),('network drivers','LoadRMDrivers','yes')]:ini=set_ini(ini,section,key,value)
        raw=replace_path(raw,'NET/SYSTEM.INI',ini);changed.add('NET/SYSTEM.INI')
        proto=before['NET/PROTOCOL.INI'].decode('ascii').replace('\r','').replace('ms$nwlink','ms$netbeui').replace('MS$NWLINK','MS$NETBEUI').replace('nwlink$','netbeui$').replace('FRAME=ETHERNET_802.2\n','')
        if proto.count('[MS$NETBEUI]\n')!=1 or 'PRIORITY=MS$NDISHLP'not in proto:raise ValueError('Unsupported original protocol profile')
        proto=proto.replace('[MS$NETBEUI]\n','[MS$NETBEUI]\nSESSIONS=10\nNCBS=12\nLANABASE=0\n');raw=replace_path(raw,'NET/PROTOCOL.INI',proto.replace('\n','\r\n').encode());changed.add('NET/PROTOCOL.INI')
        system=before['WINDOWS/SYSTEM.INI']
        for section,key,value in [('boot','network.drv','msnet.drv'),('network drivers','devdir','C:\\NET'),('Network','ComputerName',computer)]:system=set_ini(system,section,key,value)
        raw=replace_path(raw,'WINDOWS/SYSTEM.INI',system);changed.add('WINDOWS/SYSTEM.INI')
        win=before['WINDOWS/WIN.INI']
        for section,key,value in [('windows','run',''),('windows','load','C:\\WINDOWS\\NETDDE.EXE'),('windows','Spooler','yes'),('windows','device','Generic / Text Only,TTY,LPT1:'),('devices','Generic / Text Only','TTY,LPT1:'),('PrinterPorts','Generic / Text Only','TTY,LPT1:,15,45'),('ports','LPT1:',''),('ports','LPT2:',''),('Network','PrintBanner','Simple')]:win=set_ini(win,section,key,value)
        raw=replace_path(raw,'WINDOWS/WIN.INI',win);changed.add('WINDOWS/WIN.INI')
        disk2,_,rows=read_floppy(a.dos622_disk2);supp,_,extra=read_floppy(a.dos622_supplement)
        if sha(disk2)!='e1d48a415495a17d65316d5328a91d7df0910fb1e42b0b07e7dbf8a4b4df305a'or sha(supp)!='774ea0611b5602133f7719339294eb6936d1256bb534733ecdd9c9de47e57090':raise ValueError('Wrong original DOS support media')
        for name,data in [('SHARE.EX_',dict(rows)['SHARE.EX_']),('EXPAND.EXE',dict(extra)['EXPAND.EXE']),('LAB/IDENTITY.TXT',('New own isolated share '+computer+'\r\n').encode())]:raw=add_path(raw,name,data);added.append(name)
        lines=['@ECHO OFF',r'PATH C:\NET;C:\WINDOWS;C:\WINDOWS\SYSTEM',r'SET TEMP=C:\TEMP','DATE 12-09-1994','TIME 09:00:00','C:',r'CD \NET',r'ECHO NETWORK_BEGIN>C:\NBOOT.LOG',r'IF EXIST C:\SHARE.EXE GOTO DOSSHARE',r'C:\EXPAND.EXE C:\SHARE.EX_ C:\SHARE.EXE', 'IF ERRORLEVEL 1 GOTO BAD',':DOSSHARE',r'C:\SHARE.EXE /F:4096 /L:64','IF ERRORLEVEL 1 GOTO BAD','NET START FULL /YES','IF ERRORLEVEL 1 GOTO BAD','NET START SERVER /YES','IF ERRORLEVEL 1 GOTO BAD','NET SHARE','IF ERRORLEVEL 1 GOTO BAD',r'CD \WINDOWS',r'ECHO WINDOWS_BEGIN>>C:\NBOOT.LOG','WIN /S',r'ECHO WINDOWS_RETURNED>>C:\NBOOT.LOG','GOTO END',':BAD',r'ECHO NETWORK_BOOT_FAIL>>C:\NBOOT.LOG',':END']
        raw=replace_path(raw,'AUTOEXEC.BAT',('\r\n'.join(lines)+'\r\n').encode());changed.add('AUTOEXEC.BAT')
    after=read(raw)
    if not all(after.get(k)==v for k,v in before.items()if k not in changed):raise ValueError('Unapproved input file mutation')
    if set(after)-set(before)!=set(added):raise ValueError('Unexpected added file set')
    target.mkdir(exist_ok=False);out=target/'network-stage.img';out.write_bytes(raw)
    if out.read_bytes()!=raw or src.read_bytes()!=base:raise ValueError('Readback/input preservation failed')
    report=dict(PASS=True,phase=a.phase,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_sha256=sha(base),output_sha256=sha(raw),changed=sorted(changed),added=added,protected_formats_edited=False,credentials_embedded=False,original_input_unchanged=True,native_verified=False,RC_approved=False)
    (target/'NETWORK-STAGE-INPUTS.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

if __name__=='__main__':main()
