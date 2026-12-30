"""Generate the public offset ledger from local V6/R5 inputs and expanded WfW media."""
import argparse
import csv
from pathlib import Path
from build import manifest, R5, read, verify, sha
from ne_image import NE
from loader_patch_tool import originals, patch
import clipbook_topics_patch
import system_probe_patch


def ledger(seed, target, media, output):
    base, final = read(seed.read_bytes()), read(target.read_bytes())
    verify(base, manifest())
    verify(final, {**manifest(), **R5["updated"]})
    win = originals(media)
    assert patch(win) == base["WINDOWS/WIN.COM"]
    rows = []

    def add(name, area, off, a, b, left, right):
        rows.append([name, area, hex(off), hex(a) if left else "-", hex(b) if right else "-",
                     len(left), len(right), left.hex() if len(left)<=8 else sha(left),
                     right.hex() if len(right)<=8 else sha(right)])

    def ranges(name, area, a, b, left, right):
        i = 0
        n = min(len(left), len(right))
        while i < n:
            if left[i] == right[i]:
                i += 1
                continue
            j = i+1
            while j < n and left[j] != right[j]:
                j += 1
            add(name, area, i, a+i, b+i, left[i:j], right[i:j])
            i = j
        if len(left) != len(right):
            add(name, area, n, a+n, b+n, left[n:], right[n:])

    def segments(name, left, right):
        old, new = NE(left), NE(right)
        assert len(old.segments) == len(new.segments)
        size = min(x["offset"] for x in old.segments + new.segments if x["offset"])
        ranges(name, "header", 0, 0, left[:size], right[:size])
        for x, y in zip(old.segments, new.segments):
            k, a, b = x["index"], x["offset"], y["offset"]
            if not a and not b:
                continue
            assert a and b
            ranges(name, "seg%d" % k, a, b, old.segment(k), new.segment(k))
            ranges(name, "fixups%d" % k, a+x["size"], b+y["size"],
                   old.relocation_bytes(k), new.relocation_bytes(k))

    ranges("WIN.COM original-V6", "file", 0, 0, win, base["WINDOWS/WIN.COM"])
    for name, func in [("CLIPBRD.EXE", clipbook_topics_patch.patch),
                       ("SYSTEM.DRV", system_probe_patch.candidate)]:
        old = (media/name).read_bytes()
        patched, _ = func(old)
        assert patched == base["WINDOWS/SYSTEM/"+name]
        segments(name+" original-V6", old, patched)
    for path in sorted(R5["updated"]):
        left, right = base[path], final[path]
        name = path.rsplit("/", 1)[-1]+" V6-R5"
        if name.startswith("WIN.COM"):
            for start, end in [(0x382e, 0x38bf), (0x3b86, None)]:
                add(name, "file", start, start, start, left[start:end], right[start:end])
        else:
            segments(name, left, right)
    with output.open("x", encoding="ascii", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("module,area,relative,input_file,output_file,input_bytes,output_bytes,before_hex_or_sha256,after_hex_or_sha256".split(","))
        writer.writerows(rows)
    print(len(rows), "ranges")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for opt in ["seed","target","media","output"]:
        p.add_argument(opt, type=Path)
    ledger(**vars(p.parse_args()))
