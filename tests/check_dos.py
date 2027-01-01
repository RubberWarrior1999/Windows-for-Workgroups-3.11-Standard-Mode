"""Exercise our MZ installer with an in-memory subset of DOS INT 21h."""
from pathlib import Path
import argparse
import json
import struct
import sys
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR
from unicorn.x86_const import (UC_X86_REG_AX as AX, UC_X86_REG_BX as BX,
    UC_X86_REG_CX as CX, UC_X86_REG_DX as DX, UC_X86_REG_DS as DS,
    UC_X86_REG_CS as CS, UC_X86_REG_SP as SP, UC_X86_REG_SS as SS,
    UC_X86_REG_EFLAGS as FLAGS)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from floppies import read_floppy, sha
from check_upgrade import execute, check_audio


def exercise(directory, mode):
    manifest = json.loads((directory / "FILES.json").read_bytes())
    if mode in ("normal", "silent", "alternate"):
        keys = {"normal":"Y", "silent":"ANY", "alternate":"A4Y"}[mode]
        rc, files, _, count, _ = execute(directory, {}, keys)
        assert rc == 0 and count == len(manifest["volumes"])
        if mode != "silent":
            check_audio(files, *((240,7) if mode=="alternate" else (220,5)))
            files["WINDOWS/SYSTEM.INI"] = files.pop("WINDOWS/SYSTEM.S2")
        assert {k:sha(v) for k,v in files.items()} == manifest["files"]
        print(mode, "PASS", len(files), flush=True)
        return
    disks = [dict(read_floppy(p)[2]) for p in sorted(directory.glob("WFW*.IMG"))]
    exe = disks[0]["INSTALL.EXE"]
    if mode == "damage":
        bad = bytearray(disks[0]["R5D01.PAK"])
        bad[4] ^= 1
        disks[0]["R5D01.PAK"] = bytes(bad)
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 1024 * 1024)
    base = 0x1000
    h = struct.unpack_from("<14H", exe)
    assert h[0] == 0x5a4d
    code = bytearray(exe[h[4]*16:])
    for i in range(h[3]):
        o, s = struct.unpack_from("<HH", exe, h[12]+4*i)
        at = o + 16*s
        value, = struct.unpack_from("<H", code, at)
        struct.pack_into("<H", code, at, value+base)
    cpu.mem_write(base*16, bytes(code))
    get, put = cpu.reg_read, cpu.reg_write
    put(SS, base+h[7])
    put(SP, h[8])
    put(CS, base+h[11])
    handles, dest, folders = {}, {}, set()
    disk, answer, status = 0, False, None
    if mode == "existing":
        dest[next(iter(manifest["volumes"].values()))[0]] = b"original"

    def interrupt(uc, number, opaque):
        nonlocal disk, answer, status
        assert number == 0x21
        fn, bx, cx = get(AX) >> 8, get(BX), get(CX)
        addr = get(DS)*16+get(DX)
        put(FLAGS, get(FLAGS) & ~1)
        if fn == 9:
            return
        if fn == 8:
            if answer:
                disk += 1
                assert disk < len(disks)
                print("Disk", disk+1, "after", len(dest), "files", flush=True)
                put(AX, 13)
            else:
                answer = True
                put(AX, ord("N" if mode == "cancel" else "Y"))
        elif fn in (0x39, 0x3d, 0x5b):
            path = bytes(uc.mem_read(addr, 96)).split(b"\0")[0].decode().replace("\\","/")
            assert path[:3] in ("C:/", "A:/")
            name = path[3:]
            if fn == 0x39:
                assert path.startswith("C:/") and name not in folders
                folders.add(name)
                return
            store = dest if path.startswith("C:/") else disks[disk]
            if fn == 0x5b:
                assert store is dest and name in manifest["files"]
                assert "/" not in name or name.rpartition("/")[0] in folders
                if name in dest:
                    put(FLAGS, get(FLAGS) | 1)
                    return
                dest[name] = bytearray()
            if name not in store:
                put(FLAGS, get(FLAGS) | 1)
                return
            handle = 5 if store is not dest else 6
            assert handle not in handles
            handles[handle] = [store[name], 0]
            put(AX, handle)
        elif fn == 0x3e:
            del handles[bx]
        elif fn == 0x3f:
            data, pos = handles[bx]
            chunk = bytes(data[pos:pos+cx])
            if chunk:
                uc.mem_write(addr, chunk)
            handles[bx][1] += len(chunk)
            put(AX, len(chunk))
        elif fn == 0x40:
            handles[bx][0].extend(uc.mem_read(addr, cx))
            put(AX, cx)
        elif fn == 0x4c:
            status = get(AX) & 255
            uc.emu_stop()
        else:
            raise ValueError(hex(fn))

    cpu.hook_add(UC_HOOK_INTR, interrupt)
    cpu.emu_start(get(CS)*16+h[10], 0xfffff, timeout=600_000_000)
    assert status == 1
    if mode == "cancel":
        assert not folders and not dest
    if mode == "existing":
        assert list(dest.values()) == [b"original"]
    print(mode, "PASS", len(dest), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    opts = parser.parse_args()
    for test in ["cancel", "existing", "damage", "normal", "silent", "alternate"]:
        exercise(opts.directory, test)
