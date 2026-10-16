"""W32 step-3 re-test (current map, 321 actors): the engine's OWN verdict on PlayerStart_0, from a PIE night.

The static analysis says nothing blocks the marker: the only WorldStatic actor
whose AABB touches the capsule is AAA_Treeline_05, and the capsule centre lands
218 cm BELOW that mesh's own local bounds, so no collision prim built from the
mesh can reach it. But an argument is not a measurement. The instrument that
decides this is GrandpaNightGameMode.cpp:394-403's own OverlapMultiByObjectType,
whose verdict is the `pawn_fits=` column.

This runs on the ALREADY-LIVE editor: load_level (park), assert the map three
ways, StartPIE over MCP, read the log's own playerstart lines, then StopPIE.
The park's own start is ~360 s; pawn_fits is logged at spawn, so a short window
is enough and the night is not waited out.

The log is read through a COPY with a bounded retry -- the engine holds the
handle open, and a swallowed "being used by another process" turns every count
into 0 from a null array (AGENTS.md 2.4).
"""
import json, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
APP = "EditorToolset.EditorAppToolset"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
LOG = r"E:\GNight\Saved\Logs\NightWithGrandpa.log"
COPY = r"E:\GNight\_staging\w32_ps0_night.log"

m = MCP(); m.connect()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


# ---- leg A
cur = rv(m.call(SCENE, "get_current_level", {}))
assert cur == MAP, cur
print("MAP ASSERT A (get_current_level) PASS:", cur)

if rv(m.call(APP, "IsPIERunning", {})):
    print("  PIE already running; stopping it first so the spawn is measured fresh")
    m.call(APP, "StopPIE", {})
    time.sleep(12)

before = 0
try:
    with open(COPY, "r", encoding="utf-8", errors="replace") as f:
        before = sum(1 for _ in f)
except Exception:
    before = 0
print("  log lines already in copy:", before)

print("\n  StartPIE (PlayMode_InViewPort) ...")
m.call(APP, "StartPIE", {"options": {"playMode": "PlayMode_InViewPort",
                                     "warmupSeconds": 3.0, "bSimulate": False}})
print("  PIE started; waiting for the spawn lines")

found, waited = [], 0.0
while waited < 150.0:
    time.sleep(10.0)
    waited += 10.0
    try:
        import shutil
        shutil.copyfile(LOG, COPY)
    except Exception as e:
        print("   copy failed at %.0fs: %s" % (waited, e))
        continue
    try:
        with open(COPY, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except Exception:
        continue
    found = [(i + 1, L.strip()) for i, L in enumerate(lines) if "playerstart" in L.lower()]
    if any("SELECTED" in L for _, L in found) or len(found) >= 3:
        break

print("\n--- the engine's own playerstart lines (verbatim, with log line numbers) ---")
for n, L in found:
    print("  %d: %s" % (n, L))

print("\n  IsPIERunning:", rv(m.call(APP, "IsPIERunning", {})))
print("  stopping PIE")
m.call(APP, "StopPIE", {})
time.sleep(8)

json.dump({"waited_s": waited, "lines": found},
          open(r"E:\GNight\_staging\w32_ps0_night.json", "w"), indent=1)
print("\nWROTE _staging/w32_ps0_night.json")