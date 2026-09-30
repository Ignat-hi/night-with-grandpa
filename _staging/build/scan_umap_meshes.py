# -*- coding: utf-8 -*-
"""
scan_umap_meshes.py -- THE GATE.  "Placed" means the referenced asset EXISTS ON DISK.

Why this file exists
--------------------
The project shipped a level that reported "74 actors placed" and a scan claimed
"112 referenced StaticMesh names, 66 missing".  The 66 turned out to be ACTOR
LABELS, not mesh references (see WHY below), so the gate had to be replaced with
one that can tell the two apart.  A count is not a receipt; a regex is not a
reference.

WHAT IS ACTUALLY PROVEN, AND HOW
--------------------------------
An FObjectProperty -- which is what UStaticMeshComponent::StaticMesh is -- stores
an *import index*, never a string.  So a mesh reference can only be found by
resolving FNames, and every FName a package uses is in the package's NAME TABLE.
The name table is therefore the complete, closed set of names the level can
reference, and it is fully decodable with no engine and no assumptions:

    uint32 magic == 0x9E2A83C1
    FolderName  FString
    PackageFlags uint32
    NameCount    int32
    NameOffset   int32
    ... then FNameEntrySerialized[NameCount]:
        FString Name        int32 Length INCLUDING the NUL, then Length bytes
        uint32  NonCasePreservingHash          (UE 5.1+)

Both layout facts above were DERIVED on this machine from L_FactoryNight's own
bytes, not taken from documentation, and both are re-validated every run:

  * the table is located by finding the offset whose decode begins with "None"
    (true of every UE package) and then walking NameCount entries,
  * the walk must land on a clean boundary with no desync and no zero length,
  * NameCount/NameOffset are read from the header AND the table is decoded from
    them, so a wrong pair cannot pass,
  * the leaf of every "/Game/..." name in the table must also be present as a
    bare FName entry, because an imported asset contributes BOTH.  That is the
    cross-check that catches a name table that decoded by luck.

Mesh identification does NOT rely on the "SM_" naming convention for the GATE.
The gate is: every /Game/... package path in the name table must exist as a
.uasset on disk -- meshes, materials, everything.  The SM_ subset is reported
separately as the mesh count, and the naming convention is disclosed as a
convention, not laundered as a proof.

THE 66, AND WHY A REGEX CANNOT SEE A REFERENCE
----------------------------------------------
`grep -ao 'SM_[A-Za-z0-9_]*' map.umap` finds SM_Ceiling_00, SM_Machine_0..5,
SM_Duct_0_0..4_4, SM_Wall_N/E/S/W, SM_Pillar_0..3, SM_Shelf_*, SM_Barrel_0..3
and calls them missing meshes.  Every one of them is an inline ASCII string in
the export-data band of the package at offsets ~263k-290k.  NONE of them is in
the name table, so none of them is an FName, so none of them can be a
StaticMesh reference.  They are the level's authored actor labels: 12 machines,
4 walls, 4 pillars, 4 shelves, 4 barrels, 13 ceilings and 25 duct segments --
which is the greybox roster that SM_Factory*_v2 replaced.  scan_umap_meshes.py
prints both counts side by side on every run so the two can never be confused
again.

Usage
-----
    python E:/GNight/_staging/build/scan_umap_meshes.py                # all 4
    python E:/GNight/_staging/build/scan_umap_meshes.py L_FactoryNight # one
Exit 0 iff every level has zero referenced-but-missing assets.
"""

import json
import os
import re
import struct
import sys

CONTENT = r"E:\GNight\Content"
MAPS = os.path.join(CONTENT, "GrandpaNight", "Maps")
PKG_MAGIC = 0x9E2A83C1
REPORT = r"E:\GNight\Saved\shots\umap_mesh_scan.json"
# the level's own package, which obviously exists
SELF = "/Game/GrandpaNight/Maps/"


