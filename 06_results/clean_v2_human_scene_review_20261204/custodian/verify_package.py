"""Verify integrity and blinding of the Clean_v2 scene-review package. Read-only."""
import csv, hashlib, json, re, struct
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parents[1]
PKG = BASE / "package/Clean_v2_Scene_Review_v1"
CUS = BASE / "custodian"
DS = BASE.parents[1] / "02_datasets/DUT_Anti_UAV_Clean_v2"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def jpeg_segments(b):
    """Return marker names before image data (SOS)."""
    assert b[:2] == b"\xff\xd8", "not a JPEG"
    i, seg = 2, []
    while i < len(b):
        if b[i] != 0xFF: raise ValueError("bad marker")
        m = b[i + 1]
        if m == 0xDA: break
        if m in (0x01,) or 0xD0 <= m <= 0xD7: i += 2; continue
        L = struct.unpack(">H", b[i + 2:i + 4])[0]
        ident = b[i + 4:i + 4 + 12].split(b"\0")[0][:12].decode("latin1", "replace")
        seg.append(f"APP{m - 0xE0}:{ident}" if 0xE0 <= m <= 0xEF else ("COM" if m == 0xFE else f"0x{m:02X}"))
        i += 2 + L
    return seg

rep = {}
man = list(csv.DictReader(open(PKG / "manifest.csv", encoding="utf-8")))
mp = {r["blind_pair_id"]: r for r in csv.DictReader(open(CUS / "Clean_v2_Scene_Review_v1_PRIVATE_mapping.csv", encoding="utf-8"))}
sel = {r["source_pair_id"]: r for r in csv.DictReader(open(CUS / "selected_pairs_PRIVATE.csv", encoding="utf-8"))}

# 1. Integrity: package bytes == manifest hash == source Clean_v2 hash
bad, same_pair = [], []
for r in man:
    m = mp[r["pair_id"]]; s = sel[m["source_pair_id"]]
    for side in "ab":
        h = sha(PKG / r[f"image_{side}"])
        src = sha(Path(m[f"source_image_{side}"]))
        if not (h == r[f"sha256_{side}"] == src): bad.append((r["pair_id"], side))
    srcs = {s["sha256_a"], s["sha256_b"]}
    if sha(Path(m["source_image_a"])) not in srcs or sha(Path(m["source_image_b"])) not in srcs: bad.append((r["pair_id"], "source-mismatch"))
    if r["sha256_a"] == r["sha256_b"]: same_pair.append(r["pair_id"])
rep["pairs"] = len(man)
rep["image_files"] = len(list((PKG / "images").iterdir()))
rep["hash_mismatches"] = bad
rep["byte_identical_within_pair"] = same_pair
rep["manifest_sha256"] = sha(PKG / "manifest.csv")

# 2. Blinding: names, manifest columns, embedded metadata, leaking strings
names = [p.name for p in (PKG / "images").iterdir()]
rep["nonconforming_image_names"] = [n for n in names if not re.fullmatch(r"P\d{6}_[ab]\.jpg", n)]
rep["manifest_columns"] = list(man[0].keys())
segs = Counter(); flagged = []
for p in sorted((PKG / "images").iterdir()):
    s = jpeg_segments(p.read_bytes()); segs.update(set(s))
    if any(not (x.startswith("APP0:JFIF") or x.startswith("0x")) for x in s): flagged.append((p.name, s))
rep["jpeg_segment_types_present"] = dict(segs)
rep["images_with_metadata_segments"] = flagged
# Real identifiers only: split-prefixed filenames, scene/block IDs, source pair IDs, pipeline labels.
# (Case-insensitive "scene_" falsely matched the package name "Clean_v2_Scene_Review_v1".)
leak = re.compile(r"((?i:train|test|val)_\d{5}|\b\d{5}\.jpg|SCENE_\d+|BLOCK_\d+|\bS\d{4}\b|(?i:cosine)|CONFIRMED|NO_CONFIRMED|(?i:stratum))")
rep["leaking_strings_in_package_text"] = {f.name: sorted(set(leak.findall(f.read_text(encoding="utf-8", errors="ignore"))))
                                           for f in PKG.rglob("*") if f.is_file() and f.suffix in (".csv", ".md", ".txt")
                                           if leak.search(f.read_text(encoding="utf-8", errors="ignore"))}
rep["private_files_inside_package"] = [str(f.relative_to(PKG)) for f in PKG.rglob("*") if "PRIVATE" in f.name or "selected" in f.name]
# pair order in manifest vs source order (should be shuffled)
order = [int(mp[r["pair_id"]]["source_pair_id"][1:]) for r in man]
rep["manifest_order_equals_source_order"] = order == sorted(order)
rep["PASS"] = not (bad or rep["nonconforming_image_names"] or flagged or rep["leaking_strings_in_package_text"]
                   or rep["private_files_inside_package"] or rep["manifest_order_equals_source_order"])
(CUS / "package_verification.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
print(json.dumps(rep, indent=2))
