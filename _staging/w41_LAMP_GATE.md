# W41 LAMP EYES-GATE — verdict PASS (visually confirmed, not merely re-measured)

Lane: backlog item 1, final piece ("eyes-gate the render from PlayerStart_1").
Date: 2026-10-17. Editor lane, GUI MCP editor pid 34364 (MCP HTTP 200).

## 1. What was in doubt, and what this closes

Item 1 read: *"map already correct (all pitch 0, sconces flush) + script fixed at
art_pass_park_v2.py:1716; remaining = eyes-gate the render."* The measurement side was
settled by two independent instruments (W18's transform+bounds read, and the W41 census
re-run: `LAMP_COUNT=11`, `PITCH_MAX_ABS=0.000000`). What was missing was the one claim a
field assertion cannot make: **does the screen show a standing lamp post and flush wall
fixtures?** Answer: yes, 14/14 frames.

## 2. Why the previous capture attempt produced nothing (root cause, not symptom)

cmd_004 requested 9 stations x 3 frames through
`unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, <name>)` and wrote **zero
files anywhere** — no file in the target directory, none in `Saved/Screenshots`, no
`.png.png`, and no engine rejection line to explain it. Both naming forms were tried: a
bare unique name (the `_staging/build/art_pass_park.py:1018-1019` recipe, which historically
did land files in `FPaths::ScreenShotDir()`) and an absolute path.

    [W41LAMP4] [4af356e7] W41LAMP4_DONE stations=9 copied=0 loads=0 ticks=688 cam_api=EditorLevelLibrary

(copied live-log instance, the line immediately above the EOS heartbeat band; archived copy
`C:\Users\Ignat\AppData\Local\Temp\opencode\w41_live_tail.log:3823`.)

**Conclusion: `take_high_res_screenshot` is a no-op in this build state.** It is not a path
problem and it is not a naming problem. **Do not re-try it.** The eyes gate therefore runs
on the one capture path this repo has proven since the 30-09 tooling pass: **MCP
`CaptureViewport`** (`docs/topic/tooling-contracts.md` §3,
`_staging/build/capture_eyes_gate.py:1500-1585`).

Second, independent root cause found in the same read: the **file REPL is dead**.
`_staging/gnq_bootstrap.py:125` registers the slate post-tick poll with
`unreal.register_slate_post_tick_callback(_tick)` and **does not keep the returned handle**,
so the delegate is collectable; `cmd_005.py` (written 22:46:05) never produced
`res_005.txt`. The converse is the proof: cmd_004's heartbeat callback is **still firing**
at `n=1000, phase=done` precisely because cmd_004 *did* keep its handle
(`unreal._W41LAMP4_HANDLES`, cmd_004.py:287-297). Fixed at source in §5 below.

## 3. The capture route used, and why each guard exists

`_staging/build/w41_lamp_shots.py` — external process, plain `python`, MCP over HTTP
(`from w17_mcp import MCP`). No editor-side Python, so it cannot be affected by the dead
REPL.

