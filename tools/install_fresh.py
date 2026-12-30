"""Build a new private Standard/286 desktop from exact, user-owned originals.

No prepared guest disk, ROM, account, mailbox or Microsoft payload is included.
The generated disk still needs the original DOS SYS utility, run in the guest.
This desktop stage does not install or certify network/Mail/Schedule+ services.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from core_component_assembly import prepare
from fat16 import build, read
from fat12_szdd import read_floppy

HERE = Path(__file__).resolve().parent
DOS_IMAGE_SHA256 = 'b88030401122d234ea6aafba3cfed7de2b7b1782700a67be5498edca6f9fec5d'
PROFILE_ORIGINALS = {
    'WIN.SRC': '97b35f28346ef09febb121cbf2b716423e16722390b42cd1b1c2ecd6c58c2225',
    'CONTROL.SRC': '35d14dcd836a4267252dd470f15a96c85027de32e75ba24ad8e5d1863da39597',
}
sha = lambda b: hashlib.sha256(b).hexdigest()

SYSTEM_INI = '''[boot]
shell=progman.exe
display.drv=vga.drv
system.drv=system.drv
comm.drv=comm.drv
network.drv=
oemfonts.fon=vgaoem.fon
fonts.fon=vgasys.fon
fixedfon.fon=vgafix.fon
286grabber=vgacolor.2gr
386grabber=vga.3gr
mouse.drv=nomouse.drv
keyboard.drv=keyboard.drv
sound.drv=mmsound.drv
language.dll=langeng.dll
taskman.exe=taskman.exe
drivers=mmsystem.dll
[keyboard]
type=4
subtype=0
keyboard.dll=kbdus.dll
oemansi.bin=
[standard]
[NonWindowsApp]
[drivers]
timer=timer.drv
[Network]
winnet=nonet
multinet=nonet
'''.replace('\n', '\r\n').encode('ascii')


def system_floppy(original, dos):
    """Keep original DOS boot code/SYS; make only our finite setup batch."""
    files = {name: dos[name] for name in ('IO.SYS', 'MSDOS.SYS', 'COMMAND.COM', 'SYS.COM')}
    files['CONFIG.SYS'] = b'FILES=30\r\nBUFFERS=10\r\nSHELL=A:\\COMMAND.COM A:\\ /E:512 /P\r\n'
    files['AUTOEXEC.BAT'] = (
        b'@ECHO OFF\r\nA:\\SYS.COM C:\r\nIF ERRORLEVEL 1 GOTO BAD\r\n'
        b'ECHO ORIGINAL_SYS_OK>C:\\FSYS.OK\r\nECHO Remove floppy and restart from hard disk.\r\nGOTO END\r\n'
        b':BAD\r\nECHO ORIGINAL_SYS_FAILED>C:\\FSYS.BAD\r\n:END\r\n')
    image = bytearray(len(original))
    image[:512] = original[:512]
    fat = bytearray(9 * 512)
    fat[:3] = b'\xf0\xff\xff'
    cluster = 2

    def setfat(c, value):
        at = c * 3 // 2
        word = int.from_bytes(fat[at:at + 2], 'little')
        word = (word & 15) | (value << 4) if c & 1 else (word & 0xf000) | value
        fat[at:at + 2] = word.to_bytes(2, 'little')

    for index, (name, data) in enumerate(files.items()):
        first = cluster
        count = (len(data) + 511) // 512
        for j in range(count):
            at = (33 + cluster - 2) * 512
            chunk = data[j * 512:(j + 1) * 512]
            image[at:at + len(chunk)] = chunk
            setfat(cluster, 0xfff if j == count - 1 else cluster + 1)
            cluster += 1
        stem, ext = name.split('.')
        entry = struct.pack('<11sB10sHHHI', (stem.ljust(8) + ext.ljust(3)).encode('ascii'),
                            7 if name in ('IO.SYS', 'MSDOS.SYS') else 32,
                            bytes(10), 0, 0, first, len(data))
        image[19 * 512 + index * 32:19 * 512 + (index + 1) * 32] = entry
    image[512:10 * 512] = fat
    image[10 * 512:19 * 512] = fat
    return bytes(image), files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wfw311', type=Path, required=True)
    p.add_argument('--windows311', type=Path, required=True)
    p.add_argument('--wg1049', type=Path, required=True)
    p.add_argument('--msclient', type=Path, required=True)
    p.add_argument('--freedos-share', type=Path, required=True)
    p.add_argument('--dos622-disk1', type=Path, required=True)
    p.add_argument('--nasm', type=Path, required=True)
    p.add_argument('--watcom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    roots = {k: v.resolve(strict=True) for k, v in {
        'en': a.wfw311, 'win311-en': a.windows311, 'wg1049': a.wg1049,
        'msclient': a.msclient, 'freedos-share': a.freedos_share}.items()}
    if not all(v.is_dir() for v in roots.values()):
        p.error('Media roots must be directories containing expanded originals')
    target = a.output.resolve()
    original_path = a.dos622_disk1.resolve(strict=True)
    inputs = list(roots.values()) + [original_path, HERE]
    if target.exists():
        raise FileExistsError('Output must be new; never overwrite an installation')
    if any(target.is_relative_to(root) or root.is_relative_to(target) for root in inputs):
        raise ValueError('Output must be separate from originals and installer tools')
    if not target.parent.is_dir():
        raise FileNotFoundError('Create the output parent explicitly')
    recipe_bytes = (HERE / 'COMPONENT-RECIPE.json').read_bytes()
    recipe = json.loads(recipe_bytes)
    components, patch_proof = prepare(recipe, roots)
    if len(components) != 615:
        raise ValueError('Unexpected qualified component set')
    for name, expected in PROFILE_ORIGINALS.items():
        if sha((roots['en'] / name).read_bytes()) != expected:
            raise ValueError('Wrong original profile template: ' + name)
    original, label, rows = read_floppy(original_path)
    if sha(original) != DOS_IMAGE_SHA256 or len(original) != 1474560:
        raise ValueError('Wrong DOS edition/disk; see required-media documentation')
    dos = dict(rows)
    with tempfile.TemporaryDirectory(prefix='std286-mbr-') as work:
        mbr_path = Path(work) / 'mbr.bin'
        subprocess.run([str(a.nasm.resolve(strict=True)), '-f', 'bin', '-Wall',
                        '-o', str(mbr_path), str(HERE / 'mbr.asm')],
                       check=True, capture_output=True, timeout=30)
        mbr = mbr_path.read_bytes()
        toolchain = a.watcom.resolve(strict=True)
        environment = dict(os.environ)
        environment.update(WATCOM=str(toolchain),
                           INCLUDE=str(toolchain / 'h') + ';' + str(toolchain / 'h/win'))
        environment['PATH'] = str(toolchain / 'binnt64') + os.pathsep + environment.get('PATH', '')
        helper_path = Path(work) / 'GRPINIT.EXE'
        (Path(work) / 'GRPINIT.C').write_bytes((HERE / 'GRPINIT.C').read_bytes())
        compile_result = subprocess.run(
            [str(toolchain / 'binnt64/wcl.exe'), '-bt=windows', '-l=windows',
             '-ml', '-2', '-w4', '-we', '-fe=GRPINIT.EXE',
             'GRPINIT.C', 'ddeml.lib'],
            cwd=work, env=environment, capture_output=True, timeout=90)
        if compile_result.returncode:
            raise RuntimeError((compile_result.stdout + compile_result.stderr).decode(errors='replace'))
        helper = helper_path.read_bytes()
    win = (roots['en'] / 'WIN.SRC').read_bytes()
    if win.count(b'SetupWin=1') != 1 or win.count(b'run=') != 1:
        raise ValueError('Unexpected original WIN.SRC')
    # Only our first-profile shell initializer runs; no test observer/profile copy.
    win = win.replace(b'SetupWin=1', b'SetupWin=0').replace(b'run=', b'run=C:\\GRPINIT.EXE')
    files = dict(components)
    files.update({name: dos[name] for name in ('IO.SYS', 'MSDOS.SYS', 'COMMAND.COM')})
    files.update({
        'CONFIG.SYS': b'DEVICE=C:\\WINDOWS\\HIMEM.SYS\r\nDOS=LOW\r\nFILES=60\r\nBUFFERS=10\r\nLASTDRIVE=Z\r\nSHELL=C:\\COMMAND.COM C:\\ /E:1024 /P\r\n',
        'AUTOEXEC.BAT': b'@ECHO OFF\r\nPATH C:\\WINDOWS;C:\\WINDOWS\\SYSTEM;C:\\NET;C:\\\r\nSET TEMP=C:\\TEMP\r\nDATE 12-09-1994\r\nTIME 09:00:00\r\nVER>C:\\FBOOT.LOG\r\nC:\r\nCD \\WINDOWS\r\nECHO WINDOWS_BEGIN>>C:\\FBOOT.LOG\r\nWIN /S\r\nECHO WINDOWS_RETURNED>>C:\\FBOOT.LOG\r\n',
        'WINDOWS/SYSTEM.INI': SYSTEM_INI,
        'WINDOWS/WIN.INI': win,
        'WINDOWS/CONTROL.INI': (roots['en'] / 'CONTROL.SRC').read_bytes(),
        'WINDOWS/PROGMAN.INI': b'[Settings]\r\n[Groups]\r\n',
        'TEMP/README.TXT': b'New installation temporary directory.\r\n',
        'GRPINIT.EXE': helper,
    })
    disk, layout = build(files, mbr)
    if read(disk) != files:
        raise ValueError('Independent FAT16 reconstruction mismatch')
    floppy, floppy_files = system_floppy(original, dos)
    manifest = [dict(path=name, bytes=len(data), sha256=sha(data))
                for name, data in sorted(files.items())]
    receipt = dict(format='std286-fresh-desktop-inputs-v1',
                   utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   recipe_sha256=sha(recipe_bytes), source_DOS_sha256=sha(original),
                   components=615, prepared_disks_used=0,
                   disk_sha256=sha(disk), floppy_sha256=sha(floppy),
                   files=manifest, layout=layout, component_patch_proofs=patch_proof,
                   original_SYS_has_run=False, native_boot_verified=False,
                   network_initialized=False, RC_approved=False)
    target.mkdir(exist_ok=False)
    for name, data in [('desktop-unsystem.img', disk), ('dos622-sys.img', floppy)]:
        with (target / name).open('xb') as out:
            out.write(data)
        if (target / name).read_bytes() != data:
            raise ValueError('Output readback mismatch: ' + name)
    if dict(read_floppy(target / 'dos622-sys.img')[2]) != floppy_files:
        raise ValueError('Independent generated FAT12 verification failed')
    (target / 'INSTALL-INPUTS.json').write_text(json.dumps(receipt, indent=2), encoding='utf8')
    (target / 'GRPINIT-BUILD.log').write_bytes(compile_result.stdout + compile_result.stderr)
    print(json.dumps(dict(PASS=True, output=str(target), components=615,
                         disk_sha256=sha(disk), prepared_disks_used=0,
                         native_boot_verified=False, RC_approved=False)))


if __name__ == '__main__':
    main()
