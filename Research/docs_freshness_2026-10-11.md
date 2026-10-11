# Docs freshness pass — 2026-10-11

**Lane:** DOC correction. **Owned paths written:** `AGENTS.md` (verify-then-fix) + this file only.
**HEAD at session start and now:** `bd0f3e758a27c94fcd46f9ed4d3049a1ad10301c` (`git rev-parse HEAD`).
**No build, no editor, no PIE, no Source/Content/Config/docs edits.** Engine source re-read from
`C:\Users\Ignat\UE5.8\UE_5.8` (present; `UE_5.8\Engine\Build\Build.version` = 5.8.3, CL 58210709).

**Method (the only honest one here).** Every `file:line` below was re-printed this session with
`[System.IO.File]::ReadAllLines`; **no line number is inherited**, including the ones in the lane
brief — two of them were wrong (claim 2). Every reported zero was paired with a control that must
return `> 0`. Files are given their **measured line count** so a stale pointer is visible.
`AGENTS.md` was `git diff HEAD`-compared **before** editing: it equalled HEAD (clean), so the file I
read was the real one, not a stale working copy (see `standing_rule_corrections_2026-10-07.md` §5).

---

## 0. The finding that reframes the whole brief

> ⛔ **The brief's premise — "AGENTS.md §4 and the registers still carry these six claims as open or
> with wrong premises" — is only one-sixth true, and I measured rather than assumed it.**

An instrument-proven scan of `AGENTS.md` (controls: `Grandpa`=41, `navmesh`=24, `PlayerStart`=6,
all `> 0`; targets: `lamp`/`topple`/**`0`**/`0`) shows:

| Claim | In `AGENTS.md` today? |
|---|---|
| 1 — 11 toppled lamps | **ABSENT.** `lamp`=0, `topple`=0. Lives only in commit `a284cc8`'s message and `park_lamp_mount_plan_2026-10-07.md` (neither mine). |
| 2 — PlayerStart_0 encumbered | **Partly stale** (the park-pawn row fixates on `PlayerStart_1`); §2.5 already carries the *corrected* `pawn_fits` reading (`:389-395`). |
| 3 — `set_actor_transform` omitted→IDENTITY | **Already REFUTED in §2.5 (`:419-428`). No false assertion present.** |
| 4 — `bShouldTick` | **Already correct in §2.5 (`:407-416`).** |
| 5 — `unreal.Rotator` order | **Already correct in §2.5 (`:396-402`)**, and the ingest bug is **already fixed at HEAD**. |
| 6 — Epic Reflex mount | **No Reflex-mount state in AGENTS.md at all**; `Reflex` appears once (`:660`, "DLSS SR/RR and Reflex working" — true, it is *Streamline* Reflex). |

So the actual AGENTS.md work was **two rows in §4** (park pawn + levels size) and **one new row**
(park lamps). The five false/stale items in the brief are either already-corrected upstream, or live
in files I do not own. That is the honest result; it is recorded per claim below with receipts.

---

## 1. Per-claim verdicts

### Claim 1 — "11 toppled lamp housings" → **REFUTED for the shipped map (verified).**

W18 measured live, transform + bounds on the same object (`_staging/w18_RECEIPT.md`, 331 lines,
§JOB 1): **4 upright `SM_Park_Lamp` plaza housings** — local box 70.4336 × 38.6493 × 387.0555 cm ×
actor scale 1.808318 ⇒ world z-span **699.920 cm = UPRIGHT**, residual vs upright **0.000 cm** (vs
toppled 572.554 cm) — plus **7 `SM_industrial_wall_lamp` wall sconces** (correctly horizontal,
**never toppled**). **11 lamp *actors*, 4 *housings*, all 4 upright.**

The ambiguity resolved as the brief posed it: the claim is **not** "false forever" and **not** "true
for a since-rebuilt state" — w18 shows the census that produced it is an **untracked, stale** file
whose AABBs fit as **pitch** (`w13_park_census.py:70-71`, `r3(v)=[pitch,yaw,roll]`; as yaw 618.5 cm
off, as roll 630.6 cm off, only pitch fits at 0.090 cm). It is a *correct reading of a pitched state
the map does not ship*. The `Rotator` arg-order bug it names is real — and it is **already fixed to
keyword form at HEAD `a2c685c`** (`art_pass_park_v2.py:1716`, `art_pass_park.py:1007`/`:1514`).

