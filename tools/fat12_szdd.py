"""Read FAT12 floppy images and decode SZDD; never execute guest code."""
from pathlib import Path
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT.parent / 'Microsoft Windows 3.1 [Spanish] (3.5-1.44mb)'

def u16(b, p): return struct.unpack_from('<H', b, p)[0]
def u32(b, p): return struct.unpack_from('<I', b, p)[0]
def sha(b): return hashlib.sha256(b).hexdigest()

def szdd(b):
    assert b[:8] == b'SZDD\x88\xf0\x27\x33', b[:8]
    assert b[8] == 0x41, ('Unsupported SZDD method', b[8])
    wanted = u32(b, 10)
    assert wanted < 16 * 1024 * 1024
    ring = bytearray(b' ' * 4096)
    pos, at, out = 4096 - 16, 14, bytearray()
    while len(out) < wanted:
        flags = b[at]
        at += 1
        for bit in range(8):
            if len(out) >= wanted: break
            if flags & (1 << bit):
                value = b[at]
                at += 1
                out.append(value)
                ring[pos] = value
                pos = (pos + 1) & 4095
            else:
                lo, hi = b[at:at+2]
                at += 2
                source = lo | ((hi & 0xf0) << 4)
                length = (hi & 15) + 3
                for n in range(length):
                    value = ring[(source + n) & 4095]
                    out.append(value)
                    ring[pos] = value
                    pos = (pos + 1) & 4095
    assert len(out) == wanted, (len(out), wanted)
    return bytes(out)

def read_floppy(path):
    b = path.read_bytes()
    sector, spc, reserved, nfats = u16(b, 11), b[13], u16(b, 14), b[16]
    entries, sectors, fat_sectors = u16(b, 17), u16(b, 19), u16(b, 22)
    assert sector == 512 and spc > 0 and nfats == 2
    assert sectors * sector == len(b)
    fat_start = reserved * sector
    fat_size = fat_sectors * sector
    fat = b[fat_start:fat_start+fat_size]
    assert fat == b[fat_start+fat_size:fat_start+2*fat_size], 'FAT copies differ'
    root_start = (reserved + nfats * fat_sectors) * sector
    data_start = root_start + ((entries * 32 + sector - 1) // sector) * sector
    cluster_bytes = sector * spc
    def chain(cluster):
        seen, out = set(), bytearray()
        while cluster < 0xff8:
            assert 2 <= cluster < 0xff0 and cluster not in seen, cluster
            seen.add(cluster)
            start = data_start + (cluster - 2) * cluster_bytes
            assert start + cluster_bytes <= len(b)
            out.extend(b[start:start+cluster_bytes])
            packed = u16(fat, cluster * 3 // 2)
            cluster = ((packed >> 4) if cluster & 1 else packed) & 0xfff
        return out
    files, label = [], ''
    def directory(data, parent=''):
        nonlocal label
        for at in range(0, len(data), 32):
            item = data[at:at+32]
            if not item or item[0] == 0: break
            if item[0] == 0xe5 or item[11] == 0x0f: continue
            stem = item[:8].decode('cp437').rstrip()
            ext = item[8:11].decode('cp437').rstrip()
            name = stem + ('.' + ext if ext else '')
            if name in ('.', '..'): continue
            if item[11] & 8:
                label = item[:11].decode('cp437').rstrip()
                continue
            assert '/' not in name and '\\' not in name and ':' not in name
            cluster, size = u16(item, 26), u32(item, 28)
            if item[11] & 16:
                directory(chain(cluster), parent + name + '/')
            else:
                payload = bytes(chain(cluster))[:size] if size else b''
                assert len(payload) == size
                files.append((parent + name, payload))
    directory(b[root_start:root_start+entries*32])
    return b, label, files

def main():
    inventory, expanded_seen, disks = [], {}, []
    for image in sorted(MEDIA.glob('disk*.img')):
        b, label, files = read_floppy(image)
        disks.append({'file':image.name, 'sha256':sha(b), 'label':label, 'files':len(files), 'fat_copies_match':True})
        for name, payload in files:
            dest = ROOT / 'raw' / image.stem / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists(): assert dest.read_bytes() == payload
            else: dest.write_bytes(payload)
            expanded_name, content, compression = name, payload, 'none'
            if payload.startswith(b'SZDD\x88\xf0\x27\x33'):
                content, compression = szdd(payload), 'SZDD-A'
                missing = chr(payload[9])
                if missing != '\x00' and name.endswith('_'):
                    expanded_name = name[:-1] + missing.upper()
            elif payload.startswith(b'KWAJ'):
                raise ValueError('Unsupported KWAJ: ' + name)
            dest2 = ROOT / 'expanded' / expanded_name
            dest2.parent.mkdir(parents=True, exist_ok=True)
            if dest2.exists(): assert dest2.read_bytes() == content, ('Divergent duplicate', name)
            else: dest2.write_bytes(content)
            expanded_seen.setdefault(expanded_name, []).append(image.stem)
            inventory.append({'disk':image.name, 'name':name, 'bytes':len(payload), 'sha256':sha(payload), 'compression':compression, 'expanded_name':expanded_name, 'expanded_bytes':len(content), 'expanded_sha256':sha(content)})
    (ROOT/'media-inventory.json').write_text(json.dumps({'disks':disks,'files':inventory},indent=2),encoding='utf-8')
    print(json.dumps({'disks':len(disks),'files':len(inventory),'expanded_unique':len(expanded_seen),'compressed':sum(x['compression']!='none' for x in inventory)},indent=2))
    print('\n'.join(f'{p.name:16} {p.stat().st_size:8}' for p in sorted((ROOT/'expanded').glob('*')) if p.suffix.upper() in ('.EXE','.DRV','.386','.DLL')))

if __name__ == '__main__': main()
