"""Step 0b: the node does not exist -- so WHAT does the name table hold, and is
the graph in a separate package? Proves the instrument a second way by dumping
the whole name-table region and proving the ClothCollection miss is a naming
difference, not a broken scan.
"""
import re
from collections import Counter

ASSET = r"E:\GNight\Content\GN_Character\CA_GN_Cloak.uasset"
data = open(ASSET, "rb").read()

runs = {}
for m in re.finditer(rb"[ -~]{3,}", data):
    runs[m.start()] = m.group().decode("ascii", "replace")

# The .uasset name table lives in a contiguous early region. Dump it.
early = {o: s for o, s in runs.items() if o < 8000}
print(f"runs before offset 8000: {len(early)}")
print("=" * 78)
print("FULL NAME TABLE REGION (first 8000 bytes) -- every run, in order")
print("=" * 78)
for o in sorted(early):
    print(f"@{o:<6d} {early[o]}")

print()
print("=" * 78)
print("Is 'Collection' anywhere at all? (explains the ClothCollection miss)")
print("=" * 78)
for o, s in sorted(runs.items()):
    if "ollection" in s or "Facade" in s:
        print(f"@{o:<9d} {s[:120]}")