**What the docs should say — and now do:** a settled `AGENTS.md §4 | Park lamps |` row carrying the
4-upright + 7-sconce inventory, the pitch-misread root cause, and an explicit ⛔ against commit
`a284cc8`'s message ("all 11 lamp housings are toppled…"), which states a defect **not in the
shipped map**. The correcting record is that row + `_staging/w18_RECEIPT.md`.

**Refused to claim:** I did **not** re-measure the live mesh bounds/rotations (no editor this lane);
the numbers are attributed to W18, not asserted as my own measurement. Whether the pitched state
**ever reached disk** stays `UNVERIFIED` (w18's byte-scan proving it was retracted — a negative-only
control).

### Claim 2 — "PlayerStart_0 encumbered" → **SUPERSEDED: un-encumbered, verified fresh + committed.**

Fresh-relaunch receipt in the named log (`_staging/w21_pie_L_ParkNight_140611.log`, 3596 lines):

- **`:3315`** `playerstart candidate … name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) … pawn_fits=1`
- `:3316` `PlayerStart_1 loc=(-2500.0,4400.0,124.0) … pawn_fits=1`
- **`:3317`** `playerstart SELECTED … name=PlayerStart_0 … engine_would_have_picked=PlayerStart_1`
- **`:3593`** `night survived state=Win … elapsed_s=360.009 event=OnNightSurvived`

So the centroid rule now **SELECTS the authored apron `PlayerStart_0`** and `PlayerStart_1` is only
the fallback. This is the *fresh-process* proof W18 said it lacked. Map committed clean at HEAD
(`git ls-tree HEAD -- …L_ParkNight.umap` = blob `c45b863…`, **669 675 B**; `git status` clean;
last touched by `bd0f3e7`).

⛔ **Two pointer errors in the brief, corrected (do not inherit):**
- Brief cited `:3171` `pawn_fits=1` — **`:3171` is an MCP tool-dispatch line**; the real line is
  **`:3315`**.
- Brief cited `:3317 loc=(2100,-2100,101.3)` — **`:3317` is `loc=(2100.0,-2100.0,200.0)`**; the
  `101.3` is the **pawn floor datum** at **`:3386`** (`floor_z=101.3 … pawn origin at
  loc=(2100.0,-2100.0,101.3)`), a different quantity.

**AGENTS.md §4 pawn row corrected** (the `Fixed: PlayerStart_1 …` line now records the two-step fix
and the PlayerStart_0 re-selection, with the wrong-pointer note). The parallel `L_ParkNight` size in
§4's Levels row corrected **666 675 → 669 675 B** (blob `c45b863`); the dated 10-05 truth-pass table
(`:42`) was **left intact** — it is a historical measurement, not current state.

### Claim 3 — `set_actor_transform` "omitted→IDENTITY" → **REFUTED (re-verified); incident UNEXPLAINED.**

AGENTS.md already carries the refutation (`§2.5:419-428`) — **no false assertion remains** to fix.
Engine anchors re-read fresh, all valid: `actor.py:122-123` (`set_actor_transform(actor, xform,
worldspace=True)` — **no per-component param to omit**), `PyWrapperStruct.cpp:476`
(`ApplyParamDefaults` pre-seeds from the C++ default), `KismetMathLibrary.h:3932` (`MakeTransform(…
Scale = FVector(1,1,1))`). The "27 zeroed" incident: corroborated it read **"27 factory actors set
to scale 1"** at `git show 2857d31:BUILD_REPORT.md`, **UNVERIFIED at birth** ("every MCP call went
through `execute_tool_script`, whose arguments are not logged"); `a2c685c` records the disposition
**UNEXPLAINED, unrecoverable**. AGENTS.md carries **0** false assertions of the rule (only the 2-line
refutation at `:419`/`:423`; the identifier `IDENTITY` also at `:821` is the unrelated
"identity-transform traps" phrase in the topic index).

