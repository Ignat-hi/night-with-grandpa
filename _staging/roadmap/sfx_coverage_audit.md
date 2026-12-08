# SFX coverage audit — need → asset, 2026-12-07

**Scope:** every sound cue the C++ and design ask for **except the footstep matrix** (18-of-75
surfaces/states, owned by the footsteps lane). Read-only: no project edits, no build, no editor,
no commits. This file is the only write.

**Method:** static source read + on-disk inventories + one runtime log line. No PIE run, so
"live" below means *statically reachable from a shipping call path*, not "observed in a run".

---

## 0. The five counts, and which unit each one is

| Count | What it actually counts | Evidence |
|---|---|---|
| **49** | SFX cues in the runtime registry; also 49 `.uasset` in `Content/Audio/SFX`; also 49 `.wav` at the top of `Audio/Generated` — the three are name-identical | `GNAudioDirector.cpp:292-336`; `diff` of Content names vs WAV names = **IDENTICAL 49** (this session) |
| **12** | music-lane cues in the same registry | `GNAudioDirector.cpp:360-371` |
| **61** | **49 SFX + 12 music** — the registry, confirmed at runtime | `Saved/Logs/pre_subtitle_ui.log:3213` `registry=61 clips (generated=49 music=12)`; `Saved/Logs/regression_run1.log:2846` same |
| **19** | SFX_Batch2 delivery WAVs (16-bit/48 kHz/mono), **not** in the registry | `Audio/Generated/SFX_Batch2/`; `Research/sfx_batch2_2026-09-28.md:38` |
| **19** | the **same 19 cues** as 24-bit pre-dither masters, not a second asset set | `Audio/Generated/SFX_Batch2/_master24/`; `Research/sfx_batch2_2026-09-28.md:53-58` |
| **51** | provenance rows in `AUDIO_SOURCES.md` — 44 voice + 4 NO + 3 REPLACE. **Unrelated unit**, not a clip count | `AUDIO_SOURCES.md:111-117` |

So: **61 = 49 + 12.** The 19 Batch2 files are outside the 61; 49 + 19 = 68 SFX cues on disk, of
which only 49 are reachable from the runtime at all. The "19 master24" is a second format of the
same 19, not 19 more cues.

All 49 registry ids have a WAV on disk. **Zero registry entries are missing their file.**

---

## 1. What the code actually requests, by system

### 1.1 Ambience beds — 6, all live

`GNAudioDirector.cpp:592-687` builds the mix per threat state; `SetThreatState` is mirrored from
the AI at `GNThreat.cpp:1690` → `GrandpaNightGameMode.cpp:2901-2932` (`MirrorThreatState` at
`:2930`). `GNAudioDirector.h:574-581` names this as the intended wiring, and it now exists.

| Cue | Requested at | Asset | Live? |
|---|---|---|---|
| `Park_Ambience` | `GNAudioDirector.cpp:631` (Wander), `:679` (Retreat) | ✅ | ✅ |
| `Rain_Bed_Medium` | `:641` (Stalk) | ✅ | ✅ |
| `Rain_Bed_Heavy` | `:652` (Charge), `:663` (Attack) | ✅ | ✅ |
| `Wind_Bed_Low` | `:632`, `:642`, `:680` | ✅ | ✅ |
| `Wind_Bed_Gusty` | `:653`, `:664` | ✅ | ✅ |
| `Factory_RoomTone` | `:643`, `:654`, `:665`, `:681` | ✅ | ✅ |

### 1.2 Threat-state stingers — 4, three live

| Cue | Requested at | Asset | Live? |
|---|---|---|---|
| `Stinger_Approach` | `GNAudioDirector.cpp:647` (enter Stalk), fired `:721` | ✅ | ✅ |
| `Stinger_Whisper` | `:658` (enter Charge), fired `:721` | ✅ | ✅ |
| `Stinger_Jumpscare` | `:671` (enter Attack) **and** `GrandpaNightGameMode.cpp:3387` (jumpscare, direct `PlayOneShot`) | ✅ | ✅ (two paths) |
| `Stinger_Death` | **no call site** — deliberately unwired for GDD.md:95 silence (`GrandpaNightGameMode.cpp:3480-3482`) | ✅ | ❌ by design |

