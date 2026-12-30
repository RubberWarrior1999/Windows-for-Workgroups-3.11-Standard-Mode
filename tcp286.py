"""Build a separate, optional TCP/IP disk for a private 286 lab, from local MS Client media."""
import argparse
import hashlib
import ipaddress
import json
import os
import subprocess
import tempfile
from pathlib import Path
from floppies import GEOMETRY, floppy, read_floppy
from fat12_szdd import szdd

ROOT = Path(__file__).resolve().parent
COMPRESSED = (
    "PROTMAN.DOS PROTMAN.EXE NE2000.DOS NEMM.DOS TCPDRV.DOS TCPTSR.EXE "
    "TINYRFC.EXE NMTSR.EXE EMSBFR.EXE SOCKETS.EXE PING.EXE IPCONFIG.EXE "
    "WINSOCK.DLL WIN_SOCK.DLL WSOCKETS.DLL DNR.EXE WSAHDAPP.EXE"
).split()
RAW = "NETBIND.COM TCPUTILS.INI HOSTS LMHOSTS NETWORKS PROTOCOL SERVICES".split()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def dos(text):
    return (text.strip().replace("\r\n","\n").replace("\n","\r\n")+"\r\n").encode("ascii")

def protocol(ip, irq, port):
    addr = str(ipaddress.IPv4Address(ip)).replace(".", " ")
    return dos(f"""
[network.setup]
version=0x3110
netcard=ms$ne2000,1,MS$NE2000,1
transport=tcpip,TCPIP_XIF
lana0=ms$ne2000,1,tcpip

[protman]
DriverName=PROTMAN$

[MS$NE2000]
DriverName=MS2000$
IOBASE=0x{port:X}
INTERRUPT={irq}

[TCPIP_XIF]
DriverName=TCPIP$
BINDINGS=MS$NE2000
LANABASE=0
DisableDHCP=1
IPAddress0={addr}
SubNetMask0=255 255 255 0
NBSessions=4
""")

def contents(sources, irq=3, port=0x300, nasm="nasm"):
    if irq not in (3,4,5,9,10,11,12,15) or port not in range(0x280,0x381,0x20):
        raise ValueError("Check IRQ and NE2000 I/O base")
    pins = json.loads((ROOT/'tools/MSCLIENT-SETUP-SOURCES.json').read_bytes())
    files = {}
    for name in RAW + COMPRESSED:
        source = name if name in RAW else name[:-1]+'_'
        data = sources[source]
        if digest(data) != pins[source]['sha256'] or len(data) != pins[source]['bytes']:
            raise ValueError("Different Microsoft Network Client source: "+source)
        files[name] = data if name in RAW else szdd(data)
    files["NODEA.INI"] = protocol("192.0.2.1", irq, port)
    files["NODEB.INI"] = protocol("192.0.2.2", irq, port)
    config = files.pop("TCPUTILS.INI")
    for node in "AB":
        files["UTIL"+node+".INI"] = config.replace(
            b"drivername=GLOBAL$\r\n",
            b"drivername=GLOBAL$\r\nhostname=RNODE"+node.encode()+b"\r\nnetfiles=C:\\TCP286\r\n")
    with tempfile.TemporaryDirectory() as scratch:
        binary = Path(scratch)/"CPU386.COM"
        subprocess.run([str(nasm),"-f","bin",str(ROOT/"floppy/CPU386.ASM"),"-o",str(binary)],check=True)
        files["CPU386.COM"] = binary.read_bytes()
    files["WIN.BAT"] = dos((ROOT/"floppy/WIN.BAT").read_text(encoding="ascii"))
    files["AUTO.TCP"] = dos(r"""
@ECHO OFF
SET TEMP=C:\TEMP
IF "%CONFIG%"=="STD286" CALL C:\TCP286\TCPON.BAT
C:
CD \
PATH C:\TCP286\MODE;%PATH%
""")
    files["CONFIG.TCP"] = dos(r"""
[menu]
menuitem=STD286,Windows Standard 286 - TCP/IP
menuitem=PLAIN,DOS without TCP/IP
menudefault=STD286,3
[common]
DEVICE=C:\WINDOWS\HIMEM.SYS
DOS=HIGH
FILES=60
BUFFERS=10
LASTDRIVE=Z
[PLAIN]
[STD286]
DEVICE=C:\TCP286\PROTMAN.DOS /I:C:\TCP286
DEVICE=C:\TCP286\NE2000.DOS
DEVICE=C:\TCP286\NEMM.DOS
DEVICE=C:\TCP286\TCPDRV.DOS /I:C:\TCP286
""")
    files["TCPON.BAT"] = dos(r"""
@ECHO OFF
C:
CD \TCP286
PATH C:\TCP286;C:\WINDOWS;C:\WINDOWS\SYSTEM;C:\DOS;C:\
SET TEMP=C:\TEMP
SET TCPHELP=C:\TCP286
SET TCP286=
NETBIND
IF ERRORLEVEL 1 GOTO FAIL
TCPTSR
IF ERRORLEVEL 1 GOTO FAIL
TINYRFC
IF ERRORLEVEL 1 GOTO FAIL
NMTSR
IF ERRORLEVEL 1 GOTO FAIL
EMSBFR
IF ERRORLEVEL 1 GOTO FAIL
SOCKETS
IF ERRORLEVEL 1 GOTO FAIL
SET TCP286=READY
ECHO TCP286_READY
GOTO END
:FAIL
ECHO TCP286_FAILED - Check drivers, memory and PROTOCOL.INI. Reboot DOS.
:END
""")
    lines = [r"@ECHO OFF", r'IF "%1"=="A" GOTO BEGIN',r'IF "%1"=="B" GOTO BEGIN',
             r'IF "%1"=="a" GOTO BEGIN',r'IF "%1"=="b" GOTO BEGIN',
             r"ECHO Use A:\TCPSET A or A:\TCPSET B from a clean DOS prompt.","GOTO END",
             ":BEGIN",r"IF EXIST C:\TCP286\NUL GOTO USED",r"IF EXIST C:\TCP286 GOTO USED",
             r"IF NOT EXIST C:\WINDOWS\WIN.COM GOTO REQ",r"IF NOT EXIST C:\WINDOWS\HIMEM.SYS GOTO REQ",
             r"MD C:\TCP286",r"IF NOT EXIST C:\TCP286\NUL GOTO FAIL"]
    lines.extend([r"MD C:\TCP286\MODE",r"IF NOT EXIST C:\TCP286\MODE\NUL GOTO FAIL",
                  r"COPY /B /V A:\WIN.BAT C:\TCP286\MODE\WIN.BAT >NUL","IF ERRORLEVEL 1 GOTO FAIL"])
    for name in sorted(set(files)-{"WIN.BAT"}):
        lines.extend([fr"COPY /B /V A:\{name} C:\TCP286\{name} >NUL","IF ERRORLEVEL 1 GOTO FAIL"])
    lines.extend([r"COPY /B /V A:\NODE%1.INI C:\TCP286\PROTOCOL.INI >NUL","IF ERRORLEVEL 1 GOTO FAIL",
        r"COPY /B /V A:\UTIL%1.INI C:\TCP286\TCPUTILS.INI >NUL","IF ERRORLEVEL 1 GOTO FAIL",
        r"ECHO TCP286_INSTALLED. DOS startup unchanged. Read A:\TCP286.TXT.","GOTO END",
        ":REQ","ECHO Install R5 first.","GOTO END",":USED",r"ECHO C:\TCP286 already exists. Nothing changed.","GOTO END",
        ":FAIL","ECHO Copy incomplete. Do not activate. Check free space and media.",":END"])
    files["TCPSET.BAT"] = dos("\n".join(lines))
    files["TCP286.TXT"] = dos((ROOT/"floppy/TCP286.TXT").read_text(encoding='ascii'))
    return files

