"""Compare the packaged Shipping pak against the authored Content tree.

The question this answers is not "does the archive launch" (it does) but "does
the archive CONTAIN everything the game asks for at runtime". A C++ LoadObject
with a hardcoded /Game/... path is invisible to the cooker, so an asset that is
only referenced that way is simply absent from the pak - no cook error, no boot
error, and at runtime the engine logs SkipPackage and carries on with whatever
the Blueprint had.

Input: the UnrealPak -List dump of pakchunk0-Windows.utoc.
Output: every .uasset on disk that the pak does not contain.
"""
import os
import re

import sys

PAKLIST = sys.argv[1] if len(sys.argv) > 1 else r"E:\GNight\_staging\w45_paklist_shipping.txt"
CONTENT = r"E:\GNight\Content"

text = open(PAKLIST, encoding="utf-8", errors="replace").read()

pak = set()
for m in re.finditer(r"NightWithGrandpa/Content/([^\"]+?\.uasset)", text):
    pak.add(m.group(1).replace("\\", "/"))

disk = set()
for root, dirs, files in os.walk(CONTENT):
    for f in files:
        if f.endswith(".uasset"):
            disk.add(os.path.relpath(os.path.join(root, f), CONTENT).replace("\\", "/"))

missing = sorted(disk - pak)
extra = sorted(pak - disk)

print("pak_uassets=%d" % len(pak))
print("disk_uassets=%d" % len(disk))
print("missing_from_pak=%d" % len(missing))
for m in missing:
    print("  MISS %s" % m)
print("in_pak_not_on_disk=%d" % len(extra))
for m in extra:
    print("  EXTRA %s" % m)