### 1.3 Jumpscare — live through a bypass

`GrandpaNightGameMode.cpp:93` sets `JumpscareStingerClip = FName(TEXT("Stinger_Jumpscare"))`;
`PlayJumpscareStinger` (`:3357-3389`) calls `Audio->PlayOneShot(...)` at `:3387`, invoked from
`:1922`. The play-map row `Jumpscare` (`GNAudioPlayMap.cpp:287-288`) names the same clip but has
no caller — the direct path is the one that runs.

### 1.4 Player footsteps + puddle — 18 live, puddle is a fallback

`EmitPlayerFootsteps` (`GNAudioDirector.cpp:1310-1433`) fires from `Tick` (`:585`) and calls
`PlaySurfaceStep` at `:1409`. 18 variants over 3 surfaces (`:303-311`, `:384-386`) — footsteps
lane owns the matrix; the puddle part is in scope:

- **No `StandingWater` set.** A puddle step is the `Footstep_WetConcrete` pool with a pitch/gain
  transform, and it logs the substitution: `GNAudioDirector.cpp:1134-1162`, log at `:1160`
  `reason=no-StandingWater-set (MANIFEST.md 7)`.
- `PlayPuddleSplash` (`:1216-1275`, log `:1269`) does the same. Its **only callers are the console
  command** (`:3480`) — no gameplay caller.
- `SurfaceTypeToFootstepSurface` defaults **any** unrecognised physical surface to `WetConcrete`
  (`:1513-1516`), and a failed surface trace also returns `WetConcrete` (`:1440`). So wet asphalt
  and wood plank silently sound like wet concrete.

### 1.5 Props, Endo layers, thunder — registry-only in gameplay

| Group | Cues | Requested at | Live? |
|---|---|---|---|
| Props (11) | `Metal_Creak_01..03`, `Door_Swing`, `Chain_Rattle`, `Valve_Hiss`, `Ratchet_Clank`, `Paper_Rustle`, `Glass_Break`, `Bucket_Drop`, `Ladder_Rung` | 4 of them appear in play-map SFX rows (`:202`, `:206`, `:225`, `:236`, `:268`, `:307`); **all of those rows have no C++ caller**. The other 7 have no request site at all | ❌ gameplay; console `gn.beat` only |
| Endo (8) | `Endo_Step_Metal_01..04`, `Endo_Servo_Whine`, `Endo_Jaw_Open`, `Endo_Jaw_Clack`, `Endo_Metal_Impact` | `PlayEndoOneShot` (`:1568`) has **console/test callers only** (`:3359`). `GNThreat.cpp` contains **zero** audio calls | ❌ gameplay; console only |
| Thunder (2) | `Distant_Thunder`, `Distant_Thunder_Close` | The registry comment (`:332-334`) says `PlayOneShot` fires it — **no such call site exists** | ❌ no request at all |

**SFX registry totals: 27 of 49 statically reachable in gameplay** (6 beds + 18 footsteps + 3
stingers); **22 of 49 are registry orphans** (11 props + 8 Endo + 2 thunder + `Stinger_Death`).

### 1.6 The play map — 41 rows, 7 with a caller

`GNAudioPlayMap.cpp:88-317` holds 41 rows. `SfxClip` is non-None on exactly **7** rows:

| Row | SFX clip | Line |
|---|---|---|
| `FactoryFoley` | `Ratchet_Clank` | `:202` |
| `IgnatSmellsLeather` | `Paper_Rustle` | `:206` |
| `GrandpaClimbing` | `Ladder_Rung` | `:225` |
| `HoldTheDoor` | `Door_Swing` | `:236` |
| `DoorWin` | `Door_Swing` | `:268` |
| `Jumpscare` | `Stinger_Jumpscare` | `:288` |
| `CutsceneMidpoint` | `Paper_Rustle` | `:307` |

**All 7 have no C++ caller.** The only rows a gameplay path fires are 7 of the 41 —
`HourZeroMark`/`HourMark` (`GrandpaNightGameMode.cpp:3417`), `ChaseOneStart`/`ChaseTwoStart`
(`:3462`), `ChaseSurvived` (`:3472`), `DeathSilence` (`:3484`), `DawnWin` (`:3504`), each reached
from `:2278`, `:2695`, `:2750`, `:2242`. **34 of 41 rows are reachable only from the `gn.beat`
console command** (`GNAudioPlayMap.cpp:647-680`).

