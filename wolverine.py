"""Make a private FAT12 disk from the original Microsoft TCP/IP-32 3.11b update."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import io
import json
import re
from floppies import GEOMETRY, floppy, read_floppy, sha

SOURCE = "50c4a4b5230725ce2693038b132777160d6de61891c834546747afae1cc78631"

def make(source, out):
    raw = source.read_bytes()
    if sha(raw) != SOURCE:
        raise ValueError("Expected the pinned 690031-byte English TCP32B.EXE")
    with ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist()) != 31 or z.testzip() is not None:
            raise ValueError("Unexpected source")
        files = {}
        for entry in z.infolist():
            if not re.fullmatch(r"[A-Z0-9]{1,8}(\.[A-Z0-9]{1,3})?",entry.filename):
                raise ValueError(entry.filename)
            files[entry.filename] = z.read(entry)
    if b'Microsoft TCP/IP-32 3.11b' not in files['OEMSETUP.INF']:
        raise ValueError('Not Wolverine 3.11b')
    disk = floppy(GEOMETRY[1440],1,files)
    root = 19*512
    disk[43:54] = disk[root:root+11] = b'TCP32B     '
    out.mkdir(exist_ok=False)
    p = out/'TCP32B.IMG'
    p.write_bytes(disk)
    image,label,contents = read_floppy(p)
    if image != disk or label != 'TCP32B' or dict(contents) != files:
        raise ValueError('Bad floppy')
    (out/'FILES.json').write_text(json.dumps({q:sha(b) for q,b in files.items()},indent=2),encoding='ascii')
    (out/'SHA256SUMS.txt').write_bytes(''.join(sha(q.read_bytes())+'  '+q.name+'\n' for q in sorted(out.iterdir())).encode())
    print(len(files),sha(disk))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tcp32b',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    make(a.tcp32b,a.output)
