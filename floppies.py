"""Generate personal R5 desktop distribution disks. Never writes devices."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from build import ROOT, sha, read, verify, manifest, R5
from fat16 import short
from fat12_szdd import read_floppy

# sectors, sectors/track, sectors/cluster, root entries, FAT sectors, media type
GEOMETRY = {1440: (2880, 18, 1, 224, 9, 0xf0),
            1200: (2400, 15, 1, 224, 7, 0xf9),
            720: (1440, 9, 2, 112, 3, 0xf9)}
SEED = "27584ab7a593be50416f36eec566f33a9daeed72525981929c7c9e8ca9ab5133"


def payload(image):
    if sha(image) != SEED:
        raise ValueError("Use the clean desktop R5 image before SYS and first boot")
    data = read(image)
    verify(data, {**manifest(), **R5["updated"]})
    items = {p: b for p, b in data.items() if "/" in p or p == "GRPINIT.EXE"}
    items["CONFIG.R5"] = b"DEVICE=C:\\WINDOWS\\HIMEM.SYS\r\nFILES=60\r\nBUFFERS=10\r\nLASTDRIVE=Z\r\n"
    items["WFW.BAT"] = (b"@ECHO OFF\r\nC:\r\nCD \\WINDOWS\r\nSET TEMP=C:\\TEMP\r\n"
                        b"PATH C:\\WINDOWS;C:\\WINDOWS\\SYSTEM;C:\\NET;C:\\DOS;C:\\\r\nWIN /S\r\n")
    assert len(items) == 623
    assert all(re.fullmatch(r"[A-Z0-9_&.-]+(/[A-Z0-9_&.-]+)*", p) for p in items)
    return items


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


def installer(vols, items, watcom, nasm):
    def quoted(s):
        return json.dumps(s.replace("/", "\\"))
    lines = ["#define VOLUMES %d" % len(vols), "static File files[]={"]
    ends = []
    for name, paths in vols.items():
        for path in paths:
            data = items[path]
            lines.append("{%s,%dUL,0x%08xUL}," % (quoted("C:/" + path), len(data), zlib.crc32(data)))
        ends.append(sum(map(len, list(vols.values())[:len(ends)+1])))
    lines += ["};", "static word ends[]={" + ",".join(map(str, ends)) + "};",
              "static char *volumes[]={" + ",".join(quoted("A:/"+v) for v in vols) + "};",
              "static char *labels[]={" + ",".join(quoted(v+"$") for v in vols) + "};"]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "files.h").write_bytes(("\n".join(lines) + "\n").encode())
        for name in ["start.asm", "install.c", "upgrade.h"]:
            shutil.copyfile(ROOT / "floppy" / name, work / name)
        nt = watcom.resolve() / "binnt64"
        env = dict(os.environ, WATCOM=str(watcom.resolve()))
        for cmd in [[nasm.resolve(), "-f", "obj", "start.asm"],
                    [nt / "wcc.exe", "-q", "-bt=dos", "-ms", "-2", "-s", "-os", "-zl", "install.c"],
                    [nt / "wlink.exe", "format", "dos", "option", "quiet", "name", "install.exe",
                     "file", "start.obj,install.obj"]]:
            subprocess.run(cmd, cwd=work, env=env, check=True)
        return (work / "install.exe").read_bytes()


def standard_alias(win):
    """Route the existing /2 comparison to the pinned R5 /S handler."""
    if sha(win) != "542940672fb9ba2185bc7a32a52ec4a6ba496199ab533eaa92ebc68862a20ddc":
        raise ValueError("Expected original R5 WIN.COM")
    if win[0x268b:0x26a5] != bytes.fromhex("3c737506e95cf39090904eac3c327506b8c71ae9e1003c33750d"):
        raise ValueError("Unexpected command parser")
    dest = 0x2692 + struct.unpack_from("<h",win,0x2690)[0]
    assert dest == 0x19ee
    branch = b"\xe9" + struct.pack("<h",dest-0x269e) + b"\x90"*3
    return win[:0x269b] + branch + win[0x26a1:]

def generate(args):
    items = payload(args.disk.read_bytes())
    if not (b'systemstart=chimes.wav' in items['WINDOWS/WIN.INI'].lower()
            and b'beep=yes' in items['WINDOWS/WIN.INI'].lower()
            and items['WINDOWS/SYSTEM/SNDBLST2.DRV']
            and sha(items['WINDOWS/SYSTEM/CHIMES.WAV']) ==
            '84798041819704f56ec141ecf2cdc12b95eb8b2c5b4315ba84cab89b820e6060'):
        raise ValueError("Missing R5 startup sound or driver")
    if not args.original_switches:
        items["WINDOWS/WIN.COM"] = standard_alias(items["WINDOWS/WIN.COM"])
    geometry = GEOMETRY[args.size]
    sec, _, spc, entries, fat, _ = geometry
    capacity = (sec - 1 - 2 * fat - entries // 16) // spc * spc * 512
    packed = {p: zlib.compress(b, 9)[2:-4] for p, b in items.items()}
    bins = [[]]
    free = [capacity - 49152]
    for p in sorted(packed, key=lambda p: (-len(packed[p]), p)):
        n = len(packed[p])
        assert n <= capacity
        if max(free) < n:
            bins.append([])
            free.append(capacity)
        i = next(i for i, remaining in enumerate(free) if remaining >= n)
        free[i] -= n
        bins[i].append(p)
    vols = {"R5D%02d.PAK" % i: paths for i, paths in enumerate(bins, 1)}
    exe = installer(vols, items, args.watcom, args.nasm)
    assert len(exe) <= 49152
    out = args.output
    out.mkdir(exist_ok=False)
    sums = []
    recovered = {}
    for i, (name, paths) in enumerate(vols.items(), 1):
        files = {"INSTALL.EXE": exe} if i == 1 else {}
        files[name] = b"".join(packed[p] for p in paths)
        # Append host tools after the original files, retaining their clusters.
        if i == 1:
            files["PAIRLAB.PY"] = (ROOT / "bench" / "pairlab.py").read_bytes()
            note = (ROOT / "floppy" / "RED55.TXT").read_text(encoding="ascii")
            files["RED55.TXT"] = note.replace("\n", "\r\n").encode("ascii")
            note = (ROOT / "floppy" / "UPGRADE.TXT").read_text(encoding="ascii")
            files["UPGRADE.TXT"] = note.replace("\n", "\r\n").encode("ascii")
            note = (ROOT / "floppy" / "SOUND.TXT").read_text(encoding="ascii")
            files["SOUND.TXT"] = note.replace("\n", "\r\n").encode("ascii")
            cluster = spc * 512
            if sum((len(b) + cluster - 1) // cluster * cluster for b in files.values()) > capacity:
                raise ValueError("Host files exceed the first disk's free clusters")
        dest = out / ("WFW%02d.IMG" % i)
        dest.write_bytes(floppy(geometry, i, files))
        raw, label, rows = read_floppy(dest)
        assert dict(rows) == files and label == "WFW286D%02d" % i
        data = dict(rows)[name]
        for p in paths:
            stream = zlib.decompressobj(-15)
            recovered[p] = stream.decompress(data)
            assert stream.eof
            data = stream.unused_data
        assert not data
        sums.append(sha(raw) + "  " + dest.name)
    assert recovered == items
    (out / "SHA256SUMS.txt").write_bytes(("\n".join(sums)+"\n").encode())
    (out / "FILES.json").write_text(json.dumps(
        dict(volumes=vols, files={p: sha(b) for p, b in items.items()}), indent=2), encoding="ascii")
    print(args.size, "KiB:", len(vols), "disks,", len(items), "files verified, installer bytes:", len(exe))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disk", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=int, choices=GEOMETRY, default=1440)
    parser.add_argument("--watcom", type=Path, required=True)
    parser.add_argument("--nasm", type=Path, required=True)
    parser.add_argument("--original-switches",action="store_true",help="Keep the original WIN.COM switches without /2, retaining the S3 installer")
    generate(parser.parse_args())
