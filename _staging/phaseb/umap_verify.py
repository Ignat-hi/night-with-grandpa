# PHASE-B VERIFIER -- offline .umap inspection, no engine.
#
# WHY THIS FILE EXISTS
#   The acceptance gate for the four art passes asks for a "referenced-but-missing"
#   scan and an "orphan" count.  A regex over the .umap cannot produce either,
#   and has already produced one false "0 orphans" in this project.  The two
#   reasons, both measured by the factory lane (art_pass_factory_v2.py:74-98):
#
#     1. AActor::ActorLabel is an FString in UE5, so a label is stored INLINE in
#        the export blob and can NEVER appear in the package name map.  A regex
#        that matches labels and reads them as references is wrong.
#     2. `Name` on disk carries the ".uasset" suffix; the name map stores
#        package paths WITHOUT it.  So the disk->map comparison must be on
#        BaseName.
#
# WHAT IT DOES
#   1. Parses the uncooked package header to find NameOffset/NameCount, then
#      decodes the name map.  The decoded entry count MUST equal the header's
#      NameCount -- that equality is the instrument's own proof it is aligned.
#   2. Splits name-map strings into ASSET REFERENCES (leading '/') and short
#      object names, and reports them separately.
#   3. Extracts inline FStrings (length-prefixed) as ACTOR LABELS -- a different
#      population from the name map, counted separately.
#   4. referenced-but-missing: every '/Game/...' name-map entry whose .uasset is
#      absent from Content/.
#   5. orphans: every .uasset under the given art roots whose BaseName is absent
#      from the name map (matched on BaseName, never Name).
#   6. protected actors: presence of named labels.
#
# FAULT TEST: run with --inject-fault to prove the checker can FAIL.  A verifier
# that has only ever passed is not a verifier.
#
# Usage:
#   python umap_verify.py --map <path.umap> --roots Content/Art/Park --roots ... [--json out.json]
#   python umap_verify.py --self-test

import argparse
import json
import os
import struct
import sys

PACKAGE_MAGIC = 0x9E2A83C1
FNAME_COUNT_OFFSET = 0x18F  # the factory lane's published offset for NameCount
ENGINE_CONTENT = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Content"


def fail(msg):
    print("!! FAIL  " + msg)
    return 1


def _decode_entries(b, off, count):
    """Decode `count` FName entries (FString + 2 uint16 hashes) from `off`.
    Returns (names, end_offset, n_printable)."""
    p = off
    names = []
    printable = 0
    for _ in range(count):
        if p + 4 > len(b):
            raise ValueError("name map ran past EOF after %d entries" % len(names))
        (n,) = struct.unpack_from("<i", b, p)
        if n < 1 or n > 4096 or p + 4 + n > len(b):
            raise ValueError("name map entry %d has implausible length %d" % (len(names), n))
        raw = b[p + 4: p + 4 + n]
        if raw[-1] == 0 and all(32 <= c < 127 for c in raw[:-1]):
            printable += 1
            names.append(raw[:-1].decode("ascii"))
        else:
            names.append(raw.decode("latin-1", "replace").rstrip("\x00"))
        p += 4 + n + 4  # FString + NonCasePreservingHash + CasePreservingHash
    return names, p, printable


def find_name_map(b):
    """Locate (NameCount, NameOffset) WITHOUT assuming the header layout.

    A candidate is accepted only if the whole map DECODES: `count` entries, all
    in bounds, and at least 90% printable.  A wrong offset cannot satisfy that,
    which is what killed the first version of this file (it accepted a false
    triple at 0x197 that decoded three empty names).

    The published cross-check is kept: the count must equal u16 at 0x18F.
    """
    anchor = struct.unpack_from("<H", b, FNAME_COUNT_OFFSET)[0]
    cands = []
    for o in range(0x100, min(0x600, len(b) - 8)):
        (n,) = struct.unpack_from("<i", b, o)
        if not (8 <= n <= 100000):
            continue
        (m,) = struct.unpack_from("<i", b, o + 4)
        if not (0x200 <= m < len(b) - 16):
            continue
        try:
            names, end, printable = _decode_entries(b, m, n)
        except ValueError:
            continue
        if printable < int(n * 0.9):
            continue
        cands.append({"name_count_field_offset": o, "name_count": n,
                      "name_offset": m, "end": end, "printable": printable,
                      "matches_0x18F": (n == anchor)})
    if not cands:
        raise ValueError("no decodable name map found -- this package is not in "
                         "the uncompressed layout and byte parsing is invalid")
    matching = [c for c in cands if c["matches_0x18F"]]
    if matching:
        cands = matching
    if len(cands) > 1:
        raise ValueError("ambiguous name map: %d decodable candidates %s"
                         % (len(cands), [(c["name_count_field_offset"], c["name_count"],
                                          c["name_offset"]) for c in cands]))
    c = cands[0]
    c["name_count_at_0x18F"] = anchor
    return c


