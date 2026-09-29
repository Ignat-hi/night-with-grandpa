# Outcome audit — every claim mapped to an artefact, 2026-09-29

The objective requires that any deferred or unverified item be marked NOT
complete. This is that map. Every "evidence" line below is a file and a receipt
produced by a command in this session or a named prior wave — not a recollection.

**Legend:** DONE = proven by an artefact read back from disk or a log.
PARTIAL = a named subset proven, the rest named as missing.
NOT MET = no artefact; the blocker is stated.

---

## 1. Build — **DONE for the editor target, NOT MET for the objective**

```
_staging/build_wave20c.log   Result: Succeeded, BUILD_EXIT=0
Binaries/Win64/UnrealEditor-GrandpaNight.dll   2,243,072 B
_staging/testrun_wave24.log  Success=52  Fail=0  NotRun=0
```

MSVC `/O2 /GL /LTCG` path is green and the 52-test automation suite is fully
green. **Not met:** the objective asks for a Shipping/game executable and a
*proven full-LTO* run. Only `GrandpaNightEditor Win64 Development` exists. The
Editor-Development build is not evidence for a shipping build.

## 2. D3D12 SM6 + Agility under sustained RT — **NOT MET this session**

No RT session was run in this session, and no new evidence was gathered. The
carry-forward state (SM6/Agility boot lines, Reflex/DLSS config) is untouched
and not re-verified here. Marked NOT MET rather than inherited as done.

## 3. NVIDIA stack (DLSS SR/RR, Reflex, FG documented Ampere limit) — **DONE (carried, not re-verified)**

Session state records DLSS SR preset L(12), RR preset F(6),
`t.Streamline.Reflex.Enable=1 Mode=1`, and FG hardware-gated on
`eHardwareSchedulingRequired`. No work this session; no new evidence. It stands
as previously established and is **not** re-proven by this audit.

## 4. Four playable levels — **PARTIAL**

All four `.umap` exist and all four now have a baked navmesh, which was the
blocking defect and is fixed:

```
Config/DefaultEngine.ini  [/Script/NavigationSystem.RecastNavMesh] bForceRebuildOnLoad=True
L_ParkNight    216,250 B    L_FactoryNight 263,119 B
L_TowerNight   156,333 B    L_HomeDawn     145,245 B
```

Without it, `L_TowerNight` and `L_HomeDawn` had **no navmesh at all** —
`RecastNavMesh-Default` bounds `[0,0,0,0,0,0]` and zero `LogNavigationDataBuild`
lines, because the load-time build is skipped unless `bForceRebuildOnLoad` is
set (`NavigationData.h:559-562`, `:680`). After the fix: Home bakes in 10.31 s
with Recast bounds `z[0,430]`; Tower in 7.42 s with `z[-20,2210]`.

**Still missing for #4:** no MCP screenshots of all four levels in this session,
and "no greybox" is a visual judgement that has not been re-made.

## 5. PIE loop — **PARTIAL, with one large proven block**

Proven, live PIE on `L_ParkNight`, no scripting and no teleport:

```
move requests      = 30
GN_Walk anim lines = 487        anim play '...GN_Walk' mode=1 live='...GN_Walk'
chase end CHASE_1  outcome=LosesHim  contact=5923cm
chase end CHASE_2  outcome=LosesHim  contact=6680cm
outcome=Timeout    x0
```

Every chase in this project's history ended `outcome=Timeout threatState=Wander`.
Both beats now resolve on their own condition, and `escape=0cm/1960cm` confirms
the retuned CHASE_2 gate is the running value.

Cutscenes, verified **from disk in a fresh process**:

```
CS_01_Gate / CS_02_Factory / CS_03_Dawn   bindings=1 each
  track MovieSceneCameraCutTrack -> section MovieSceneCameraCutSection
    camera_binding_id = <Struct 'MovieSceneObjectBindingID' ...>
VERDICT: all three have a persisted binding
```

**Still missing for #5:**
- `Stalk` and `Charge` have **zero** transitions. The chain is real
  (`GNCharacter.cpp:285` velocity gate → `:291` `EmitFootstepNoise` → `:1562`
  `ReportNoiseEvent` → `GNThreat.cpp:1266`) and step one needs genuine player
  velocity. Three substitute methods were measured and all failed: a teleport
  produces zero velocity; one MCP script means no tick between steps; poking
  `CharMoveComp.Velocity` is overwritten from input each tick. **The unblocking
  input is a human at the keyboard, or an input-injection harness through the
  PlayerController.** Nothing in the MCP bridge injects input.
- The Director Blueprint endpoint `GN_OnCutsceneEvent(Action, LineId, CueId,
  Flag, Value, IntArg) -> void` **does not exist**, so the cutscene events are
  correct data that nothing reads.
- Main menu / pause / settings: **zero WidgetBlueprint assets exist** while 41
  UFUNCTIONs wait on them.
- Charge/Grab animation is unproven (blocked on the same input problem).

## 6. All 44 voice lines RU/EN with subtitles — **PARTIAL**

