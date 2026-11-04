"""Rewrite the objective-delay contract in GrandpaNightGameMode.h.

WHY A SCRIPT. The header is tab-indented and every hand-written edit attempt
missed on whitespace, which is the harness telling me to stop guessing at
indentation. This reads the real lines, finds the block by its own text, and
re-emits it with explicit tabs.

Idempotent: if the new wording is already present it exits 0 without writing.
"""
import io
import sys

PATH = r"E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.h"

with io.open(PATH, "r", encoding="utf-8-sig", newline="") as f:
    raw = f.read()

had_bom = raw.startswith("\ufeff")
text = raw.lstrip("\ufeff")
# Keep the file's own line endings: this repo's C++ is CRLF.
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.split(nl)

if "ShouldRevealObjective" in text and "bObjectiveDeferredLogged" in text:
    print("ALREADY PATCHED")
    sys.exit(0)

anchor = "Real seconds of night before the objective line appears."
hits = [i for i, ln in enumerate(lines) if ln.strip() == "* " + anchor]
if len(hits) != 1:
    raise SystemExit("anchor count=%d, expected 1" % len(hits))

start = hits[0] - 1  # the opening /**
assert lines[start].strip() == "/**", lines[start]

end = hits[0]
while lines[end].strip() != "*/":
    end += 1

new_doc = [
    "\t/**",
    "\t * MINIMUM real seconds of night before the objective line appears.",
    "\t *",
    "\t * UI_SPEC.md 5.2 puts the line \"past the intro cutscene\". This delay alone",
    "\t * does NOT achieve that, and the claim it used to carry here - \"the",
    "\t * cutscene ends about five seconds after the click\" - was inherited and",
    "\t * wrong. Measured in a packaged process: `menu play RESUMED` at frame 171",
    "\t * and `cutscene endpoint FINISHED` at frame 710, so `CS_01_Gate` runs about",
    "\t * 9.0 s, and an 8.0 s delay revealed the line at frame 649 - 61 frames",
    "\t * BEFORE the cutscene ended, on top of its last shot",
    "\t * (`_staging/w84_hud.log:1936` reveal vs `:1942` FINISHED).",
    "\t *",
    "\t * So the delay is a floor and IsCutscenePlaying() is a veto: see",
    "\t * UGNHudWidget::ShouldRevealObjective. Eight seconds stays the floor",
    "\t * because the intro releases input at 1.0 s, so a cutscene shorter than",
    "\t * that must still not put the line up the instant the player can move.",
    "\t */",
]
lines[start:end + 1] = new_doc

# The two new members go directly after bObjectiveShown, which is the piece of
# state they belong beside.
shown = [i for i, ln in enumerate(lines) if ln.strip() == "bool bObjectiveShown = false;"]
if len(shown) != 1:
    raise SystemExit("bObjectiveShown count=%d, expected 1" % len(shown))
at = shown[0]

extra = [
    "",
    "\t/**",
    "\t * True once the deferral has been logged, so the reason the line is late",
    "\t * appears exactly once instead of every frame the cutscene outlasts it.",
    "\t * A log throttle, never a behaviour switch.",
    "\t */",
    "\tbool bObjectiveDeferredLogged = false;",
    "",
    "\t/**",
    "\t * True while a `CS_*` cutscene owns the camera.",
    "\t *",
    "\t * Iterates rather than reading a cached pointer, for the reason",
    "\t * SpawnCutsceneEndpoint() records (:2635-2637): a level may place an",
    "\t * endpoint by hand and a cache would be null in exactly the case that",
    "\t * matters. Only called until the objective has been revealed once, so the",
    "\t * cost is bounded to the first ten seconds of a night.",
    "\t */",
    "\tbool IsCutscenePlaying() const;",
]
lines[at + 1:at + 1] = extra

out = nl.join(lines)
if had_bom:
    out = "\ufeff" + out
with io.open(PATH, "w", encoding="utf-8-sig", newline="") as f:
    f.write(out)
print("PATCHED lines %d..%d (+%d)" % (start + 1, end + 1, len(extra)))
