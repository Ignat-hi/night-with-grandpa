"""Apply the review-driven corrections to the audit, the receipt and AGENTS.md.

Line-anchored and backslash-safe on purpose. Two traps already bit this work:
a `.tools\\audio` path arrives as a bell character when passed through JSON, and
`_staging\\testrun` arrives with a tab in it, so every edit whose search string
contained a path silently failed to match while looking identical on screen.
Here the search anchors are backslash-free substrings and the replacement text
carries %A% wherever a backslash belongs.
"""
import io
import sys

BS = chr(92)


def patch(path, edits):
    with io.open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    # Resolve every anchor to an index first, so edits cannot shift each other.
    resolved = []
    for anchor, new in edits:
        hits = [i for i, line in enumerate(lines) if anchor in line]
        if len(hits) != 1:
            print("  ABORT %s: anchor %r matched %d lines" % (path, anchor, len(hits)))
            return False
        resolved.append((hits[0], anchor, new))
    # Apply from the bottom up so earlier indices stay valid.
    for idx, anchor, new in sorted(resolved, reverse=True):
        block = new.replace("%A%", BS).split("\n")
        lines[idx:idx + 1] = block
        print("  %s:%d  %r -> %d line(s)" % (path, idx + 1, anchor[:46], len(block)))
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    return True


AUDIT = "Research/beta1_gap_audit_2026-10-26.md"
audit_edits = [
    # P1-1: the action counts were wrong; the conclusion (no camera cuts) stands.
    ("| P1-1 |",
     "| P1-1 | **The three cutscenes have no camera cuts.** The scripts carry dialogue, stings and "
     "gameplay flags — no camera key exists in the data | Open; needs editor authoring (Camera Cut "
     "track + spawnable `CineCameraActor`) or the existing `AGNShotDirectorActor` shot list, which is "
     "implemented but has zero callers | `CutsceneScripts%A%sCS_0{1,2,3}.json` re-counted 2026-10-26: "
     "`PlayVoiceLine` **9** (4/3/2), `PlaySting` **3**, `SetGameplayFlag` **9**, `CameraCut` **0**. "
     "⛔ The earlier \"PlayVoiceLine 3\" was the per-file count read as a total |"),

    # P2-1: the doc contradicted its own §1 row 5.
    ("| P2-1 |",
     "| P2-1 | ~~**UI is English-only**~~ — **REFUTED (see §1 row 5).** The menu is hand-rolled "
     "bilingual and a packaged run logs `menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'`; "
     "`GNMenuActionName`'s `TEXT(\"Play\")` is a **log identifier**, not a player label | What remains "
     "true is smaller: there is **no `Content%A%sLocalization`** (19 `LOCTEXT`/`NSLOCTEXT` hits in the "
     "module), so adding a third language needs code, not only a translation table |"),

    # Size accounting: Beta 0 measured, not remembered.
    ("* **Total**: 1605.3 MB",
     "* **Total**: **369 files, 1 683 325 858 B (1605.3 MB)**, measured from the staged tree. Beta 0 "
     "was **369 files, 1 683 317 746 B (1605.3 MB)**, so the delta is **+8 112 B** — the audio, and "
     "nothing else, which is what \"data only\" should look like.\n"
     "* ⛔ **The \"−19 MB is the mono 16-bit voice\" framing was wrong twice.** Beta 0's voice lane "
     "was *already* mono 16-bit (44 files, 48 kHz/16/1, measured from `HEAD` by "
     "`_staging%Aw49_baseline_measure.py`), so mono conversion has no delta against Beta 0; the "
     "−19.9 MB is stereo-24 → mono-16 measured against this session's own **intermediate** tree."),

    # Entry count: no artifact existed for 1833.
    ("* **Content container**:",
     "* **Content container**: `pakchunk0-Windows.pak` 12 565 945 B (`sha256 42A23CDA72F0…`), "
     "`pakchunk0-Windows.ucas` 719 676 480 B, `.utoc` 494 414 B — all three measured this session and "
     "**the pak hash matches Beta 0's**, so Beta 1 ships no new packaged content. The entry count "
     "**1833 is withdrawn**: no tool here parses the pak index, so it had no artifact."),

    # Night length.
    ("PAUSE_ROUNDTRIP_OK`, 200 s of night",
     "PAUSE_ROUNDTRIP_OK`, a full **360 s** night with"),

    # "refused all 44" -> what the log actually shows.
    ("refused all 44 voice lines",
     "refused **every voice line it reached** — 6 `voice refuse` events across the 4 distinct ids "
     "that run triggered (`_staging%Aw48_beta1dev_drive2.log:1873`), for a reason that applies to all "
     "44 (`USoundWaveProcedural::NumChannels` is hardcoded 1). ⛔ \"Refused all 44\" overstated it: "
     "the run never reached 44"),
]

AGENTS = "AGENTS.md"
agents_edits = [
    ("**180 350 976 B, 30.09 2:09:47**",
     "**180 829 184 B** (rebuilt 2026-10-26, sha256 `3A22E9CD1636…C1AF`, byte-identical to Beta 0's "
     "binary)"),
]

ok = True
ok &= patch(AUDIT, audit_edits)
ok &= patch(AGENTS, agents_edits)

# The receipt gained a duplicated heading when the placeholder line was filled in.
RECEIPT = "Research/beta1_receipt_2026-10-26.md"
with io.open(RECEIPT, encoding="utf-8") as fh:
    rl = fh.read().split("\n")
dupes = [i for i in range(1, len(rl))
         if rl[i].startswith("### 4.1 After the voice fix")
         and rl[i - 1].startswith("### 4.1 After the voice fix")]
if dupes:
    for i in reversed(dupes):
        print("  %s:%d duplicate heading removed" % (RECEIPT, i + 1))
        del rl[i]
    with io.open(RECEIPT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rl))
else:
    print("  %s: no duplicate 4.1 heading found" % RECEIPT)

sys.exit(0 if ok else 1)