def make(sources, out, irq=3, port=0x300, size=1440, nasm="nasm", watcom=None):
    files = contents(sources, irq, port, nasm)
    if watcom:
        wc = Path(watcom).resolve(strict=True)
        env = dict(os.environ, WATCOM=str(wc), INCLUDE=str(wc/"h")+";"+str(wc/"h/win"))
        env["PATH"] = str(wc/"binnt64")+";"+env["PATH"]
        with tempfile.TemporaryDirectory() as scratch:
            src = Path(scratch)/"WEB286.C"
            src.write_bytes((ROOT/"bench/WEB286.C").read_bytes())
            subprocess.run([wc/"binnt64/wcl.exe", "-q","-bt=windows","-l=windows","-ml",
                            "-2","-w4","-we","-fe=WEB286.EXE",src.name],
                           cwd=scratch,env=env,check=True)
            files["WEB286.EXE"] = (Path(scratch)/"WEB286.EXE").read_bytes()
            files["TCPSET.BAT"] = files["TCPSET.BAT"].replace(
                b"COPY /B /V A:\\NODE%1.INI",
                dos(r"""COPY /B /V A:\WEB286.EXE C:\TCP286\WEB286.EXE >NUL
IF ERRORLEVEL 1 GOTO FAIL""")+b"COPY /B /V A:\\NODE%1.INI")
    raw = bytearray(floppy(GEOMETRY[size], 1, files))
    root = (1 + 2 * GEOMETRY[size][4]) * 512
    raw[43:54] = raw[root:root+11] = b'TCP286     '
    out.mkdir(exist_ok=False)
    target = out/'TCP286.IMG'
    target.write_bytes(raw)
    _,label,rows = read_floppy(target)
    if label.strip() != "TCP286" or dict(rows) != files:
        raise ValueError("FAT12 verification failed")
    (out/'TCP286.TXT').write_bytes(files['TCP286.TXT'])
    (out/'FILES.json').write_text(json.dumps({k:digest(v)for k,v in files.items()},indent=2),encoding='ascii')
    sums = ''.join(digest(q.read_bytes())+'  '+q.name+'\n' for q in sorted(out.iterdir()))
    (out/'SHA256SUMS.txt').write_bytes(sums.encode())
    print(len(files), 'files', target, digest(raw))
    return files

if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("disk1",type=Path)
    p.add_argument("disk2",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--irq",type=int,default=3)
    p.add_argument("--nasm",default="nasm")
    p.add_argument("--watcom",type=Path,help="Include WEB286, the isolated HTTP demo")
    p.add_argument("--port",type=lambda v:int(v,0),default=0x300)
    p.add_argument("--size",type=int,choices=GEOMETRY,default=1440)
    a=p.parse_args()
    sources={}
    for folder in [a.disk1.resolve(strict=True),a.disk2.resolve(strict=True)]:
        if a.output.resolve().is_relative_to(folder):
            p.error("Use an output directory outside original media")
        for q in folder.iterdir():
            if q.is_file():
                name=q.name.upper()
                data=q.read_bytes()
                if sources.setdefault(name,data)!=data:
                    p.error("Conflicting file "+name)
    make(sources,a.output,a.irq,a.port,a.size,a.nasm,a.watcom)
