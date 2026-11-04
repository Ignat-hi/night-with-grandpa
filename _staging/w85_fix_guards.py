"""Fix the inverted TestFalse/TestTrue guards in the new HUD test.

`FAutomationTestBase::TestFalse` returns TRUE ON PASS, like TestTrue and
TestEqual (AGENTS.md §3 trap 8 records the same mistake shipping in
MixerStateDump). The first version of this test wrote

    if (TestFalse(...)) { return false; }

which aborts exactly when the assertion passes, and the suite reported the
classic symptom: `[Error] Test ... failed, but no errors were logged`
(`_staging/testrun_w85_nullrhi_nullrhi.log`).

Scoped to the new test only: other tests in this file may use a different,
deliberate idiom.
"""
import io

PATH = r"E:\GNight\Source\GrandpaNight\Tests\GNHudWidgetTests.cpp"

with io.open(PATH, "r", encoding="utf-8-sig", newline="") as f:
    raw = f.read()
had_bom = raw.startswith("\ufeff")
text = raw.lstrip("\ufeff")
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.split(nl)

start = next(i for i, ln in enumerate(lines) if "FGNHudObjectiveWaitsForTheCutscene::RunTest" in ln)
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("IMPLEMENT_SIMPLE_AUTOMATION_TEST"))

changed = 0
for i in range(start, end):
    before = lines[i]
    lines[i] = lines[i].replace("if (TestFalse(TEXT(", "if (!TestFalse(TEXT(")
    lines[i] = lines[i].replace("if (TestTrue(TEXT(", "if (!TestTrue(TEXT(")
    if lines[i] != before:
        changed += 1

if changed != 4:
    raise SystemExit("expected 4 guard lines, changed %d - aborting rather than half-patching" % changed)

out = nl.join(lines)
if had_bom:
    out = "\ufeff" + out
with io.open(PATH, "w", encoding="utf-8-sig", newline="") as f:
    f.write(out)
print("PATCHED %d guards in lines %d..%d" % (changed, start + 1, end))
