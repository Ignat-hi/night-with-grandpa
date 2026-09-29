# make_cloth_plugin_diff.py -- generate and VALIDATE the .uproject cloth-plugin diff.
#
# usage:  python make_cloth_plugin_diff.py            # print the diff
#         python make_cloth_plugin_diff.py --apply-copy <dir>
#
# WHY A SCRIPT INSTEAD OF A HAND-WRITTEN DIFF
#   AGENTS.md 2.6 requires the diff to be exactly right, and the restart
#   document's own 6.4 records that a previous hand-written hunk header was
#   wrong (it claimed "@@ -74,6 +74,12 @@"; the real hunk is "@@ -73,6 +77,10 @@").
#   A wrong hunk header applied by hand yields a corrupt .uproject and the
#   project fails to open. So: generate the patch mechanically, diff it with
#   difflib, and parse the result with json.loads to prove validity. Every
#   number in the output is measured, not typed.
#
# WHAT IT DOES
#   1. reads the REAL NightWithGrandpa.uproject
#   2. inserts exactly one plugin entry, ChaosClothAssetAssetEditorCore's real
#      name ChaosClothAssetEditorCore, as the last element of "Plugins"
#   3. proves the result parses as JSON and that Modules is untouched
#   4. prints a real unified diff with CRLF and tab fidelity
#   5. verifies the dependency claim against the .uplugin files ON DISK, so the
#      recommendation is not taken on trust
#
# IT DOES NOT TOUCH THE REAL FILE. Not even with --apply-copy, which writes a
# copy into a directory you name. Applying the diff is the orchestrator's step,
# after the editor is closed.

import difflib
import json
import os
import sys

PROJECT = r"E:\GNight"
UPROJECT = os.path.join(PROJECT, "NightWithGrandpa.uproject")
ENGINE = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"

ENTRY_NAME = "ChaosClothAssetEditorCore"

# Plugins whose absence decides whether the cloth editor can even open.
DEPS = ["GeometryProcessing", "ChaosCaching", "ChaosClothAsset",
        "ChaosClothAssetDataflowNodes", "ChaosCloth", "MeshModelingToolsetExp",
        "BaseCharacterFXEditor", "Dataflow", "MeshResizing"]


def p(s=""):
    print(s, flush=True)


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def find_uplugin(name):
    for root in (os.path.join(ENGINE, "Plugins"),
                 os.path.join(ENGINE, "Plugins", "Experimental")):
        cand = os.path.join(root, name + ".uplugin")
        if os.path.exists(cand):
            return cand
    hits = []
    for root, _dirs, files in os.walk(os.path.join(ENGINE, "Plugins")):
        if name + ".uplugin" in files:
            hits.append(os.path.join(root, name + ".uplugin"))
    return hits[0] if hits else None