**Occurrences I did NOT fix (I own none):** `_staging\build\*.py` ≈**48** (comments in *live*
scripts — the ones with teeth, `w8_cloth_spawn.py:52`, `w9_cloth_shot.py:73`, `w17_*.py`) ·
`Research\` **19** + `Research\evidence\` **7** · `docs\topic\tooling-contracts.md` §2.1 — a
**whole subsection headed by the refuted rule** (≈27 lines; **`docs/**` is barred to this lane** and
carries no retraction) · `docs\topic\known-false-claims.md` retraction register · `BUILD_REPORT.md`
**1** (≈378 in the older section). Count is from `standing_rule_corrections_2026-10-07.md` §6.1/§6.5
(2026-10-07); **I did not re-sweep all 87**, only confirmed AGENTS.md's share is the refutation.

### Claim 4 — `bShouldTick` absent → **VERIFIED, zero proven with a control.**

`ChaosClothAsset` plugin (root proven to exist): **124** `.cpp/.h` scanned; control **`ClothPhysics`
= 11 hits (> 0)** ⇒ instrument live; target **`bShouldTick` = 0 hits**. Real tick gate re-read:
`SkeletalMeshComponentPhysics.cpp:59` `TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT(
"p.ClothPhysics"), 1, …)`. AGENTS.md `§2.5:407-416` is already correct — nothing to fix.

### Claim 5 — `unreal.Rotator` is `(roll, pitch, yaw)` → **VERIFIED (engine re-read); bug FIXED at HEAD.**

Engine re-read: `NoExportTypes.h:831` (`HasNativeMake=…MakeRotator`) with reflected UPROPERTY order
`Pitch`(`:836`)/`Yaw`(`:840`)/`Roll`(`:844`); `PyWrapperStruct.cpp:359-363` short-circuits onto the
native make **before** the reflection path; `KismetMathLibrary.h:2253-2256` = `MakeRotator(Roll,
Pitch, Yaw)`. `unreal.Transform` keywords **`location`/`scale`** (reflected `Translation`/`Scale3D`
at `NoExportTypes.h:2105`/`:2109`, `HasNativeMake=MakeTransform` at `:2116`). **Standing instruction
holds: use keywords, never transpose.** The ingest bug sites are **already fixed to keywords at
HEAD** (`art_pass_park_v2.py:1716`; `art_pass_park.py:1007` with a comment citing the very pointers
above). AGENTS.md `§2.5:396-406` already correct — no edit.

⚠ **Refused to re-derive:** the "**27 bugged construction sites**" count in `§2.5:402` is
**INHERITED** (not re-swept this session). The current inventory is
`Research/rotator_sites_remaining_2026-10-07.md` ("remaining inventory after the W19 fix", dated
10-08). Update §2.5's number from that file in a future lane, not from the brief.

### Claim 6 — Epic Reflex plugin: do NOT mount → **VERIFIED; outcome #3's "NOT MOUNTED" is a verified negative.**

- `NightWithGrandpa.uproject` (113 lines): **0 `Reflex` tokens** (instrument-proven: `Streamline`=2
  at `:63`/`:97`). No Epic `Reflex`, no even-transitive `StreamlineReflex` entry.
- Engine `Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin` (26 lines): **exists**, `VersionName
  1.6` (`:6`), **`EnabledByDefault: false`** (`:11`).
- Reflex is owned by **Streamline**: `DefaultEngine.ini:577` `t.Streamline.Reflex.Enable=1`,
  `:578` `Mode=1`; `r.Streamline.UnregisterReflexPlugin=0` (`:556`).
- The conflict warning is real: `StreamlineReflex.cpp:33-39` (the Epic NVAPI Reflex plugin "is
  **incompatible** with the DLSS Frame Generation based implementation", default true,
  `ECVF_ReadOnly`), `:730-732` ("Reflex plugin enabled, which is incompatible…"), `:751-754`
  (else-branch recommends disabling the Epic plugin). Authoritative audit:
  `Research/reflex_plugin_mount_2026-10-07.md`.

AGENTS.md has **no Reflex-mount premise to correct** — `:664` says "DLSS SR/RR and Reflex working,"
which is true (Streamline Reflex). No edit made.

⚠ **Flag for the README lane (not mine):** the string **"outcome #3 … Epic plugin NOT MOUNTED"**
lives in `README.md §1.3` (the 12-outcome register). Restate it there as a *verified* negative with a
pointer to `reflex_plugin_mount_2026-10-07.md` so no future wave retries the mount.

---

## 2. AGENTS.md corrections applied (`git diff` — 3 insertions, 2 deletions; 835 → 836 lines)

1. **§4 `| L_ParkNight pawn |`** — replaced the `Fixed: PlayerStart_1 …` clause with the two-step fix
   (d0fe322 → W18 tree move → w21 fresh re-selection of `PlayerStart_0`), the wrong-pointer note,
   and the committed blob.
2. **§4 `| Levels |`** — `L_ParkNight` **666 675 → 669 675 B** and `Park and Factory re-measured and
   unchanged` → `Park re-saved at HEAD bd0f3e7 …; Factory re-measured and unchanged`.
3. **New §4 row `| Park lamps |`** — the claim-1 correcting record (see §1).

**Guard after editing:** `:871`/`:916`/`:917` navmesh pointers, the "values were SWAPPED" note, the
`set_actor_transform` refutation and the `bShouldTick` rule all re-verified **intact** (`grep`=1
each). §2.5 untouched. The dated historical table at `:42` deliberately **not** rewritten.

---

## 3. Flags I will NOT fix here (with owners)

| Item | Where | Why not fixed |
|---|---|---|
| `pawn_fits` "DIAGNOSIS" wording re-teaches the refuted reading | `Source\GrandpaNight\GrandpaNightGameMode.cpp:498` (comment) + `:509` (`pawn_fits=%d`) — this file is 2847 lines, both lines re-read verbatim | **`Source/**` barred.** §2.5 already corrects the concept; the engine source proves `pawn_fits=0` is a preference flag (`GameModeBase.cpp:1116-1123`), not a block. |
| `set_actor_transform` false rule (≈87 hits) | `docs\topic\tooling-contracts.md` §2.1, `_staging\build\*.py` comments, `Research\`, `BUILD_REPORT.md` | **`docs/**` barred; `_staging`/`BUILD_REPORT` out of lane.** Listed in §1.3. |
| "27 bugged `Rotator` sites" inherited count | `AGENTS.md §2.5:402` | Not re-swept; point future lane at `rotator_sites_remaining_2026-10-07.md`. |

---

## 4. Supersession index — `Research/*_2026-10-0*.md`

The date shows the session; **tracked** = in git, **UNTRACKED** = on disk only (a durability bug:
much of the 10-07 correctness work is uncommitted). Confidence: **H** = I read it this session,
**M** = header + lane-scope read, **L** = date/name classification only (not content-read).

**A. Rotation / engine-API dialectic (claims 3 & 5) — one authority, four inputs.**
| File | d | st | lines | Role |
|---|---|---|---|---|
| `standing_rule_corrections_2026-10-07.md` | 10-07 | **UNTRACKED** | 452 | ✅ **AUTHORITATIVE** — the consolidated, pointer-tabled verification. **Commit this file.** (H) |
| `web_verify_rotator_cloth_2026-10-07.md` | 10-07 | UNTRACKED | 638 | input — the lane that raised the Rotator/Encroach/set_transform/Cloth refutations. *Superseded by* the standing file; keep as upstream receipt. (M) |
| `rotator_scale_bug_sweep_2026-10-07.md` | 10-07 | UNTRACKED | 611 | input — the sweep that found the bugged ingest sites (vs HEAD `a284cc8`); fix landed `a2c685c`. (M) |
| `rotator_sites_remaining_2026-10-07.md` | 10-08 | UNTRACKED | 581 | ✅ **current inventory** of Rotator sites *after* the fix; this is what §2.5's "27 sites" should cite. (M) |
| `web_verify_wave20_2026-10-07.md` | 10-07 | UNTRACKED | 907 | wave-20 primary-source confirmations; feeds the above. (M) |

**B. 27-actor zeroing (claim 3).**
| File | st | Role |
|---|---|---|
| `investigate_27_actor_zeroing_2026-10-07.md` | tracked | ✅ **AUTHORITATIVE** — the incident evidence + UNEXPLAINED disposition. (M) |
| `Research/art_pass_park_2026-09-30.md:278` | — | origin of "27 actors" phrasing (cited by the standing file). (L) |

**C. Reflex / NVIDIA mount (claim 6) — a 10-04 cluster now answered by a 10-07 audit.**
| File | lines | Role |
|---|---|---|
| `reflex_plugin_mount_2026-10-07.md` | 42 | ✅ **AUTHORITATIVE** — do-not-mount verdict, engine+project mount state. (H) |
| `reflex_plugin_mount_2026-10-04.md` | 620 | *superseded in its mount verdict* by the 10-07 audit. (L) |
| `reflex_mount_closeout_2026-10-04.md` | 401 | earlier working/closeout; superseded by 10-07. (L) |
| `reflex_row_patch_2026-10-04.md` | 1299 | **different scope** (menu-row machinery); not superseded by the mount audit. (L) |

**D. Park lamps (claim 1).**
| File | Role |
|---|---|
| `park_lamp_mount_plan_2026-10-07.md` (241, tracked) | ⛔ **built on the stale pitched census */ its "11 toppled" premise is REFUTED for the shipped map by `_staging/w18_RECEIPT.md`. The live finding (4 upright + 7 sconces) lives in `w18_RECEIPT.md` (`_staging/`, **not** `Research/`) — cross-link the two or they will disagree. (H) |
| `park_props_and_lamps_2026-10-04.md` (887) · `park_uv_and_lamps_2026-10-04.md` (809) | earlier lamp authoring; predate the census misread. (L) |
| `park_geometry_census_2026-10-06.md` (649, tracked) | the census whose `r3(v)=[pitch,yaw,roll]` misread produced "toppled". (L) |

