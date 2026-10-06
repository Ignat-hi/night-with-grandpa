# W6 — ENGINE IMPLEMENTOR receipt

`E:\GNight` · UE 5.8.3 · lane date 2026-10-05 · owner of the editor and the engine this wave.

Files I wrote: **62** — `Content/Audio/SFX/*` (49), `Content/Audio/Music/*` (12),
`Content/GrandpaNight/Maps/L_HomeDawn.umap` (1). Nothing else. `Source/**` and `Config/**` clean.
`GDD.md` and `antag_eye_mask_4k.uasset` are modified in git but their mtimes are 01.10 13:44 and
01.10 20:36 — four days before this session; pre-existing foreign dirt, not mine.

`BP_Threat.uasset` SHA256 re-hashed at start **and** end:
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B — **unchanged**.

---

## JOB 1 — mastered audio re-import: **DONE**

### Which tree: `Mastered_dcfix`. `Mastered_714` rejected.

Chosen on three measured grounds, not preference.

1. **Loudness.** Both trees are `61/61 PASS` on the project's own
   `_staging/audio/verify_content.py`, so *content quality does not discriminate* and the brief's
   `Carousel_Stop` DC note is **moot for this subset** — that file is not one of my 61. What does
   discriminate is level: mean true peak **−11.12 dBTP (dcfix) vs −19.38 (714)**, i.e. dcfix is
   **8.3 dB louder**. dcfix's max is **−4.04 dBTP**, sitting *on* the −4 ceiling exactly as a
   master should; 714 peaks at only −8.52, ~4.5 dB undermastered. UE applies no per-asset
   normalisation, so 714 ships a uniformly quiet game.
2. **Stereo, and this is the decisive one.** `Mastered_714` is **155/155 files MONO**. The music
   sources are natively stereo, so 714 **mono-folds all 12 music cues**. dcfix keeps all 12
   stereo. Monofolding 596 s of music beds is an irreversible regression of the source.
3. dcfix is globally clean (**124/124**), whereas 714 has 2 DC failures outside my 61.

The brief's "`Mastered_714` is the owner's specified chain" is true but does not survive contact
with the channel counts. **If the 7.1.4 chain is wanted for its loudness shape, it should be
re-run with stereo preserved** — that is the real fix, not choosing 714 as-is.

### The mapping was proven by content, not filename

`duration`+`channels` was **not sufficient**: measured, **50 of 61 are ambiguous** on it (twelve
twelve-second mono ambiences all share `12.000/1`). So I correlated instead: for each asset, the
energy **envelope** (20 ms frames) of the ORIGINAL against **all 124** mastered files.

> **61/61 argmax-correct, rank=1 for every row.** Worst margin 0.0024, and every thin margin is a
> *sibling footstep of the same material* (`Footstep_WetConcrete_02` vs `_03`) — expected, since
> the 6 variants of one footstep are near-identical by design. Not a real ambiguity.

Envelope correlation is the right instrument because the master is a memoryless, slowly-varying
gain: it barely moves the temporal envelope but destroys raw-sample correlation. Full 61-row table
with before/after true peak and per-row correlation: **`_staging/audio/w6_mapping_table.md`**
(printed and reviewed before the import, as required).

### Import + settings preservation

61/61 imported, 61/61 saved. The importer **silently dropped three authored settings** and the
first restore attempt threw on its very first field, so *nothing* was restored until I fixed it:

| field | dropped to | on | restored | why it matters |
|---|---|---|---|---|
| `sound_group` | `SOUNDGROUP_DEFAULT(0)` | 61/61 | 49 `EFFECTS`, 12 `MUSIC` | drives volume/priority/concurrency |
| `compression_quality` | `80` | 61/61 | `100` | quality |
| `looping` | `False` | **11/11** | `True` | the rain/wind/roomtone/music beds must repeat |

Verified after restore: **61/61 correct**, `sound_group` distribution `49 EFFECTS / 12 MUSIC`,
`looping=True` count **11** (6 SFX beds + 5 music beds). `MaxChannels` and all `Config/` untouched.