Consequences worth stating plainly:
- `Paper_Rustle` is named twice (rows at `:206`/`:307`) and fired **nowhere** — the cutscene
  payload scan below shows the shipped CS_MIDPOINT sequence requests only its music sting, not
  this SFX.
- `Door_Swing` is the project's only door sound; neither of its two rows fires, so no door ever
  sounds in gameplay.
- `MenuTitle` (`:315-316`) requests `MUS_Menu_Title` and has **no caller**; `GNMenuSystem.cpp`
  contains zero audio calls (grep), so the front end is silent.
- `ParkAmbience`/`FactoryAmbience` rows have no caller; the ambience the player hears comes from
  the threat mixer, and `MUS_Ambient_Park`/`MUS_Ambient_Factory` are never started.

### 1.7 Cutscene stingers — live, and the "will fail" comment is stale

`GNCutsceneReceiver.cpp:538-606` dispatches `PlaySting` ids from the Sequencer payloads. Byte
scan of the three shipped sequences this session:

| Asset | PlaySting id | In registry? |
|---|---|---|
| `Content/GrandpaNight/Cutscenes/CS_01_Gate.uasset` | `CS_INTRO_Arrival` | ✅ |
| `Content/GrandpaNight/Cutscenes/CS_02_Factory.uasset` | `CS_MIDPOINT_Discovery` | ✅ |
| `Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset` | `CS_FINALE_Escape_Dawn` | ✅ |

`GNCutsceneReceiver.cpp:598-601` warns that `sting_park_distant`, `sting_factory_press`,
`sting_dawn_riser` "WILL land here at runtime". A repo-wide search finds those three strings
**only in that comment** (`GNCutsceneReceiver.cpp:599`) — zero occurrences in the assets. The
comment is stale; the failure it predicts does not occur. The three SFX-lane stingers the
cutscenes could use (`Stinger_Whisper` etc.) are not requested by any payload.

### 1.8 Menu UI, breath, flashlight — zero requests

- **Menu UI:** no `PlaySound*`, no director call, no FKey sound. `Research/UI_SPEC.md` has no UI
  sound requirement (grep: 0 hits for sound/audio/sfx/click). No asset anywhere.
- **Breath/stamina:** `HoldBreath` row (`GNAudioPlayMap.cpp:157`) is table-only and says
  `none-no-player-breath-asset` (`:520`). The character emits breath **noise for the AI**
  (`GNCharacter.cpp:655`, `:908`), not audio.
- **Flashlight:** rows `FlashlightFirstUse`/`IgnatFlashlightWarning` (`:146-149`) are table-only
  and say `none-no-torch-click-asset` (`:524`). No request, no registry asset.

---

## 2. What exists on disk (three inventories)

1. **`Audio/Generated/` — 49 WAV** (48 kHz/16-bit/mono) = the registry's generated lane,
   documented in `Audio/Generated/MANIFEST.md` §1/§2.
2. **`Audio/Generated/SFX_Batch2/` — 19 WAV** (16-bit) + **19 WAV in `_master24/`** (24-bit) +
   `_kinds.json`. Generated 2026-09-28 to fill the coverage matrix: `Research/sfx_batch2_2026-09-28.md`.
   Names: `Carousel_SpinUp`, `Carousel_Running`, `Carousel_Stop`, `Carousel_HorseCreak`,
   `Carousel_OrganStrain`, `Clock_Tick`, `Player_Breath_Idle`, `Player_Breath_Fast`,
   `Flashlight_Click`, `Door_Hold_Loop`, `Tower_Bed`, `Flat_Bed`, `Rain_Heavy_Loop`,
   `Footstep_StandingWater_01..06`.
3. **`Content/Audio/SFX/` — 49 `.uasset`**, name-identical to inventory 1;
   `Content/Audio_Lossy/SFX/` — 49 more. **Nothing outside `Content/Audio*/` references any of
   them** (byte scan of all `.uasset`/`.umap` this session): the imported copies are editor-side,
   and the runtime plays the loose WAVs — matching `GNAudioDirector.h:21-25`.

