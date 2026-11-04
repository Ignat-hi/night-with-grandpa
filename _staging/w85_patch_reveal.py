"""Gate the objective reveal on the cutscene, in GrandpaNightGameMode.cpp.

Same reason as the header patch: the file is tab-indented and hand edits keep
missing on whitespace. This locates the block by its own comment text and
rewrites it with explicit tabs.
"""
import io
import sys

PATH = r"E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp"

with io.open(PATH, "r", encoding="utf-8-sig", newline="") as f:
    raw = f.read()
had_bom = raw.startswith("\ufeff")
text = raw.lstrip("\ufeff")
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.split(nl)

if "hud objective deferred reason=cutscene-playing" in text:
    print("ALREADY PATCHED")
    sys.exit(0)

anchor = "// The objective line, once, after the intro cutscene has had its say"
hits = [i for i, ln in enumerate(lines) if ln.strip() == anchor]
if len(hits) != 1:
    raise SystemExit("anchor count=%d, expected 1" % len(hits))
start = hits[0]

# The block ends at the first line that is exactly one tab + "}" after the
# closing brace of the `if`, i.e. after the log call and its continuation.
end = start
seen_if_body = False
while end < len(lines) - 1:
    end += 1
    if lines[end].strip() == "}" and lines[end].startswith("\t}") and not lines[end].startswith("\t\t"):
        if seen_if_body:
            break
    if lines[end].strip().startswith("UE_LOG(") or lines[end].strip().startswith("bObjectiveShown = true;"):
        seen_if_body = True

new = [
    "\t// The objective line, once, after the intro cutscene has had its say",
    "\t// (UI_SPEC.md 5.2: \"past the intro cutscene\"). Guarded on the same",
    "\t// early-outs as everything below it, so a night that is already lost never",
    "\t// reveals an instruction the player cannot use.",
    "\t//",
    "\t// The delay is a MINIMUM and the cutscene is a veto. A delay alone put the",
    "\t// line on screen 61 frames before `CS_01_Gate` reported FINISHED, over the",
    "\t// cutscene's last shot (`_staging/w84_hud.log:1936` vs `:1942`) - the render",
    "\t// gate caught it, not an assertion, because \"the line was shown\" and \"the",
    "\t// line was shown at the right moment\" are different claims.",
    "\tif (HudWidget && !bObjectiveShown)",
    "\t{",
    "\t\tconst bool bCutscenePlaying = IsCutscenePlaying();",
    "\t\tif (UGNHudWidget::ShouldRevealObjective(",
    "\t\t\t\tNightElapsedSeconds, ObjectiveRevealDelaySeconds, bCutscenePlaying))",
    "\t\t{",
    "\t\t\tbObjectiveShown = true;",
    "\t\t\tHudWidget->ShowObjective();",
    "\t\t\tUE_LOG(LogGNLog, Log,",
    "\t\t\t\tTEXT(\"[GNLog] hud objective revealed elapsed_s=%.3f delay_s=%.2f cutscene=0\"),",
    "\t\t\t\tNightElapsedSeconds, ObjectiveRevealDelaySeconds);",
    "\t\t}",
    "\t\telse if (bCutscenePlaying",
    "\t\t\t&& !bObjectiveDeferredLogged",
    "\t\t\t&& NightElapsedSeconds >= ObjectiveRevealDelaySeconds)",
    "\t\t{",
    "\t\t\t// Logged once. Without this line the deferral is invisible in the",
    "\t\t\t// receipt: the reveal line alone cannot distinguish \"waited for the",
    "\t\t\t// cutscene\" from \"the delay was simply longer\".",
    "\t\t\tbObjectiveDeferredLogged = true;",
    "\t\t\tUE_LOG(LogGNLog, Log,",
    "\t\t\t\tTEXT(\"[GNLog] hud objective deferred reason=cutscene-playing elapsed_s=%.3f delay_s=%.2f\"),",
    "\t\t\t\tNightElapsedSeconds, ObjectiveRevealDelaySeconds);",
    "\t\t}",
    "\t}",
]

print("replacing lines %d..%d (%d lines) with %d" % (start + 1, end + 1, end - start + 1, len(new)))
lines[start:end + 1] = new

out = nl.join(lines)
if had_bom:
    out = "\ufeff" + out
with io.open(PATH, "w", encoding="utf-8-sig", newline="") as f:
    f.write(out)
print("PATCHED")