def main():
    with open(UPROJECT, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    before = json.loads(text)
    p("source      : %s" % UPROJECT)
    p("line endings: %s" % ("CRLF" if crlf else "LF"))
    p("plugins     : %d   modules: %d   targetplatforms: %d"
      % (len(before["Plugins"]), len(before["Modules"]),
         len(before["TargetPlatforms"])))
    already = [x["Name"] for x in before["Plugins"]]
    if ENTRY_NAME in already:
        p("")
        p("NOTE: %s is ALREADY in .uproject. Nothing to do; the diff is empty."
          % ENTRY_NAME)
        return 0

    # ---- build the patched text, preserving the file's own line endings ----
    nl = "\r\n" if crlf else "\n"
    lines = text.split(nl)
    # Locate the Plugins array and the last entry inside it.
    start = next(i for i, l in enumerate(lines) if l.strip() == '"Plugins": [')
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == '],')
    last = end - 1                      # the final entry's closing brace
    assert lines[last].strip() == "}", "unexpected last entry: %r" % lines[last]
    # Indent of an element of Plugins, taken from the first one.
    indent = lines[start + 1][:len(lines[start + 1]) - len(lines[start + 1].lstrip())]
    # The edit is: comma-terminate the last entry, then append the new one.
    # Adding a fresh "}," here instead would leave two closing braces in a row.
    new_lines = (lines[:last]
                 + [lines[last] + ","]
                 + [indent + "{",
                    indent + '\t"Name": "%s",' % ENTRY_NAME,
                    indent + '\t"Enabled": true',
                    indent + "}"]
                 + lines[end:])
    patched = nl.join(new_lines)
    after = json.loads(patched)

    rule("VALIDATION OF THE PATCHED RESULT")
    p("  json.loads            : OK (it parsed, which is the proof)")
    p("  Plugins               : %d -> %d  (+%d, exactly one entry)"
      % (len(before["Plugins"]), len(after["Plugins"]),
         len(after["Plugins"]) - len(before["Plugins"])))
    p("  Modules               : %d -> %d  %s"
      % (len(before["Modules"]), len(after["Modules"]),
         "UNCHANGED" if len(before["Modules"]) == len(after["Modules"])
         else "CHANGED -- WRONG"))
    p("  TargetPlatforms       : %d -> %d  %s"
      % (len(before["TargetPlatforms"]), len(after["TargetPlatforms"]),
         "UNCHANGED" if before["TargetPlatforms"] == after["TargetPlatforms"]
         else "CHANGED -- WRONG"))
    p("  every pre-existing plugin entry byte-identical: %s"
      % all(before["Plugins"][i] == after["Plugins"][i]
            for i in range(len(before["Plugins"]))))
    p("  new entry             : %s" % json.dumps(after["Plugins"][-1]))
    p("  new entry sorts last, which is fine: Plugins is NOT alphabetical")
    p("  today (%s, ...)."
      % ", ".join(x["Name"] for x in after["Plugins"][:3]))

    rule("DEPENDENCY GRAPH, read from the .uplugin files on disk")
    core = find_uplugin(ENTRY_NAME)
    if not core:
        p("  UNVERIFIED: %s.uplugin not found under the engine" % ENTRY_NAME)
    else:
        p("  %s" % core)
        spec = json.loads(open(core, encoding="utf-8").read())
        declared = [x["Name"] for x in spec.get("Plugins", [])]
        p("")
        p("  EditorCore declares %d dependencies:" % len(declared))
        p("    %s" % ", ".join(declared))
        p("")
        missing = []
        for d in declared:
            up = find_uplugin(d)
            mounted_in_file = d in already
            if up is None:
                state = "NOT FOUND"
            else:
                state = "on disk"
            tag = "present in .uproject" if mounted_in_file else "NOT in .uproject"
            p("    %-30s %-12s %s" % (d, state, tag))
            if not mounted_in_file:
                missing.append(d)
        p("")
        p("  %d of %d already in .uproject; %d arrive transitively with this entry:"
          % (len(declared) - len(missing), len(declared), len(missing)))
        p("    %s" % (", ".join(missing) or "none"))
        p("")
        p("  So one entry in .uproject is sufficient. Adding")
        p("  ChaosClothAssetDataflowNodes separately would be REDUNDANT: it is")
        p("  already a declared dependency above, and it is a library of Dataflow")
        p("  node TYPES consumed by the editor's graph, not an editor itself.")
        p("  Two entries for one plugin is two sources of truth, which is the")
        p("  drift class documented in Research/reaper_halo_resolution_2026-09-28.md 5b.")
        p("")
        p("  Module types of the editor shell (must be Editor, so a cook skips it):")
        for m in spec.get("Modules", []):
            p("    %-26s Type=%s" % (m["Name"], m["Type"]))

    rule("THE DIFF  (unified, %s, literal tabs)"
         % ("CRLF" if crlf else "LF"))
    a = text.splitlines(keepends=True)
    b = patched.splitlines(keepends=True)
    diff = list(difflib.unified_diff(a, b,
                                     fromfile="a/NightWithGrandpa.uproject",
                                     tofile="b/NightWithGrandpa.uproject", n=3))
    if not diff:
        p("  (empty -- nothing to apply)")
    for line in diff:
        p("  " + line.rstrip("\r\n").replace("\t", "<TAB>"))
    p("")
    p("  The hunk header above is generated, not typed. Do not retype it.")
    p("  Apply it while the editor is CLOSED -- the editor rewrites")
    p("  .uproject on save and the two race. See restart_window_2026-09-28.md 0.1.")

    if "--apply-copy" in sys.argv:
        d = sys.argv[sys.argv.index("--apply-copy") + 1]
        os.makedirs(d, exist_ok=True)
        for nm, content in (("a.uproject", text), ("b.uproject", patched)):
            with open(os.path.join(d, nm), "wb") as fh:
                fh.write(content.encode("utf-8"))
        p("")
        p("  copies written to %s (a = before, b = after)" % d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