**The 19 Batch2 cues are in none of the three runtime paths:**
- not in `Content/Audio/SFX` (there is no `Content/Audio/SFX_Batch2` directory);
- not in the registry (0 matches for any Batch2 id in `Source/`);
- not reachable by path: `ClipFilePath` resolves `Audio/Generated/<Id>.wav`, and these live one
  directory deeper (`SFX_Batch2/`), and `ResolveClip` would reject an unregistered id first.
- They **do ship as loose dead weight**: `_ship/Beta1/Windows/NightWithGrandpa/Audio/Generated/SFX_Batch2/`
  holds all 19 WAVs (counted this session).

So the 19 are **produced but not wired** — a different defect class from "missing asset".

---

## 3. Missing list

### 3a. Produced, but not imported/registered (19) — highest-yield work, zero generation

| Cue | Design need | Current code says | Why it matters |
|---|---|---|---|
| `Carousel_SpinUp`, `Carousel_Running`, `Carousel_Stop`, `Carousel_HorseCreak`, `Carousel_OrganStrain` | GDD.md:69, :225, :227 | `none-no-carousel-sfx-asset(GDD.md:69 CRITICAL)` (`GNAudioPlayMap.cpp:517`) | The title image and the opening scare. No carousel sound is registered. |
| `Clock_Tick` | GDD.md:87 (7 boundaries) | `none-no-clock-tick-asset` (`:514`) | The night scale is the game's only progress bar and is silent. |
| `Player_Breath_Idle`, `Player_Breath_Fast` | GDD.md:92, matrix row 40 | `none-no-player-breath-asset(Stinger_Whisper is Grandpa's)` (`:520`) | The air-gauge mechanic is audible to the AI, not the player. |
| `Flashlight_Click` | GDD.md:91, matrix row 39 | `none-no-torch-click-asset` (`:524`) | The core verb has no audible press; `ForceFlashlightOff` is documented as having to be audible. |
| `Tower_Bed` | GDD.md:204 `"вся башня гудит"` | `none-no-tower-bed-asset(GDD.md:204)` (`:527`) | An entire phase with no acoustic identity. |
| `Flat_Bed` | GDD.md:208 `"дом защищает знакомыми звуками"` | `none-no-domestic-bed-asset(GDD.md:208)` (`:530`) | An entire phase with no acoustic identity. |
| `Door_Hold_Loop` | GDD.md:208 ear-to-the-door | row uses `Door_Swing` (`:236`) | A one-shot door swing is not a hold/tension loop. |
| `Footstep_StandingWater_01..06` | GDD.md:41 puddle mechanic | wet transform of `WetConcrete`, `reason=no-StandingWater-set` (`:1160`) | The puddle is a substitution, not the designed sound. |
| `Rain_Heavy_Loop` | matrix row 3 (bed length) | not requested; `Rain_Bed_Heavy` (11 s) serves | A 15 s alternative exists but is unregistered. |

**These 19 are not generation work.** The files are measured, licensed (synthesised by
arithmetic), and deterministic. The work is: copy to `Audio/Generated/` top level (or teach
`ClipFilePath` the subdirectory), add 19 registry rows, add the play-map `SfxClip` ids, and add
the `MirrorThreatState`-style wiring for the two beds. The play map's "no asset exists" reasons
must be deleted in the same change — they are true of the registry and false of the repo.

### 3b. No asset anywhere (must be generated or recorded)