### Fresh-process verification (in-process success is not evidence)

Killed, relaunched, re-read from a cold process:

- **61/61** `AssetImportData.get_first_filename()` record a source inside `Audio\Mastered_dcfix` —
  the engine's own record, e.g. `E:/GNight/Audio/Mastered_dcfix/Generated/Bucket_Drop.wav`.
- **61/61** payloads actually changed — total **60 683 294 B → 58 237 226 B (−2 446 068)** vs the
  pre-import backup in `_staging/audio/backup_before_import/`.
- Content of the sources, via the project's own instrument: originals **53/61 PASS** with
  **7 OVER_CEILING** (worst `MUS_Ambient_Factory` at **−0.08 dBTP**, i.e. at full scale) and
  **1 NO_DC** (`STG_Death`, dc=0.00162) → shipped tree **61/61 PASS**.

⛔ **Correction to the brief:** it says "44 breach −4 dBTP and 5 clip". On **my 61** it is **7 and
0**. "44" is the *voice-line* count — a different asset class (the archive-only 12-channel WAVs,
not in `Content/Audio/`). No clipping anywhere.

⛔ **Honest gap — one instrument failed.** I tried to decode the uasset-embedded PCM to verify
content *inside* the asset. **Inconclusive, 0/61, and I am not claiming otherwise**: the payload
is compressed (e.g. `Bucket_Drop.uasset` = 38 480 B where raw PCM16 would be 74 880 B, no `OggS`),
so a verbatim byte-slice probe is structurally incapable. The chain that does hold is: the engine
records the mastered path (61/61) **and** the payload changed (61/61) **and** those files verify
61/61. It does not include a sample-level read of the asset itself.

---

## JOB 2 — bind `CA_GN_Cloak` to a mesh: **BLOCKED**

### The target mesh is settled (this part is a real result)

Byte-scan, no guessing:

| file | `GN_Grandpa` | `GN_Grandpa_v43` | `CA_GN_Cloak` | `Clothing` |
|---|---|---|---|---|
| `BP_Threat.uasset` | **8** | **0** | 0 | 0 |
| `CA_GN_Cloak.uasset` | **6** (+`Skeleton` 2) | 0 | 4 | 0 |
| `GN_Grandpa.uasset` | 15 | 0 | 0 | 0 |

`BP_Threat` ships **`GN_Grandpa`**, and `CA_GN_Cloak` was authored **for `GN_Grandpa`'s
skeleton**. So the mesh that must wear it is `GN_Grandpa` — *not* v43, even though the cloak
geometry came out of the v43 audit.

### The exact blocker

```
SkeletalMesh: Property 'MeshClothingAssets' for attribute 'mesh_clothing_assets'
on 'SkeletalMesh' is read-only
```

`USkeletalMesh::MeshClothingAssets` is **read-only in this build**. It is a readable property
(`[]`, matching the byte-scan) but `set_editor_property` is refused; `FClothingSet` itself is not
reflected to Python at all. Three strategies were attempted and all three reported; **nothing was
saved**, so `GN_Grandpa.uasset` is byte-identical to its pre-wave state.

Binding therefore needs the **Skeletal Mesh Editor's Cloth panel** or a **C++** change, and my
brief forbids me from editing any `Source/**` file except `GNThreat.cpp`.

⛔ **This corrects a standing recommendation.** `Research/outcome_audit_2026-10-05.md` §2 proposes
"one lane, one `.uasset` edit (add a clothing section to `GN_Grandpa`)". **That is not achievable
from Python** — the property is read-only. The receipt should not keep offering it as a one-edit job.

Not verified, because the binding could not be made: no render was captured, so **I make no visual
claim about the cloak**, and no image is committed.

---

## JOB 3 — `L_HomeDawn`: **DONE**

### First: the brief's own diagnosis needed a correction

