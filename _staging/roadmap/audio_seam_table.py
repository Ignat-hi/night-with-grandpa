"""Merge the seam + w47 + loudness JSONs into one markdown row per cue."""
import json
import os

R = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(R, name), encoding="utf-8") as fh:
        return json.load(fh)


seam_b = {r["file"]: r for r in load("audio_seam_before.json")["rows"]}
seam_a = {r["file"]: r for r in load("audio_seam_after.json")["rows"]}
w47_b = {r["file"]: r for r in load("w47_before.json")["rows"]}
w47_a = {r["file"]: r for r in load("w47_after.json")["rows"]}
loud_b = {r["file"]: r for r in load("loudness_before.json")["rows"]}
loud_a = {r["file"]: r for r in load("loudness_after.json")["rows"]}
# Runtime loop table, re-read from Source/GrandpaNight/GNAudioDirector.cpp:360-364:
# the engine re-queues these five on a circular timeline.
RUNTIME_LOOPS = {"MUS_Menu_Title.wav", "MUS_Ambient_Park.wav",
                 "MUS_Ambient_Factory.wav", "MUS_Chase_1.wav",
                 "MUS_Chase_2.wav"}
# Generator's LOOPABLE set (Audio/Music/_build/deliver_engine.py:53-58) also
# contains CS_FINALE; the C++ table deliberately plays it as a one-shot (:352-358).
GEN_LOOPS = RUNTIME_LOOPS | {"CS_FINALE_Escape_Dawn.wav"}

def loop_state(f):
    if f in RUNTIME_LOOPS:
        return "runtime"
    if f in GEN_LOOPS:
        return "gen-only (one-shot in C++)"
    return "no"


hdr = ("| file | loop? | frames (before=after) | first frame L/R LSB24 | "
       "last frame LSB24 before -> after | seam LSB24 before -> after | "
       "LUFS-I before/after | true peak dBTP before/after | clip ch | verdict | "
       "sha256 before -> after |")
print(hdr)
print("|---|---|---|---|---|---|---|---|---|---|---|")
for f in sorted(seam_b):
    b, a = seam_b[f], seam_a[f]
    lb, la = loud_b[f], loud_a[f]
    wb, wa = w47_b[f], w47_a[f]
    first = "[%d, %d]" % tuple(b["first_frame"])
    last = "[%d, %d] -> [%d, %d]" % (tuple(b["last_frame"]) + tuple(a["last_frame"]))
    print("| %s | %s | %d | %s | %s | %d -> %d | %.2f / %.2f | %.3f / %.3f | %d | %s | `%s` -> `%s` |"
          % (f, loop_state(f),
             b["frames"], first, last, b["seam_lsb24"], a["seam_lsb24"],
             lb["lufs"], la["lufs"], wb["true_peak_dbtp"], wa["true_peak_dbtp"],
             wa["channels_clipping"], wa["verdict"],
             b["sha256"], a["sha256"]))