| Cue class | Design source | Evidence there is nothing |
|---|---|---|
| Grandpa's wet rubber footstep cadence | GDD.md:110: heavy `"шлёп"` through water, the sound the player learns to identify | No audio call in `GNThreat.cpp` at all; `Endo_Step_Metal_01..04` is metal, the wrong material, and unused in gameplay |
| Phone ring / telephone treatment | GDD.md:113-114, :225 (CS_INTRO call) | No phone asset in any lane; no band-pass path; `UGNVoiceSubsystem` has no telephone mode |
| Heartbeat (listen mode, 62→104 BPM) | `Research/UI_SPEC.md:201` — mandated | No heartbeat SFX (`Audio/Generated/MANIFEST.md:212` says so outright); the 4 `MS_GN_*` MetaSounds are orphans (0 params bound) |
| Rain-stops transition | GDD.md:227 finale `"дождь стихает"` | `Rain_Heavy_Loop` is a bed, not a stop/taper cue |
| Fall / landing impact | GDD.md:169 (CHASE_2 falling = death) | `Landed()` is silent; no impact asset |
| Cover enter/exit | Matrix row 9 (LOW), GDD.md:28 covers | None |
| Peephole cue | Matrix row 22 (MEDIUM), GDD.md:208 | None |
| Menu UI click/hover/back | **UNSPEC** — no UI spec asks for it | None; `GNMenuSystem.cpp` has 0 audio calls |

---

## 4. Orphan list (asset exists, no gameplay request)

| Asset(s) | Count | Reachable from | Verdict |
|---|---|---|---|
| `Metal_Creak_01..03`, `Door_Swing`, `Chain_Rattle`, `Valve_Hiss`, `Ratchet_Clank`, `Paper_Rustle`, `Glass_Break`, `Bucket_Drop`, `Ladder_Rung` | 11 | registry (`GNAudioDirector.cpp:313-317`); 4 named in caller-less play-map rows; console `gn.beat` | **orphan in gameplay** |
| `Endo_Step_Metal_01..04`, `Endo_Servo_Whine`, `Endo_Jaw_Open`, `Endo_Jaw_Clack`, `Endo_Metal_Impact` | 8 | registry (`:325-329`); console `gn.audio.endo` (`:3359`) | **orphan in gameplay** — and this is why the listen-mode "Endo boost" (`GNAudioDirector.cpp:1807-1808`) currently boosts nothing |
| `Distant_Thunder`, `Distant_Thunder_Close` | 2 | registry only; the comment at `:332-334` claims a `PlayOneShot` fires it — no call site exists | **orphan, no request anywhere** |
| `Stinger_Death` | 1 | registry only | **dead by design** (GDD.md:95 silence), correctly unwired |

= **22 of 49 registry SFX.**

Music lane, for the 61 reconciliation only: 6 of 12 cues are statically reachable
(`MUS_Chase_1/2`, `STG_Win_Dawn` through play-map rows with callers; the three `CS_*` through
cutscene payloads). `MUS_Ambient_Park`, `MUS_Ambient_Factory`, `MUS_Menu_Title`, `STG_Jumpscare`,
`STG_Death`, `STG_Lose` are never requested at runtime.

---

## 5. Requested with a fallback (silence or substitution on a miss)

| Request | On miss | Evidence |
|---|---|---|
| Puddle step / puddle splash | substitutes `Footstep_WetConcrete_*` with pitch/gain; **not silent**, but wrong material | `GNAudioDirector.cpp:1134-1162`, `:1216-1275` |
| Surface resolution | unknown physical surface / failed trace → `WetConcrete` | `:1513-1516`, `:1440` |
| Any `SfxClip` play-map row | no fallback; `PlayOneShot` returns false and the row logs `:FAIL` — the beat is partly silent | `GNAudioPlayMap.cpp:495-501` |
| Cutscene `PlaySting` | no fallback; logs `cutscene REFUSED ... reason=director-refused` | `GNCutsceneReceiver.cpp:581-604` |

There is no generic "fallback clip" anywhere. The only substitution in the product is the puddle.

---

## 6. Ranked by player-facing impact

1. **Register the 19 Batch2 cues.** One import + 19 registry rows + table wiring. Closes the
   opening scare (carousel), the only progress bar (clock), both core verbs (breath, torch), two
   whole phases' ambience (tower, flat), the door-hold beat, and the puddle material — with
   assets that already measure clean and ship in the Beta1 tree as dead weight.
2. **Grandpa's wet footstep cadence.** No asset, no code path. The GDD calls this the sound the
   player learns to identify; today he is silent except a Stinger on state entry, and the 8 Endo
   clips that could approximate him are unused.
