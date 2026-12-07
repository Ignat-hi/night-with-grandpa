"""W17 JOB 4 + 5: start PIE over MCP (PlayMode_InViewPort), let the night run, then
count from the log AFTER the editor is dead.

w16_cs03_sweep.py:826-849 is the authority for why this is done from MCP:
  - LevelEditorSubsystem in 5.8 has NO editor_play_in_viewport; only
    editor_play_simulate, and SIMULATE HAS NO LOCAL PLAYER (SpectatorPawn for all
    samples, get_player_character -> None), which breaks the spawn receipt entirely.
  - InViewport is also what makes screenshots possible.
So StartPIE is called with playMode = PlayMode_InViewPort.
"""
import sys, json, time
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

APP = "EditorToolset.EditorAppToolset"
SCENE = "editor_toolset.toolsets.scene.SceneTools"
NIGHT_S = 400

m = MCP(); m.connect()

# assert the map before starting PIE: EditorStartupMap is the park anyway, but the
# night must be measured on the park and the name must be proved, not assumed.
cur = json.loads(m.call(SCENE, "get_current_level", {})["result"]["content"][0]["text"])
print("current level:", cur.get("returnValue"))
assert cur.get("returnValue") == "/Game/GrandpaNight/Maps/L_ParkNight"

d = json.loads(m.describe(APP)["result"]["content"][0]["text"])
if isinstance(d, dict): d = d.get("tools", [])
for x in d:
    if x.get("name", "").endswith("StartPIE"):
        print("StartPIE schema:", json.dumps(x.get("inputSchema"))[:700])

for opts in ({"playMode": "PlayMode_InViewPort"},
             {"PlayMode": "PlayMode_InViewPort"},
             {"options": {"playMode": "PlayMode_InViewPort"}}):
    try:
        r = m.call(APP, "StartPIE", opts)
        print("StartPIE %s -> %s" % (opts, r["result"]["content"][0]["text"][:220]))
    except Exception as e:
        print("StartPIE %s -> EXC %s" % (opts, e))

for i in range(24):
    time.sleep(10)
    try:
        s = json.loads(m.call(APP, "IsPIERunning", {})["result"]["content"][0]["text"])
        run = s.get("returnValue")
    except Exception as e:
        run = "err:%s" % e
    print("  t+%3ds IsPIERunning=%s" % ((i + 1) * 10, run))
    if run is True:
        print("PIE RUNNING")
        break

t0 = time.time()
while time.time() - t0 < NIGHT_S:
    time.sleep(15)
print("night window elapsed; stopping PIE")
try:
    m.call(APP, "StopPIE", {})
except Exception as e:
    print("StopPIE:", e)
json.dump({"ok": True}, open(r"E:\GNight\_staging\w17_pie_started.json", "w"))