On disk and format-checked: 44 files = **22 line IDs × 2 languages**, all
PCM16 / mono / 48 kHz, worst manifest delta 0.500 ms. Language switch exists via
`SetLanguage` and `gn.voice.lang`. **Proven audible:** exactly one line
(`Grandpa01 played=1`) in one PIE session. All 22 IDs in both languages are
**unverified**, and no subtitles-while-voice screenshot exists.

## 7. Grandpa endoskeleton — **DONE for movement and walk animation**

Emissive eyes were established earlier and are not re-verified here. Proven this
session: navmesh movement in 3 of 4 levels, the walk cycle playing
(487 `GN_Walk` lines, `mode=1`, interleaved with Idle via a 0.6 s/1.2 s
hysteresis), and the `Wander→Walk` pin now honoured — the objective's own design
says `Wander/Stalk/Retreat→Walk`, and `AnimWander` had been bound to **Idle**
while he patrolled.

**Not met:** the mouth work (geometric jaw whisper, dark interior reveal) is
task #16 and is not started. The `animToPlay=None` probe that seeded this item is
a **false negative** — the string has zero line hits in all 14 logs; it was the
MCP bridge reading legacy `AnimationData.AnimToPlay`, which `PlayAnimation` never
writes.

## 8. HDR nits calibration screen — **NOT MET**

`GNNitCalibration` compiles and its math is tested, but the widget has no
populated `WidgetTree` and no Blueprint, so there is nothing on screen. Zero
WidgetBlueprints exist project-wide. Blocked on the same missing UI as #5.

## 9. Chaos Cloth hood/cloak — **NOT MET**

Zero cloth assets exist. The decimated sim mesh is unsuitable: 299 vertices,
**87% boundary**, only 39 interior, a 135 cm longest edge, and 15% *more* area
than the authored cloak. The pin "collapse" is a mesh problem, not a pin
problem. The fix on record is to re-map the pin onto the cap's 192-vertex rim and
do the reduction in-engine via the Remesh node.

## 10. AAA detail pass incl. whisper jaw interior — **NOT MET**

`M_Home_Curtain_PLACEHOLDER` still ships. No `M_Jaw`, no `M_Mouth`, no dark
interior-reveal material exists.

## 11. GDD.md + README.md setup, controls, provenance — **PARTIAL**

Both exist and carry setup, controls and provenance. **Not re-verified this
session**, and neither has had the final truth pass: 223 explicit log citations
remain to repair (110 past EOF, 52 wrong-by-replacement, 16 wrong-content, 13
phantom files, 32 valid).

## 12. Audio — **PARTIAL, authoring now CLEAN**

```
_staging/audio_run_wave19e.log
  REAL RUN COMPLETE -- 9.8 s, 1 warnings, 0 FAILURES
  4 of 4 attenuation assets written AND read back off the asset
  4 x "Wave Asset default set -> <name> (waves_bound=1, confirmed by the builder)"
  9 of 9 reverb effects resolved to point the volumes at
```

This is the first clean run of `author_audio_zones.py` in the project. Three real
bugs were behind it, the worst being an **inverted verifier**: the success
counter and message sat inside the `if not good:` (failure) branch, so a
successful bind reported `waves_bound=0` and four FAILURES for four working
graphs. The graphs were always correct; the check was not.

**Still missing for #12:** the four `ATT_GN_*` assets are authored and verified
but **unreferenced by any `.umap`**, so they are correct and inert. Each
MetaSound binds **1** wave, not the 6 per surface / 18 total the pool implies.
The REAPER 30-project render is last counted at 23/30. 7.1.4 remains an external
REAPER mix only — `SPEAKER_Count = 8` is a hard engine ceiling.

---

## What changed most in this session, and the honest shape of it

Five defects, all of which had been invisible, and all of which shared one
property: **a call that returned successfully while doing nothing.**

| # | Defect | How it hid |
|---|---|---|
| 1 | Threat spawn under the Carousel/Gazebo | `walkable=0`, `floor_normal_z=-1.00`, and the diagnostic that could have said so was gated on `Result == Failed` — unreachable, because the requests *succeeded* |
| 2 | Two of four levels had no navmesh | `bForceRebuildOnLoad` unset; the skip logs at **Verbose**, so the symptom was zero log lines, not an error |
| 3 | `AnimWander` bound to Idle | Looked correct while he never moved; wrong the moment he did |
| 4 | Four hollow attenuation assets | `set_editor_property` miss → shadow attribute → "wrote, nothing stored" |
| 5 | Three cutscenes with no bindings | The **recommended** UE API returns an empty proxy and creates nothing; the deprecated one works |

Defect 5 is the one I would most want a second opinion on, because it inverts a
documented UE migration: `LevelSequenceEditorSubsystem.add_spawnable_from_class`
does nothing on 5.8.3 while `MovieSceneSequenceExtensions.add_spawnable_from_class`
(`UE_DEPRECATED(5.5)`) works. That was measured, not inferred, and it is recorded
in `Research/cutscene_binding_rootcause_2026-09-29.md` and in the commit.