3. **Heartbeat for listen mode.** `Research/UI_SPEC.md:201` mandates it; nothing exists.
4. **Phone ring.** The CS_INTRO narrative beat has voice lines but no phone.
5. **Rain-stop transition + fall/landing impact.** Two silent GDD beats (finale, CHASE_2 death).
6. **Menu UI clicks.** Optional and unspecified; lowest value.
7. **Cover enter/exit, peephole.** Small, but the Phase-4 verbs currently have no feedback.

---

## 7. Exact asset names for a generation/import lane

**IMPORT, do not regenerate** (exist in `Audio/Generated/SFX_Batch2/`, 16-bit delivery + 24-bit
master): `Carousel_SpinUp`, `Carousel_Running`, `Carousel_Stop`, `Carousel_HorseCreak`,
`Carousel_OrganStrain`, `Clock_Tick`, `Player_Breath_Idle`, `Player_Breath_Fast`,
`Flashlight_Click`, `Door_Hold_Loop`, `Tower_Bed`, `Flat_Bed`, `Rain_Heavy_Loop`,
`Footstep_StandingWater_01`, `..._02`, `..._03`, `..._04`, `..._05`, `..._06`.

**GENERATE** (no file anywhere; names **proposed**, following the existing
`Title_Case_With_Underscores` / `_Loop` convention):

| Proposed name | Serves | Convention it follows |
|---|---|---|
| `Endo_Step_Wet_01..04` | Grandpa's wet rubber boot (GDD.md:110) | sits beside `Endo_Step_Metal_01..04` |
| `Heartbeat_Loop` | listen-mode heartbeat, pitch/rate driven | `Door_Hold_Loop`, `Player_Breath_Idle` |
| `Phone_Ring` | grandma's call / CS_INTRO | one-shot, `Title_Case` |
| `Rain_Taper_Stop` | finale `"дождь стихает"` | one-shot transition |
| `Player_Land_Impact` | CHASE_2 fall / `Landed()` | beside `Player_Breath_*` |
| `Cover_Rustle` | bushes/gazebo/toilet/carousel enter-exit | one-shot |
| `Peephole_Tap` | Phase-4 peephole | one-shot |
| `UI_Click`, `UI_Hover`, `UI_Back` | menu (OPTIONAL, UNSPEC) | UI prefix, no current convention |

`Phone_Ring` and `Heartbeat_Loop` are the two that cannot be closed from C++ alone; the rest are
assets plus a request site.

---

## 8. Stale claims this audit found (fix when the batch is imported)

1. `GNAudioPlayMap.cpp:101-107, 131-135, 142-149, 151-156, 215-218, 228-231` — "NO CAROUSEL SFX
   EXISTS IN ANY LANE", "NO CLOCK TICK ASSET EXISTS", "NO TORCH CLICK ... EXIST", "NO TOWER
   INTERIOR BED EXISTS", "NO DOMESTIC AMBIENCE OF ANY KIND EXISTS", "no player breath asset".
   All true of the 61-entry registry; all **false of the repo** since 2026-09-28.
2. `GNCutsceneReceiver.cpp:598-601` — the three `sting_*` ids "WILL land here at runtime". Byte
   scan of the three shipped sequences: **0 occurrences**; the actual payloads are the three
   `CS_*` ids, all registered. Comment stale, predicted failure does not happen.
3. `GDD.md:170` — "49 синтезированных SFX + 12 музыкальных бедов + 44 голосовые линии, все
   импортированы и играют". Imported: yes. Playing: **27 of 49 SFX** statically reachable, and
   6 of 12 music cues. "All play" is not supported by the code.
4. `GNAudioDirector.cpp:332-334` — "`PlayOneShot("Distant_Thunder_Close")` fires it". True of the
   API, false of the product: no call site exists.

---

## 9. What this audit did not do

- No build, no editor, no PIE, no commits (read-only lane).
- No runtime observation of the live cues: "live" = a shipping call path exists.
- Footstep surface/state matrix excluded — owned by the footsteps lane. `Footstep_StandingWater`
  appears here only as a puddle-fallback/asset-registration finding, not as matrix coverage.
- `Content/Audio_Lossy` was counted (49 SFX / 12 music) but not audited: the runtime does not
  read it (`GNAudioDirector.h:21-25`; the director decodes loose PCM, not UAssets).

**Receipt path:** `E:\GNight\_staging\roadmap\sfx_coverage_audit.md`
