"""Build and verify an offline R5 FAT16 copy from a V6 desktop or exact S99 parent."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Integrity checks require Python without -O or -OO")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from fat16 import read
from replace_path import replace_path
import alarm_v6
import patch_v4
import win286

P = "WINDOWS/SYSTEM/"
R5 = json.loads((ROOT / "recipes/R5.json").read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest():
    raw = (ROOT / "tools/COMPONENT-RECIPE.json").read_bytes()
    assert sha(raw) == "fed8e8be5dc5fea78534ec18746bf33d6b6705e0744018300f42f0841e13b30c"
    rows = json.loads(raw)["assembled_files"]
    base = {row["path"]: row["sha256"] for row in rows}
    assert len(rows) == len(base) == 615
    assert len(R5["updated"]) == 8 and R5["updated"].keys() <= base.keys()
    return base


def verify(files, expected):
    bad = [p for p, h in expected.items() if p not in files or sha(files[p]) != h]
    if bad:
        raise ValueError("Unexpected component(s): " + ", ".join(bad))


def convert(image):
    if len(image) != R5["bytes"]:
        raise ValueError("Wrong disk size")
    parent = sha(image) == R5["layout"]
    before = read(image)
    expected = manifest()
    calendar = {P + name for name in patch_v4.PINS}
    if parent:
        expected.update({p: R5["updated"][p] for p in calendar})
    verify(before, expected)
    changes = {
        "WINDOWS/WIN.COM": win286.make(before["WINDOWS/WIN.COM"])[0],
        P + "USER.EXE": win286.user(before[P + "USER.EXE"]),
        P + "GDI.EXE": win286.gdi(before[P + "GDI.EXE"], before[P + "KRNL286.EXE"]),
        P + "VGA.DRV": win286.fill(before[P + "VGA.DRV"]),
    }
    if not parent:
        patched, _ = patch_v4.patch({name: before[P + name] for name in patch_v4.PINS})
        patched["MSSCHED.DLL"] = alarm_v6.fix(patched["MSSCHED.DLL"])
        changes.update({P + k: v for k, v in patched.items()})
    verify({**before, **changes}, R5["updated"])
    for path, data in changes.items():
        image = replace_path(image, path, data)
    after = read(image)
    assert after == {**before, **changes}
    verify(after, {**expected, **R5["updated"]})
    if parent and sha(image) != R5["sha256"]:
        raise ValueError("Full R5 disk mismatch")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, nargs="?", help="New image. Omit to verify an R5 disk.")
    args = parser.parse_args()
    if not args.source.is_file() or args.source.stat().st_size != R5["bytes"]:
        parser.error("Expected a regular 33,546,240-byte image")
    data = args.source.read_bytes()
    if args.output:
        if args.output.exists():
            parser.error("Output already exists")
        data = convert(data)
        with args.output.open("xb") as out:
            out.write(data)
        assert args.output.read_bytes() == data
    else:
        verify(read(data), {**manifest(), **R5["updated"]})
    print(json.dumps(dict(verified_components=615, sha256=sha(data),
                          exact_full_R5=sha(data) == R5["sha256"]), indent=2))


if __name__ == "__main__":
    main()