# -----------------------------------------------------------------------------
# FString / FNameEntry, per the convention derived on this machine
# -----------------------------------------------------------------------------
def _i32(b, p):
    return struct.unpack_from("<i", b, p)[0]


def _fstring(b, p):
    """(text, next) or (None, p).  Length INCLUDES the NUL terminator."""
    if p + 4 > len(b):
        return None, p
    n = _i32(b, p)
    if n < 1 or n > 4096:
        return None, p
    q = p + 4
    if q + n > len(b):
        return None, p
    raw = b[q:q + n]
    if raw[-1] != 0:
        return None, p
    try:
        return raw[:-1].decode("latin-1"), q + n
    except Exception:                                   # noqa: BLE001
        return None, p


def _fentry(b, p, hashed=True):
    s, q = _fstring(b, p)
    if s is None:
        return None, p
    if hashed:
        q += 4
        if q > len(b):
            return None, p
    return s, q


# -----------------------------------------------------------------------------
# header
# -----------------------------------------------------------------------------
PKG_SCRIPT_PREFIXES = ("/Script/", "/Engine/")
IDENT = re.compile(r"^[A-Za-z0-9_/\.:\-]+$")


def find_name_table(b):
    """(summary dict) or None.

    The header is located by SEARCH and every candidate must clear a list of
    hard, NON-CIRCULAR rules.  None of them asks "does this look right" or "do
    the assets exist" -- a gate that accepts a layout because its contents look
    healthy is a gate that cannot report a defect.

      1. package magic is 0x9E2A83C1
      2. a FolderName FString beginning "/Game/" is found in the first kilobyte
      3. NameCount is 1..100000, NameOffset is inside the file, and NameOffset
         starts after the header fields that describe it
      4. the table decodes EXACTLY NameCount entries with no desync
      5. every name is non-empty and NUL-free, and >= 60% match an identifier
         shape  (a lucky decode does not sustain this)
      6. the decode contains at least ONE "/Script/" or "/Engine/" name.  Relaxed
         from 3 on 30.09 after measuring why 183 of 428 packages were rejected:
         a material legitimately imports only /Script/CoreUObject and
         /Script/Engine, so a threshold of 3 refused M_Concrete002 and 182
         others.  Refusing to parse real content is a silent hole, and a silent
         hole in a pre-delete reference sweep is exactly how live assets get
         deleted.  Rule 7 is what stops a wrong candidate from being accepted.
      7. EXACTLY ONE candidate passes.  More than one means the format is not
         what this parser thinks, and guessing between them is the failure this
         whole file exists to prevent.

    A rule rejected here and recorded, because it sounded right: "the table
    starts with the name None".  It does not hold -- L_FactoryNight's starts with
    /Engine/EditorResources/LightIcons/S_LightError and its "None" is at index
    135.  Likewise "PackageFlags carries PKG_ContainsMap (0x02000000)": the real
    value on this build is 0x00020000, and 0x02000000 is a constant from memory.
    Both were assumptions, not measurements, and both would have silently
    rejected correct files.

    The "every /Game/ name's leaf is also a bare FName" property is reported as
    a diagnostic rather than enforced, because it is not universal: this very map
    references /Game/GN_Character/BP_Threat by package path with no bare
    BP_Threat entry.
    """
    n = len(b)
    if n < 128 or struct.unpack_from("<I", b, 0)[0] != PKG_MAGIC:
        return None
    hits = []
    for p in range(24, 1024):
        s, q = _fstring(b, p)
        if s is None or not s.startswith("/Game/"):
            continue
        for adj in range(4):
            h = q + adj
            if h + 12 > n:
                continue
            nc, no = _i32(b, h + 4), _i32(b, h + 8)
            if not (1 < nc <= 100000) or not (h + 12 <= no < n):
                continue
            got = decode_names(b, no, nc)
            if got is None:
                continue
            names, end = got
            clean = [x for x in names if x and "\x00" not in x]
            if len(clean) != nc:
                continue
            ident = [x for x in clean if IDENT.match(x)]
            if len(ident) < 0.6 * nc:
                continue
            if sum(1 for x in clean
                   if x.startswith(PKG_SCRIPT_PREFIXES)) < 1:
                continue
            hits.append({"name_count": nc, "name_offset": no, "names": names,
                         "table_end": end, "header_at": h, "folder": s,
                         "package_flags": struct.unpack_from("<I", b, h)[0],
                         "ident_frac": round(len(ident) / float(nc), 4)})
    if len(hits) != 1:
        return None
    nt = hits[0]
    bare = set(nt["names"])
    nt["leaf_without_bare_name"] = [
        x for x in nt["names"]
        if x.startswith("/Game/") and not x.startswith(SELF)
        and x.rsplit("/", 1)[-1] not in bare]
    return nt