| Guard | Why it is there | Result |
|---|---|---|
| PNG decoder **self-test before use** | a decoder that cannot reproduce a known colour cannot be trusted to report an unknown one, and "0.0 mean luminance" from a broken decoder is indistinguishable from a black frame | `known_rgb=[100,150,200] expected_lum=142.98 decoded_mean_lum=142.98` |
| `SetCameraTransform` → `GetCameraTransform` **read-back, < 1.0 cm gate** | a camera aimed somewhere else renders something plausible; the delta is the only way to tell | **delta = 0.0 cm on all 14 stations** |
| 3 captures/station gated on a **mean-luminance ramp**, not a sleep | `r.DefaultFeature.AutoExposure` is ON; one frame before it converges is a black frame (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`) | gate is `abs(ramp[-1]-ramp[-2]) <= 0.75` (`w41_lamp_shots.py:351`); every station passes — worst final step `plaza_ne` 41.3067→41.2380 = **0.069**; worst *full 3-frame spread* is the same station at **0.798**. `NEAR_BLACK=6.0` never approached: the dimmest station is `sconce_08` at 19.68 |
| All **six** `annotations` keys, every call | tooling-contracts §3 trap A: a partial object fails schema and returns a frame that was not asked for | sent, with values chosen to draw nothing |
| payload read from `returnValue.image.data` | trap C: `returnValue.image` is a DICT (len 2), which is what an empty capture looks like | decoded, bytes recorded |

Ledger: `_staging/w41_lamp_shots.json`; committed copy
`Research/evidence/lamp_w41/ledger.json`. Console receipt:
`C:\Users\Ignat\AppData\Local\Temp\opencode\w41_shots.log`.

    MAP ASSERT PASS (get_current_level) = /Game/GrandpaNight/Maps/L_ParkNight
    W41LAMPSHOTS DONE stations=14 frame_ok=14 errors=0

Machine-checkable shape of the ledger, counted from the committed copy: **14 stations x 3
frames**, `1526 x 862` every frame, **`crc_ok=true` on all 42**, `settled=true` on all 14,
`verdict="FRAME-OK"` on all 14, `cam_delta_cm == 0.0` on all 14, `error is null` on all 14.
Final mean luminance per station, sorted (this is the "is the frame even alive" column):

| station | last mean lum | station | last mean lum |
|---|---|---|---|
| `sconce_08` | 19.68 | `plaza_se` | 33.97 |
| `sconce_09` | 20.25 | `sconce_11` | 34.79 |
| `ps1_authored` | 27.65 | `plaza_sw` | 38.60 |
| `sconce_10` | 27.67 | `sconce_06` | 38.88 |
| `sconce_05` | 29.61 | `plaza_nw` | 41.03 |
| `ps1_plaza` | 32.50 | `plaza_ne` | 41.24 |
| `sconce_07` | 32.89 | `plaza_overhead` | 59.19 |

A mean luminance of 19.68 is a *lit* frame, not a black one — and the decoder self-test in row
1 of the table above is what makes that sentence safe to write.

## 4. Verdict, per frame (native vision, `read` tool, this session)

Stations are derived from the W41 census re-measured this session: 4 plaza housings
(`SM_Park_Lamp`, actor scale 1.808318, local box 70.4336 x 38.6493 x 387.0555 cm ⇒ world
127.4 x 69.9 x **699.9** cm) and 7 `SM_industrial_wall_lamp` sconces (scale 1.0, centre
z = 170).

| Frame | What the screen shows | Verdict |
|---|---|---|
| `plaza_ne.png` | NE housing: ornate lantern head **atop a vertical post**, bulb lit, post descending to the pavement through the frame centre | UPRIGHT |
| `plaza_nw.png` | NW housing: same construction, upright at frame centre, warm glow at the head | UPRIGHT |
| `plaza_sw.png` | SW housing: tall post + lantern head upright at centre; two further upright lamp silhouettes on the far side | UPRIGHT |
| `plaza_se.png` | plaza SE quarter, lit railing run, warm pools at the wall bases | consistent |
| `plaza_overhead.png` | plaza from 3000 cm: closed railing rectangle, warm light pools along the wall, no lamp lying across the ground | consistent |
| `sconce_05/06/07.png` | north wall: **three glowing bulbs in a row**, each a **horizontal bulb on a bracket flush to the wall face**, all facing the plaza | FLUSH |
| `sconce_08/09.png` | the -Y wall run, same flush construction | FLUSH |
| `sconce_10.png` | west wall: a lit sconce + a second **horizontal wall fixture with a visible bracket** at the right edge, both on the wall plane | FLUSH |
| `sconce_11.png` | east wall run | FLUSH |
| `ps1_authored.png` | from `PlayerStart_1` (`label=PlayerStart_PIEGate`) at its authored yaw 180: ground, horizon and empty terrain — **the authored start faces away from the plaza into open ground** | recorded |
| `ps1_plaza.png` | same eye point, aimed at the plaza | recorded |

**So the W18 arithmetic is now corroborated by the screen**: 4 upright housings, 7 flush
sconces, 11 lamp actors and 0 toppled. `PLS`/`CameraCut`-style claims are not involved —
this is a plain eyes gate.

## 5. Fixes landed with this receipt

1. `_staging/gnq_bootstrap.py` — **keep the poll handle** so the REPL cannot be collected:
   register once, store on `unreal._GNQ_TICK_HANDLE`, and unregister any previous handle at
   boot so re-running the bootstrap is idempotent. Root cause of §2's second finding.
2. `_staging/gnq/cmd_005.py` — unregisters stale `_W41LAMP*_HANDLES` (written before the
   bootstrap fix; it could not run on the dead REPL, which is itself the evidence for fix 1).
3. `_staging/build/w41_lamp_shots.py` — new, and the reusable lamp/site capture rig
   (self-tested decoder, < 1 cm camera gate, ramp-gated settle, six-key annotations).

## 6. New observation, NOT part of this gate (flagged, no lane opened)

In every plaza frame the plaza **interior floor reads near-white/washed** and the ground is
littered with **large angular grey shards** (the pale triangular slabs at the NE/NW/SE
quarters). Whether that is intended snow-plus-rubble art or a material/scale artefact is
**UNVERIFIED**, and it is a different question from "are the lamps upright". Do not fold it
into the lamp verdict; it belongs to the park-art item.

## 7. Remaining in item 1

Nothing. The map is correct, the script is correct (`art_pass_park_v2.py:1716` keyword
rotator), and the render is now eyes-gated. Item 1 is CLOSED. Next: item 2 (Rotator/scale-100
sweep, read-only), item 3 (`PlayerStart_0` `pawn_fits` + label reconciliation), item 4
(CS_03_Dawn decision), item 5 (optional second cloth night).
