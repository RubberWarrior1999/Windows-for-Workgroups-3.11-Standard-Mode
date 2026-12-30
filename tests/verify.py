"""Verify the clone and cross-check the published tables without installation media."""
import csv
import hashlib
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O")
root = Path(__file__).resolve().parents[1]


def rows(path):
    with (root/path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


sums = (root/"SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
for line in sums:
    digest, name = line.split("  ", 1)
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, name
pairs = rows("results/PARES-RECONSTRUIDOS.csv")
times = {r["n"]: r for r in rows("results/PAIRS-R5.csv")}
assert len(pairs) == 24 and len(times) == 48
for row in pairs:
    for edition in ("R5", "W31"):
        t = times[row[edition]]
        assert t["edition"] == edition
        assert all(t[key] == row[key] for key in ["hz","kib","cycles","iteration"])
        assert t["ms"] == row[edition+"_ms"] and t["bios"] == row[edition+"_ticks"]
    for unit in ("ms", "ticks"):
        assert int(row["W31_"+unit])-int(row["R5_"+unit]) == int(row["saved_"+unit]) > 0
strict = rows("results/STRICT-R5-CLOSURE.csv")
assert len(strict) == 6
for col, total in dict(cycles=26, samples=858, reentry=104, pressure=56).items():
    assert sum(int(r[col]) for r in strict) == total, col
assert all(r["GDI_gaps_end"]=="1" and r["GDI_max_end"]=="10434" for r in strict)
matrix = rows("results/MATRIZ-103.csv")
assert len(matrix) == 110
assert sum(r["estado_revision_IPX"].startswith("ACEPTADO") for r in matrix)==103
assert len(rows("docs/offsets.csv")) == 228
print("PASS", len(sums), "hashes, 24 pairs, 6 profiles, 110 rows, 228 ranges")
