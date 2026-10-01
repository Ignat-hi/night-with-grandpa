# PHASE-B -- CLAIMED vs INDEPENDENTLY VERIFIED placed count.
#
# The acceptance gate says: an actor counts as placed only if the mesh it
# references EXISTS ON DISK as a .uasset, and that a name in a .umap is not
# necessarily a reference.  So this does three independent things per planned row:
#
#   1. does the actor LABEL exist in the map?      (labels are inline FStrings)
#   2. is the dest MESH in the package NAME MAP?   (references are name-map
#      entries; this is the only population where an asset reference can live)
#   3. does the dest MESH .uasset exist on disk?
#
# All three must hold for VERIFIED.  Any one alone is a claim, not a placement.
#
# Reads the .umap ONCE per run and prints size + mtime with the verdict, because
# another writer was observed changing these files mid-session.

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import umap_verify as U  # noqa: E402


def parse_plan(path, label_prefix):
    """label, kind, mesh, x, y, z, target, radius, reason -- one row per line."""
    rows = []
    if not path or not os.path.exists(path):
        return rows
    for ln in U_readlines(path):
        t = ln.split()
        if not t or not t[0].startswith(label_prefix):
            continue
        if len(t) < 3:
            continue
        rows.append({"label": t[0], "kind": t[1], "mesh": t[2], "raw": ln.rstrip()})
    return rows


def U_readlines(path):
    return open(path, "r", encoding="utf-8", errors="replace").read().splitlines()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--plan", default="")
    ap.add_argument("--label-prefix", default="AAA_")
    ap.add_argument("--project", default=r"E:\GNight")
    ap.add_argument("--json", default="")
    ap.add_argument("--extra-expected", type=int, default=0,
                    help="actors the script adds at apply time (e.g. lamp housings)")
    a = ap.parse_args(argv)

    b = open(a.map, "rb").read()
    st = os.stat(a.map)
    import datetime
    hdr = U.parse_header(b)
    names, _end = U.decode_name_map(b, hdr)
    named = set(names) | {n.rsplit("/", 1)[-1] for n in names}

    content = os.path.join(a.project, "Content")
    disk = set()
    for dp, _d, fs in os.walk(content):
        for f in fs:
            if f.lower().endswith(".uasset"):
                disk.add(os.path.splitext(f)[0])

    labels = {x for x in U.inline_fstrings(b) if x.startswith(a.label_prefix)}
    rows = parse_plan(a.plan, a.label_prefix)

    print("MAP        %s" % os.path.basename(a.map))
    print("bytes      %d   mtime %s" % (len(b), datetime.datetime.fromtimestamp(
        st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")))
    print("name map   %d entries;  %d inline '%s*' labels in the export blob"
          % (len(names), len(labels), a.label_prefix))
    print("plan       %d rows" % len(rows))
    if rows:
        verified, no_label, no_ref, no_disk = [], [], [], []
        for r in rows:
            in_lab = r["label"] in labels
            in_ref = r["mesh"] in named
            on_disk = r["mesh"] in disk
            if in_lab and in_ref and on_disk:
                verified.append(r)
            else:
                if not in_lab:
                    no_label.append(r)
                if not in_ref:
                    no_ref.append(r)
                if not on_disk:
                    no_disk.append(r)
        print("-" * 74)
        print("CLAIMED rows                %d" % len(rows))
        print("VERIFIED  label+ref+disk    %d" % len(verified))
        print("  label absent in map       %d" % len(no_label))
        print("  mesh NOT in name map      %d" % len(no_ref))
        print("  mesh .uasset NOT on disk  %d" % len(no_disk))
        print("distinct meshes claimed     %d" % len({r["mesh"] for r in rows}))
        print("distinct meshes REFERENCED  %d" % len({r["mesh"] for r in rows
                                                     if r["mesh"] in named}))
        if no_label:
            print("  --- labels absent (first 15) ---")
            for r in no_label[:15]:
                print("   ABSENT   %-20s %s" % (r["label"], r["mesh"]))
        if no_ref:
            print("  --- mesh not referenced (first 15) ---")
            for r in no_ref[:15]:
                print("   NOREF    %-20s %s" % (r["label"], r["mesh"]))
        if no_disk:
            print("  --- mesh not on disk (first 15) ---")
            for r in no_disk[:15]:
                print("   NODISK   %-20s %s" % (r["label"], r["mesh"]))
        unplanned = sorted(labels - {r["label"] for r in rows})
        print("labels in map NOT in the plan: %d%s"
              % (len(unplanned), ("  e.g. " + ", ".join(unplanned[:8])) if unplanned else ""))
        claimed_actors = len(rows) + a.extra_expected
        print("script's actor claim = %d rows + %d apply-time = %d;  labels on disk = %d"
              % (len(rows), a.extra_expected, claimed_actors, len(labels)))
        res = {"map": os.path.basename(a.map), "bytes": len(b),
               "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(),
               "name_count": hdr["name_count"], "plan_rows": len(rows),
               "verified": len(verified), "label_absent": len(no_label),
               "mesh_not_referenced": len(no_ref), "mesh_not_on_disk": len(no_disk),
               "labels_in_map": len(labels), "unplanned_labels": len(unplanned),
               "distinct_meshes_claimed": len({r["mesh"] for r in rows}),
               "distinct_meshes_referenced": len({r["mesh"] for r in rows if r["mesh"] in named}),
               "no_label": [r["label"] for r in no_label],
               "no_ref": [r["label"] + "->" + r["mesh"] for r in no_ref]}
    else:
        res = {"map": os.path.basename(a.map), "plan_rows": 0}
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
        print("wrote %s" % a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))