`Research/home_level_unwinnable_2026-10-05.md` §6.1 carries the load-bearing finding that the
**override set alone makes the capture worse** (E[contact] 30.9 s → **13.5 s**), because it
shrinks the box to 500 while the pawn stays 300 cm from the anchor. The brief's proposal *does*
include the actor move, so it is the §6.2 recommendation — but anyone applying the 8 tuning values
alone would have measured a **worse** capture and concluded the fix failed.

### Census first (full census, not the LABEL-filtered `find_actors`)

**50 actors.** `BP_Threat_C_0` at **(700, 700, 92)** with `wander_radius 1800`,
`attack_distance 220` — the class defaults, confirming the override set was **proposed and never
authored**. `PlayerStart_0` carries the label `PlayerStart_Home`, so `find_actors(name="PlayerStart")`
would have missed it. Map asserted three ways, loaded once.

### I did not apply the proposed point

The report marks `(700,1150)` **UNVERIFIED** for on-mesh status, and `NavigationSystemV1` in this
build exposes only `project_point_to_navigation` with no `get_current` — so **the nav probe could
not run at all**. My first grid returned "0/195 on-mesh"; that is the *instrument failing*, not a
measurement, and I discarded it rather than reporting it.

Instead I used the engine's own archived on-mesh positions from `_staging/camcut_L_HomeDawn_*.log`
(`threat move request … nav_mesh=(x,y,z)`): mesh **z=260** throughout, actor standing **z=348**, and
**`(624,1197)` is a position the engine itself logged the antagonist standing on**.

**Applied:** transform → **(624, 1197, 348)**, `WanderRadius` 1800→**500**, `AttackDistance`
220→**150**. `umap` 147 520 → 147 622 B. The authored Z of 92 was 256 cm below standing height
(hence the old `travelled=168cm`); 348 is the value this floor actually reports.

### Why the outcome is a proof, not a hope

```
anchor (624,1197), WanderRadius 500  ->  box x[124,1124] y[697,1697]
pawn  (700,400)                      ->  OUTSIDE the box
nearest point of the box to the pawn = 321.8 cm   vs  AttackDistance 150   margin 171.8 cm
the box is convex, so every leg stays inside it  =>  P(contact) = 0
```

### Receipt: a real 360 s night

`_staging/pie_L_HomeDawn_213444.log` (unattended, `gn.night.autoplay` only — no verbdriver):

```
night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000
                     elapsed_s=360.025 event=OnNightSurvived
threat nav projection requested=(624,1197,348) projected=(624,1197,260) standing=(624,1197,356)
```

`night survived` ×1, `night failed` ×0. **108 patrol move requests**, and over the whole night:

- minimum planar distance threat→pawn = **365.8 cm** (predicted floor 321.8) — margin **215.8 cm**
- x range **156…1099**, y range **714…1216** — *every sample inside the box*
- states: **`Wander` only** — he never escalated

The convexity argument and the measurement agree, and the prediction was made before the run.

⚠ **One honest caveat, and a correction to the diagnosis.** My *first* night used the verbdriver
and still failed (`Caught`, 12.695 s). That was **not** the patrol kill: the verbdriver
deliberately turns the flashlight on at t=10 and makes noise (audible 2200 cm), so he escalated
`Wander→Charge` and walked straight to the player. So **Home is still losable when the player is
provoked** — that is a second, separate path (escalation), not the level-geometry defect, and it is
not what my brief scoped. Separately, the run logged `verbdriver PAWN_BELOW_FLOOR` at
`loc=(1026.8,1437.7,176.5)`, t=22.74 s — the known verbdriver fall-out-of-world defect, which
`outcome_audit` §3 already flags as contaminating other receipts. It fired *after* the catch, so it
did not invalidate the unattended receipt above.

⚠ **`EvaluateDawnGate` still has no live coverage.** The win came via `trigger=dawn_timer` and
`ResolveWin` appears **0** times. The report predicted this fix would give the gate its first live
run; **it did not.** Still open.

