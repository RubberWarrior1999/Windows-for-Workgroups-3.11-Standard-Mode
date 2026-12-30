"""Prepare private FAT12 media from pre-existing, pinned Win16 client packages."""
from pathlib import Path
import argparse
import json
import re
from zipfile import ZipFile
from floppies import floppy, GEOMETRY, read_floppy, sha

def build(source, dest):
    pins = json.loads(Path(__file__).with_name("clients16.json").read_bytes())
    for name, digest in pins.items():
        if sha((source/name).read_bytes()) != digest:
            raise ValueError(name)
    dest.mkdir(exist_ok=False)
    def emit(label, files):
        disk = floppy(GEOMETRY[1440],1,files)
        root = 19*512
        disk[43:54] = disk[root:root+11] = label.ljust(11).encode("ascii")
        path = dest/(label+".IMG")
        path.write_bytes(disk)
        image, vol, entries = read_floppy(path)
        if disk!=image or vol!=label or dict(entries)!=files:
            raise ValueError("Readback error "+label)
        return dict(entries)
    def unpack(name):
        with ZipFile(source/name) as z:
            return {q.upper():z.read(q) for q in z.namelist()}
    ns = unpack("NS16-100.EXE")
    emit("NS10",ns)
    ns = unpack("n16e122.zip")
    disk2 = {}
    for name in re.findall(rb"(?m)^\s*2,\s*([\w.]+),",ns["SETUP.INF"]):
        q = name.decode().upper()
        if q not in ns:
            q = q[:-1]+"_"
        disk2[q] = ns.pop(q)
    if "OLE2.DL_" not in disk2 or "NETSCAPE.EX_" not in ns:
        raise ValueError("Netscape volume map")
    emit("NS122A",ns)
    emit("NS122B",disk2)
    names = "FILES.INF README.TXT LICENSE.TXT IESETUP.EXE INSTALL.LST INSTALL.BIN SETUP.INI IEW31_1.CAB"
    emit("IE20",{q:(source/q).read_bytes() for q in names.split()})
    data = (source/"dlful30f.exe").read_bytes()
    parts = []
    for i, offset in enumerate(range(0,len(data),1400000),1):
        name = "IE303.%03d"%i
        parts.append(emit("IE303D%d"%i,{name:data[offset:offset+1400000]})[name])
    if len(parts)!=4 or b"".join(parts)!=data:
        raise ValueError("IE 3.03 parts")
    emit("MIRC16",{"MIRC.EXE":(source/"MIRC.EXE").read_bytes()})
    (dest/"SHA256SUMS.txt").write_bytes("".join(
        sha(q.read_bytes())+"  "+q.name+"\n" for q in sorted(dest.glob("*.IMG"))).encode())

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("dest",type=Path)
    args=parser.parse_args()
    build(args.source,args.dest)
