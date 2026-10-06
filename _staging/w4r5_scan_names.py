"""Step 0: scan CA_GN_Cloak.uasset's name table for Dataflow node names.

Proves the instrument: prints a POSITIVE CONTROL (a string we know is in a
cloth asset) alongside every cloth-node hit. A zero for a needle is only
meaningful when the positive control fires.
"""
import re
import sys
from collections import Counter

ASSET = r"E:\GNight\Content\GN_Character\CA_GN_Cloak.uasset"

data = open(ASSET, "rb").read()
print(f"bytes read: {len(data)}")

# FName entries in a .uasset name table are length-prefixed, usually utf-8/ascii.
# Scan for printable ascii runs and index them with their byte offset.
strings = {}
for m in re.finditer(rb"[ -~]{4,}", data):
    strings[m.start()] = m.group().decode("ascii", "replace")

print(f"printable runs >=4: {len(strings)}")

NEEDLES = [
    # positive controls -- these MUST appear if the scan is working
    ("POSCTRL", "ClothCollection"),
    ("POSCTRL", "RenderBoneIndices"),
    ("POSCTRL", "SimBoneIndices"),
    ("POSCTRL", "Dataflow"),
    # the two nodes in question
    ("TARGET", "BindToRootBone"),
    ("TARGET", "CopySimulationToRenderMesh"),
    ("TARGET", "CopySimMeshToRenderMesh"),
    ("TARGET", "BindMeshToRootBone"),
    # surrounding graph vocabulary
    ("TARGET", "CopyRenderMeshFromSimMesh"),
    ("TARGET", "DataflowNode"),
    ("TARGET", "UE::Dataflow"),
    ("TARGET", "Graph"),
]

print()
print("=" * 78)
print("NEEDLE SCAN (offset = byte offset in file)")
print("=" * 78)
for kind, needle in NEEDLES:
    nb = needle.encode()
    hits = [off for off, s in strings.items() if needle in s]
    total = data.count(nb)
    flag = "OK " if total else "MISS"
    print(f"[{flag}] {kind:7s} {needle:32s} runs={len(hits):4d} rawcount={total}")
    for off in hits[:6]:
        print(f"           @{off:<9d} {strings[off][:150]}")
    if len(hits) > 6:
        print(f"           ... and {len(hits)-6} more")

# Everything cloth/dataflow-shaped, so we see the real node vocabulary.
print()
print("=" * 78)
print("ALL runs containing any of the graph-shape tokens")
print("=" * 78)
TOKENS = ("Dataflow", "dataflow", "FlowNode", "Graph", "ChaosCloth", "Cloth")
seen = set()
for off, s in strings.items():
    if any(t in s for t in TOKENS):
        if s in seen:
            continue
        seen.add(s)
        print(f"@{off:<9d} {s[:200]}")