Not applied, deliberately: the diagnosis's other five values (`HearingRange` 1400,
`StalkAcceptanceRadius` 160, `RetreatDistance` 700, `FlashlightLethal*` 320/180). They do not cause
the capture and changing them is a design change beyond this brief. They remain unauthored.

---

## JOB 4 — build + both suites: **DONE, baseline matched exactly**

### Builds (both `Result: Succeeded`)

| target | result | evidence |
|---|---|---|
| `GrandpaNightEditor Win64 Development` | **Succeeded**, 48.41 s | genuinely relinked (`[9/10] Link UnrealEditor-GrandpaNight.dll`) — not a mtime-skip no-op |
| `GrandpaNight Win64 Shipping` | **Succeeded**, 49.98 s | produced `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` |

DLL mtime advanced **20:48:59** after the build, confirming real work rather than a
`Copy-Item`-preserved timestamp. `build-msvc.ps1` builds **Editor only**, so Shipping needed its own
`Build.bat` target on the same `-2022` MSVC path.

### Suites — both verified COMPLETE, both exactly baseline

| population | found | completed | Success | Fail | no-verdict | missing | verdict |
|---|---|---|---|---|---|---|---|
| `-nullrhi` | **219** | **219** | 218 | **1** | 0 | 0 | `COMPLETE-FAILED` |
| RHI up | **225** | **225** | 224 | **1** | 0 | 0 | `COMPLETE-FAILED` |

Baseline was nullrhi 219/218/1 and RHI 225/224/1 — **matched on every column.**

- `found=N completed=N missing=0` on both, so neither count came from an incomplete run.
- The filter arrived intact on both: engine saw
  `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` → used
  `'GrandpaNight+NightWithGrandpa'`. **No truncation** to `GrandpaNight+N`. Used
  `run_suite.ps1` only; no hand-rolled `-ExecCmds`.
- The **single** failure in both populations is
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — the
  documented red-on-purpose test at `GNChaseTests.cpp:1924`. **Not touched.**
- **No other test flipped.** Notably `GameplayHomeTests`' `WanderRadius 1800` assertion stayed
  green, because it reads the **C++ class default** and my change is a **`.umap` instance**
  override — which is also why the fix needed no C++ edit.
- `render` count: **0 under `-nullrhi`, 7 with RHI up** — the render tests are *absent from the
  roster* under `-nullrhi`, not skipped. Both rows are from the same build; no cross-population
  pairing.

---

## Open / not done

1. **JOB 2** — cloth binding needs the editor's Cloth panel or C++; `MeshClothingAssets` is
   read-only. No render, no image, no visual claim.
2. **JOB 1** — sample-level read of the uasset-embedded PCM not achieved (payload is compressed).
3. **JOB 3** — Home is still losable under *provocation* (flashlight/noise escalation), which is a
   separate defect from the patrol-geometry one I fixed. `EvaluateDawnGate` still has no live
   coverage (`ResolveWin` = 0).
4. **JOB 3** — the five unauthored Home tuning values, deliberately left at class defaults.
5. **JOB 3** — `Mastered_714` would need a re-run with stereo preserved before it is a viable
   alternative tree; as it stands it monofolds all 12 music cues.

### Receipts
`_staging/audio/w6_mapping_table.md` · `w6_tree_content.json` · `w6_original_content.json` ·
`w6_mapproof_envelope.json` · `w6_verify_manifest.json` · `w6_restore_result.json` ·
`w6_import_result.json` · `w6_cloth_bind.json` · `w6_home_census.json` · `w6_home_fix.json` ·
`_staging/pie_L_HomeDawn_213444.log` (the winning night) · `_staging/pie_L_HomeDawn_212753.log`
(the contaminated verbdriver night) · `_staging/testrun_w6_nullrhi.log` · `testrun_w6_rhi.log` ·
`w6_build_editor.log` · `w6_build_shipping.log` · `_staging/w6_run.ps1` (the `[W6]`-tagging runner).