**E. PlayerStart selection (claim 2).**
| File | Role |
|---|---|
| `playerstart_selection_probe_2026-10-06.md` (822, tracked) | ✅ the selection-**mechanism** analysis (centroid rule, per-branch). (M) |
| `findplayerstart_rootcause_2026-10-01.md` (571) | earlier "no PlayerStart" root cause; the *applied* fix + fresh proof are `_staging/w18_RECEIPT.md` + `_staging/w21_pie_L_ParkNight_140611.log`. (L) |

**F. Navmesh (context for the shared engine-source-absent mistake).**
| File | Role |
|---|---|
| `navmesh_agent_cause_2026-10-07.md` (170) · `green_vs_runtime_2026-10-07.md` (302) · `web_verify_*_2026-10-07.md` | all assume `C:\Users\Ignat\UE5.8` is present — consistent with this session. (M) |

**Cross-cutting — two findings now live in multiple places that should point at ONE:**
- **The "engine source is on this machine" / values-SWAPPED facts** appear in
  `navmesh_agent_cause_2026-10-07.md`, `green_vs_runtime_2026-10-07.md`, and
  `standing_rule_corrections_2026-10-07.md §0`. `AGENTS.md §2.4` already carries the canonical
  form — the three Research files should cite §2.4, not each re-state it.