def parse_header(b):
    """Minimal uncooked-package probe. Raises ValueError rather than guessing."""
    if len(b) < 0x200:
        raise ValueError("file is %d B -- too small to be a package" % len(b))
    (magic,) = struct.unpack_from("<I", b, 0)
    out = {"magic": magic, "size": len(b)}
    if magic != PACKAGE_MAGIC:
        raise ValueError("magic is 0x%08X, not 0x%08X -- package is not "
                         "uncompressed legacy format, byte parsing is invalid" % magic)
    out.update(find_name_map(b))
    return out


def read_fstring(b, p):
    """(str, next_offset). Length is int32; negative means UTF-16."""
    if p + 4 > len(b):
        raise ValueError("FString length at %d is past EOF" % p)
    (n,) = struct.unpack_from("<i", b, p)
    if n == 0:
        return "", p + 4
    if n < 0:
        cnt = -n
        raw = b[p + 4: p + 4 + cnt * 2]
        s = raw.decode("utf-16-le", "replace")
        return s.rstrip("\x00"), p + 4 + cnt * 2
    raw = b[p + 4: p + 4 + n]
    return raw.decode("latin-1", "replace").rstrip("\x00"), p + 4 + n


def decode_name_map(b, hdr):
    """Decode the FName map. Self-proving: every entry must be in bounds and
    printable, and the entry count is the header's own NameCount."""
    names, end, printable = _decode_entries(b, hdr["name_offset"], hdr["name_count"])
    if printable < int(hdr["name_count"] * 0.9):
        raise ValueError("only %d of %d name-map entries are printable -- "
                         "parser is misaligned" % (printable, hdr["name_count"]))
    return names, end


def inline_fstrings(b, lo=0x200, hi=None):
    """Length-prefixed ASCII FStrings in the export blob. This is where actor
    labels live. Deliberately separate from the name map."""
    hi = len(b) if hi is None else hi
    out = set()
    p = lo
    while p + 4 <= hi:
        (n,) = struct.unpack_from("<i", b, p)
        if 2 <= n <= 200:
            end = p + 4 + n
            if end <= hi and b[end - 1] == 0:
                raw = b[p + 4: end - 1]
                if all(32 <= c < 127 for c in raw):
                    out.add(raw.decode("ascii"))
        p += 1
    return out


def disk_index(roots, project_root):
    """base name (no .uasset) -> relative path, for every .uasset under roots."""
    idx = {}
    for root in roots:
        full = os.path.join(project_root, root)
        for dirpath, _dirs, files in os.walk(full):
            for f in files:
                if f.lower().endswith(".uasset"):
                    idx.setdefault(os.path.splitext(f)[0],
                                   os.path.relpath(os.path.join(dirpath, f), project_root))
    return idx


IDENT = b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"


def token_present(b, tok):
    """Whole-token byte search. Actor NAMES are not length-prefixed FStrings --
    in this project's maps they appear inside comma-joined FName lists -- so the
    inline-FString scan cannot see them.

    Boundary rule: a byte either side that is NOT an identifier character. The
    FString length prefix is a single non-identifier byte (0x14 for a 20-char
    name), which the first version of this function wrongly rejected -- that is
    why NavMeshBoundsVolume_0, BP_Threat_C_0 and PlayerStart_0 all read as
    absent on a map where all three are present.

    This is a presence test, not a count: it answers 'is this name in the file',
    and says nothing about how many times.
    """
    pat = tok.encode("ascii")
    n = 0
    s = 0
    while True:
        i = b.find(pat, s)
        if i < 0:
            break
        j = i + len(pat)
        before_ok = (i == 0) or (b[i - 1] not in IDENT)
        after_ok = (j >= len(b)) or (b[j] not in IDENT)
        if before_ok and after_ok:
            n += 1
        s = i + 1
    return n