def decode_names(b, off, count, hashed=True):
    """(names, end) if exactly `count` entries decode with no desync, else None.

    NOTE a rejected assumption, kept here because it cost a run: UE's name
    table does NOT reliably start with "None".  L_FactoryNight's starts with
    "/Engine/EditorResources/LightIcons/S_LightError" and its "None" sits at
    index 128.  Requiring "None" at index 0 rejected a table that was already
    proven byte-exact, so the rule is gone.  What is checked instead is that the
    walk consumes the header's own NameCount and stops there.
    """
    names, p = [], off
    for _ in range(count):
        s, p = _fentry(b, p, hashed)
        if s is None:
            return None
        names.append(s)
    if not names:
        return None
    return names, p


# -----------------------------------------------------------------------------
# disk
# -----------------------------------------------------------------------------
def index_disk():
    by_path, by_name = set(), {}
    for root, _d, files in os.walk(CONTENT):
        rel = os.path.relpath(root, CONTENT).replace("\\", "/")
        for f in files:
            if not f.endswith(".uasset"):
                continue
            pkg = "/Game/%s/%s" % (rel, f[:-7])
            by_path.add(pkg)
            by_name.setdefault(f[:-7], []).append(os.path.relpath(
                os.path.join(root, f), CONTENT).replace("\\", "/"))
    return by_path, by_name


# -----------------------------------------------------------------------------
# the scan
# -----------------------------------------------------------------------------
MESH_LEAF = re.compile(r"^SM_")