- **The `set_actor_transform` / `Rotator` / `bShouldTick` refutations** now appear in
  `web_verify_rotator_cloth_2026-10-07.md`, `rotator_*_2026-10-07.md`,
  `standing_rule_corrections_2026-10-07.md`, and `docs/topic/tooling-contracts.md` (as a *stale*
  subsection). **`docs/topic/tooling-contracts.md` alone carries no retraction** — it is the one
  register a reader is most likely to trust and the one place the fix has not landed. Flagged, not
  fixed (`docs/**` barred this lane).

**Durability action for the orchestrator:** commit the eight **UNTRACKED** 10-07 files above
(`standing_rule_corrections`, `web_verify_rotator_cloth`, `web_verify_wave20`, `rotator_scale_bug_sweep`,
`rotator_sites_remaining`, `hiding_spec_correction`, `navmesh_receipt_invalidation`,
`park_beyond_the_ring`, `park_buildings_plan`, `park_ground_grid_test`, `nondeterminism_sweep`,
`render_and_spawn_probe`) — much of this session's correctness record is currently on disk only.

---

## 5. What I refused to claim

- **No live re-measurement.** Lamp bounds/rotations (W18's), `.umap` collision, hearing distance —
  none were re-run this lane; each is attributed, not asserted.
- **The "27 bugged Rotator sites"** — inherited, not re-swept.
- **The 87 "omitted→IDENTITY" survivors** — inherited count, not re-swept repo-wide.
- **Whether the pitched lamp state reached disk** — w18's instrument was retracted; `UNVERIFIED`.
- **An accuracy claim on the `Research/*` I classified at confidence L** — by date/name only.