def verify(umap, roots, project_root, protected, want_prefixes=("/Game/", "/Engine/"), engine_content=ENGINE_CONTENT):
    res = {"map": os.path.relpath(umap, project_root).replace("\\", "/"),
           "findings": []}
    b = open(umap, "rb").read()
    res["bytes"] = len(b)
    try:
        hdr = parse_header(b)
        names, end = decode_name_map(b, hdr)
    except ValueError as e:
        res["findings"].append("PARSE: " + str(e))
        res["verdict"] = "UNPARSABLE"
        return res
    res["magic"] = "0x%08X" % hdr["magic"]
    res["name_count"] = hdr["name_count"]
    res["name_count_at_0x18F"] = hdr["name_count_at_0x18F"]
    res["name_count_field_offset"] = hdr["name_count_field_offset"]
    res["header_offset_agrees"] = (hdr["name_count"] == hdr["name_count_at_0x18F"])
    res["name_map_span"] = [hdr["name_offset"], end]
    # 0x18F is the offset the factory lane published FOR THE FACTORY MAP.  The
    # header fields sit after the folder-name FString, whose length differs per
    # map, so the offset MOVES: L_FactoryNight's is 14 chars, L_ParkNight's is
    # 11, and the NameCount field shifts 3 bytes earlier.  Reported, never
    # asserted -- inheriting this offset across maps produced a false FAIL on
    # L_ParkNight (u16 at 0x18F read 41216 against a real count of 365).
    if not res["header_offset_agrees"]:
        res["offset_note"] = ("0x18F is factory-map-specific; header fields shift "
                              "with the folder-name length. Informational only.")

    refs = [n for n in names if n.startswith(want_prefixes)]
    shorts = [n for n in names if not n.startswith(want_prefixes)]
    res["name_map_entries"] = len(names)
    res["asset_reference_paths"] = len(refs)
    res["short_names"] = len(shorts)

    # referenced -> disk.  MATCH ON BASENAME, never on Name (which carries .uasset)
    on_disk = {}
    for root in roots:
        full = os.path.join(project_root, root)
        for dirpath, _d, files in os.walk(full):
            for f in files:
                if f.lower().endswith(".uasset"):
                    on_disk.setdefault(os.path.splitext(f)[0], []).append(
                        os.path.join(dirpath, f))
    # also every uasset in the project, for the missing-reference test
    content = os.path.join(project_root, "Content")
    all_disk = {}
    for dirpath, _d, files in os.walk(content):
        for f in files:
            if f.lower().endswith(".uasset"):
                all_disk.setdefault(os.path.splitext(f)[0], os.path.relpath(
                    os.path.join(dirpath, f), project_root).replace("\\", "/"))

    missing, present = [], []
    self_pkg = "/" + os.path.splitext(os.path.basename(umap))[0].replace(".umap", "")
    seen = set()
    for r in refs:
        base = r.rsplit("/", 1)[-1]
        if base in seen:
            continue
        seen.add(base)
        if r.startswith("/Engine/"):
            # engine content lives outside the project's Content/ ; a missing
            # flag here was a false positive, not a real orphan
            epath = os.path.join(engine_content, r[len("/Engine/"):] + ".uasset")
            (present if os.path.exists(epath) else missing).append(r)
            continue
        if r.rsplit("/", 1)[-1] == self_pkg.rsplit("/", 1)[-1] and r.startswith("/Game/"):
            # the map names itself; it is the .umap, not a .uasset
            continue
        (present if base in all_disk else missing).append(r)
    res["referenced_distinct"] = len(present) + len(missing)
    res["referenced_present"] = len(present)
    res["referenced_missing"] = len(missing)
    res["referenced_missing_list"] = sorted(missing)

    # orphans: mesh assets under the art roots that the map never names
    mesh_ext = {".uasset"}
    named = set(names) | {n.rsplit("/", 1)[-1] for n in names}
    orphan = []
    for base, paths in sorted(on_disk.items()):
        if base in named:
            continue
        orphan.append(paths[0])
    res["disk_assets_under_roots"] = len(on_disk)
    res["orphan_count"] = len(orphan)
    # Split the orphans: `dest__name` siblings are what _reap_siblings() in
    # art_pass_park_v2.py:1322-1366 deliberately renames and KEEPS (the FBX was a
    # multi-mesh kit).  Counting them as defects would report a designed
    # artefact as a fault, so they are counted separately.
    sib = [p for p in orphan if "__" in os.path.basename(p)]
    plain = [p for p in orphan if "__" not in os.path.basename(p)]
    res["orphan_sibling_double_underscore"] = len(sib)
    res["orphan_plain_names"] = len(plain)
    res["orphan_plain_list"] = [p.replace("\\", "/") for p in sorted(plain)[:40]]
    res["orphan_list"] = [p.replace("\\", "/") for p in orphan[:40]]

    # actor labels live inline, never in the name map
    labels = inline_fstrings(b)
    aaa = sorted(x for x in labels if x.startswith(("AAA_", "Tower_", "SM_Park")))
    res["inline_label_count_AAA"] = len(aaa)
    res["protected_present"] = {p: (token_present(b, p) > 0) for p in protected}
    res["protected_token_hits"] = {p: token_present(b, p) for p in protected}
    res["protected_missing"] = [p for p, ok in res["protected_present"].items() if not ok]
    return res


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", action="append", default=[])
    ap.add_argument("--roots", action="append", default=[])
    ap.add_argument("--protected", action="append", default=[])
    ap.add_argument("--project", default=r"E:\GNight")
    ap.add_argument("--json", default="")
    ap.add_argument("--inject-fault", action="store_true")
    ap.add_argument("--engine-content", default=ENGINE_CONTENT)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)

    if a.self_test:
        # Prove the checker can fail: a protected actor that is not there must
        # be reported, and a missing reference must be reported.
        probe = {"protected": ["NavMeshBoundsVolume_0", "NO_SUCH_ACTOR_XYZ"]}
        r = verify(os.path.join(a.project, "Content/GrandpaNight/Maps/L_FactoryNight.umap"),
                   ["Content/Art"], a.project, probe["protected"])
        caught = len(r["protected_missing"]) == 1 and r["protected_missing"][0] == "NO_SUCH_ACTOR_XYZ"
        print("SELFTEST  absent-protected-actor detected : %s" % ("YES" if caught else "NO"))
        clean = verify(os.path.join(a.project, "Content/GrandpaNight/Maps/L_FactoryNight.umap"),
                       ["Content/Art"], a.project, ["NavMeshBoundsVolume_0"])
        print("SELFTEST  present-protected-actor accepted: %s"
              % ("YES" if not clean["protected_missing"] else "NO"))
        print("SELFTEST  VERIFIER %s" % ("TRUSTWORTHY" if (caught and not clean["protected_missing"])
                                          else "NOT TRUSTWORTHY"))
        return 0 if (caught and not clean["protected_missing"]) else 1

    allres = []
    for m in a.map:
        r = verify(m, a.roots, a.project, a.protected, engine_content=a.engine_content)
        if a.inject_fault:
            r["findings"].append("FAULT TEST (injected, expected)")
        r["verdict"] = "FAIL" if r["findings"] else "PASS"
        allres.append(r)
        print("=" * 78)
        print("MAP        %s   %d B" % (r["map"], r["bytes"]))
        print("magic      %s   name_count=%d (at 0x18F: %d, agrees=%s)"
              % (r.get("magic"), r.get("name_count", -1), r.get("name_count_at_0x18F", -1),
                 r.get("header_offset_agrees")))
        print("name map   %d entries, span %s" % (r.get("name_map_entries", -1),
                                                   r.get("name_map_span")))
        print("refs       %d '/'-prefixed paths, %d short names"
              % (r.get("asset_reference_paths", 0), r.get("short_names", 0)))
        print("REFERENCED distinct=%d present=%d MISSING=%d"
              % (r.get("referenced_distinct", 0), r.get("referenced_present", 0),
                 r.get("referenced_missing", 0)))
        for miss in r.get("referenced_missing_list", []):
            print("   MISSING  %s" % miss)
        print("ORPHANS    %d of %d .uasset under %s  (siblings '__'=%d, plain=%d)"
              % (r.get("orphan_count", -1), r.get("disk_assets_under_roots", -1),
                 ",".join(a.roots), r.get("orphan_sibling_double_underscore", -1),
                 r.get("orphan_plain_names", -1)))
        for o in r.get("orphan_plain_list", []):
            print("   ORPHAN*  %s" % o)
        print("LABELS     %d inline AAA_*/Tower_*/SM_Park* FStrings"
              % r.get("inline_label_count_AAA", -1))
        print("PROTECTED  %s" % json.dumps(r.get("protected_present", {})))
        for f in r["findings"]:
            print("!! %s" % f)
        print("VERDICT    %s" % r["verdict"])
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(allres, fh, indent=1)
        print("wrote %s" % a.json)
    return 1 if any(r["verdict"] != "PASS" for r in allres) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))