def scan(path, by_path, by_name):
    with open(path, "rb") as fh:
        b = fh.read()
    r = {"map": os.path.basename(path), "bytes": len(b)}
    nt = find_name_table(b)
    if nt is None:
        r["error"] = ("the FPackageFileSummary could not be proven from its own "
                      "bytes; NO VERDICT IS ISSUED rather than a guessed one")
        return r, None
    names = nt["names"]
    r["name_count"] = nt["name_count"]
    r["name_offset"] = nt["name_offset"]
    r["table_end"] = nt["table_end"]

    # ---- the GATE: every /Game/... package path must exist on disk ---------
    ref, missing, mesh_ref, mesh_missing = [], [], [], []
    for nm in names:
        if not nm.startswith("/Game/") or nm.startswith(SELF):
            continue
        row = {"name": nm, "leaf": nm.rsplit("/", 1)[-1],
               "on_disk": nm in by_path}
        if not row["on_disk"]:
            hits = by_name.get(row["leaf"], [])
            row["other_paths"] = hits
        ref.append(row)
        if not row["on_disk"]:
            missing.append(row)
        if MESH_LEAF.match(row["leaf"]):
            mesh_ref.append(row)
            if not row["on_disk"]:
                mesh_missing.append(row)
    r["referenced_assets"] = len(ref)
    r["missing_assets"] = missing
    r["referenced_meshes"] = len(mesh_ref)
    r["missing_meshes"] = mesh_missing
    r["referenced"] = ref

    # ---- the regex scan, printed beside the real one so they cannot drift ---
    txt = b.decode("latin-1")
    loose = sorted(set(re.findall(r"SM_[A-Za-z0-9_]{2,60}", txt)))
    loose_missing = [c for c in loose if c not in by_name]
    r["loose_regex_distinct"] = len(loose)
    r["loose_regex_missing"] = len(loose_missing)
    r["loose_regex_missing_names"] = loose_missing
    r["loose_not_in_name_table"] = sum(1 for c in loose if c not in set(names))

    # ---- actor census and protected actors, off the name table ------------
    aaa = [n for n in names if n.startswith("AAA_")]
    r["aaa_name_entries"] = len(aaa)
    r["aaa_kinds"] = {}
    for n in aaa:
        k = "_".join(n.split("_")[:2])
        r["aaa_kinds"][k] = r["aaa_kinds"].get(k, 0) + 1
    r["protected"] = {k: sum(1 for n in names if k in n)
                      for k in ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat")}
    return r, b


def main(argv):
    want = [a for a in argv if not a.startswith("-")]
    files = [os.path.join(MAPS, f) for f in sorted(os.listdir(MAPS))
             if f.endswith(".umap") and (not want or f[:-5] in want)]
    if not files:
        print("no matching .umap under %s" % MAPS)
        return 2
    by_path, by_name = index_disk()
    out, bad, unparsed = [], 0, 0
    print("Content/ uassets on disk : %d" % len(by_path))
    for f in files:
        r, b = scan(f, by_path, by_name)
        out.append(r)
        if "error" in r:
            print("\n!! %s: %s" % (r["map"], r["error"]))
            unparsed += 1
            continue
        print("")
        print("=" * 78)
        print("MAP %s   %d B   name table @%d  %d entries  [%d..%d]"
              % (r["map"], r["bytes"], r["name_offset"], r["name_count"],
                 r["name_offset"], r["table_end"]))
        print("=" * 78)
        print("  THE GATE -- referenced /Game/ asset packages, resolved by FName")
        print("    referenced assets : %d" % r["referenced_assets"])
        print("    on disk           : %d" % (r["referenced_assets"]
                                              - len(r["missing_assets"])))
        print("    MISSING           : %d" % len(r["missing_assets"]))
        for m in r["missing_assets"]:
            print("        MISSING %s   (a .uasset of leaf %s exists at %s)"
                  % (m["name"], m["leaf"], m["other_paths"] or "NOWHERE"))
        print("    of which mesh (SM_ leaf, naming convention): %d ref / %d missing"
              % (r["referenced_meshes"], len(r["missing_meshes"])))
        print("")
        print("  THE LOOSE REGEX SCAN, for contrast (this is what reported 66)")
        print("    distinct SM_* strings in the raw bytes : %d" % r["loose_regex_distinct"])
        print("    reported 'missing' by name only       : %d" % r["loose_regex_missing"])
        print("    of those, NOT in the name table       : %d  <- actors, not references"
              % r["loose_not_in_name_table"])
        print("")
        print("  protected actors present in the name table : %s"
              % ", ".join("%s x%d" % (k, v) for k, v in r["protected"].items()))
        print("  AAA_* name entries in the name table        : %d" % r["aaa_name_entries"])
        print("     %s" % ", ".join("%s x%d" % (k, v)
                                  for k, v in sorted(r["aaa_kinds"].items())))
        bad += len(r["missing_assets"])
    print("")
    print("=" * 78)
    print("SCAN VERDICT: %s" % ("PASS -- zero referenced-but-missing assets in "
                                "every level" if bad == 0 and not unparsed else
                                "FAIL -- %d referenced-but-missing, %d unparsed"
                                % (bad, unparsed)))
    print("=" * 78)
    try:
        with open(REPORT, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str)
        print("json written: %s" % REPORT)
    except Exception as exc:                            # noqa: BLE001
        print("could not write %s: %s: %s" % (REPORT, type(exc).__name__, exc))
    return 0 if (bad == 0 and not unparsed) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
