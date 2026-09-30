# Docs truth pass — 2026-09-30

**Lane:** DOCS. **Scope:** `GDD.md`, `AGENTS.md`, `docs/topic/*.md` (9 files), this report.
**Method:** every number below was either re-measured from disk in this session or quoted from a
named file with its line. No editor, no build, no tests were run.

**Headline: 11 files changed, 22 claims corrected, 7 retracted.** Every retraction is preserved
as a retraction in place — the project's convention, and a good one.

---

## 1. What I re-measured myself (not inherited)

Per the project's own rule, a citation inherited from a brief is a claim with a file attached.
So these were re-derived from disk/source/logs in this session:

| Claim | Instrument | Result |
|---|---|---|
| Input actions | grep `GNIA_\|BindAction` in `GNCharacter.cpp` | **8** actions (`:181-187` + `:214`), **11** binds (`:633-645`) |
| `Esc` binding | `GNCharacter.cpp:215` | `IMC->MapKey(MenuAction, EKeys::Escape)` → `HandleMenuToggle` (`:645`) |
| `InitCapsuleSize` | grep in `GNThreat.cpp` | **`:582`**, not `:44`, not `:563` |
| Agent config lines | `Config\DefaultEngine.ini` | header `:816`, `!SupportedAgents` `:861`, `+SupportedAgents` `:862`, `bForceRebuildOnLoad` `:814` — **all four cited lines were stale** |
| Level sizes | `Get-Item …\Maps\*.umap` | 216 250 / 263 119 / 156 333 / 145 245 B — **4 of 4 existed** |
| Asset count | recursive `.uasset` | **306** |
| Test declaration | regex over `IMPLEMENT_*_AUTOMATION_TEST` in `Tests/` | **85 declared, 11 files, 16 rooted `GrandpaNight.`** |
| Test execution | `testrun_pc.log` line-hit count | **68 found / 68 completed / 68 Success / 0 Fail** (`:596`) |
| Shipping artefact | `Get-Item` | `GrandpaNight-Win64-Shipping.exe`, **180 350 976 B, 30.09 2:09:47** |
| Cutscene assets | glob `CS_*` | **9 files / 3 groups** — the collision in §4 |
| `GN_Cloth` | file sizes + sibling textures | 13 797 B + 4 textures = **a material, not a cloth asset** |

**The "17 of 85" figure is better than I was told, and I sharpened it.** The brief said 17 of 85
never execute. That is right, but the composition matters: **16 are mis-rooted and have never run
at all; the 17th, `NightWithGrandpa.Menu.Widget.SettingsRenders`, is correctly rooted and *was*
run** — alone, in `testrun_settings_render.log:3086`, `Result={Success}`. Calling all 17 "never
executed" would have been a small unearned claim, which is the failure mode this project
documents most.

---

## 2. Retractions (7)

| # | Retracted | Replaced by | Where |
|---|---|---|---|
| 1 | The antagonist "does not move" — a permanent 93 cm-suspension defect | **He demonstrably walks.** The diagnosis came from one 90 s frozen PIE sample, which cannot distinguish *stuck* from *had not started yet* | `AGENTS.md` §2.4 |
| 2 | "L_TowerNight and L_HomeDawn do not exist as `.umap`" | **All 4 exist.** And the 27.09 sizes were wrong by ~2× *while tagged `UNVERIFIED`* | `levels-and-art.md` §3, `known-false-claims.md` §35 |
| 3 | "There are no cutscenes" | **3 sequences exist** in `GrandpaNight\Cutscenes\`. `bindings=1` vs `binding_count 0` left **unresolved on purpose** | `horror-mechanics.md` §6.1, §34 |
| 4 | "The C++ source contains zero sound-playback calls" → the audio was unreachable | **61 clips imported and playing.** The grep had only swept two globs and never saw the director that grew later. A zero from a partial sweep is not an architecture fact | `audio-and-music.md` §0, §0.1 |
| 5 | "Sequencer cannot author an event key with a payload — an engine limitation" | **It can.** The gap was our MCP bridge (string-only payloads from Python) | `horror-mechanics.md` §6.2 |
| 6 | "PIE has never run on this machine" | **PIE ran twice, both full six-hour nights to `OnNightSurvived`.** The 12-log sweep was true about the logs it scanned and false about the world | `ai-and-npc.md` §6 |
| 7 | "All 44 voice lines are XTTS-v2, therefore CPML" | **They are VoxCPM2** (SHA256). The CPML verdict was read off the model card of software that did not produce them — see §3 | 5 files + `known-false-claims.md` §32 |

---

## 3. The one that matters most: the voice licence

**This is a release blocker that was resting on a false premise, and I did not replace it with a
guess.**

The 44 files are **VoxCPM2, not XTTS-v2**. Every "CPML = NON-COMMERCIAL" verdict in the project
was derived from `huggingface.co/coqui/XTTS-v2`'s model card. If the model was never XTTS, that
card has nothing to do with these files. **I did not look up VoxCPM2's licence and substitute
it** — I don't know it from evidence in this session, and inventing one would be the exact
failure this project records repeatedly.

So all five sites (`GDD.md` header + §5, `audio-and-music.md` §5/§6, `build-and-toolchain.md`
§4/§5, `licensing-and-provenance.md` §0/§1) now say the **basis is unverified** rather than
carrying a licence that may not apply. Net effect on the release question: the voice pack moves
from *"a stated commercial blocker"* to *"an unmeasured one"*, which is **worse**, not better,
and is honestly labelled. Silero's CC BY-NC-SA 4.0 is unaffected.

**Action for whoever owns this: read the real VoxCPM2 model card and rewrite those rows from it.**

**Independent corroboration found on disk while checking ownership** (not from the brief, and not
mine): `Audio\Voice_Upgrade\` contains `voxcpm2\`, `voxcpm2_pilot\`, `download_voxcpm2.py`,
`render_voxcpm2.py`, `swap_to_voxcpm2.py`, `meas_voxcpm2.json` — **and**
`_archive_xttsv2_cpml_20260928\`. The audio lane swapped the pack to VoxCPM2 and archived the old
CPML output. So the model identity is confirmed by the filesystem from a second direction, and
**the XTTS/CPML audio tree is not deleted but moved aside** — which is where the licence question
should now be answered from.

---

## 4. The `CS_*` name collision (new finding, not in my brief)

A glob on `CS_*` returns **9 files in 3 groups** and tells you nothing:

- `GrandpaNight\Cutscenes\CS_01_Gate` / `_02_Factory` / `_03_Dawn` — 17.7–17.8 kB, the **actual
  sequences**, named after the *phases*.
- `Audio\Music\CS_INTRO_Arrival` / `CS_MIDPOINT_Discovery` / `CS_FINALE_Escape_Dawn` — 4.0–8.2 MB,
  the **music beds**, named after `GDD.md` §11's *beat names*, documented as invented in
  `audio-and-music.md` §3.
- `Audio_Lossy\Music\` — the same three beds again, +14 bytes each.

The brief told me the three small ones had `bindings=1`; a previous check said
`binding_count 0`. **Both readings recorded, neither withdrawn** — resolving that needs one
editor inspection, and it's the cheapest open question in the cutscene area. The likely source of
the confusion is that a name lookup landed on the 8 MB beds and concluded they were the
sequences, or the reverse.

---

## 5. Corrections that were not retractions (15)

Numbers and pointers, corrected in place: `278`→**306** `.uasset`; level sizes; `52/52`→**68/68**
tests; `7 actions / 10 BindAction`→**8 / 11**; "8 test files"→**11**; `DefaultEngine.ini`
`:817-818`/`:772`→**`:861-862`/`:816`**; `GNThreat.cpp:44` and `:563`→**`:582`**;
`GNDCharacter` action lines `:171`/`:180-186`→**`:181-187`+`:214`**; bind lines
`:541-550`→**`:633-645`**; `GDD.md:41`→**`:46`** (noise radii); `GDD.md:42`→**`:48`** (hiding
verb); `GDD.md:44`→**`:49`** (the 8-minute night); "7 crash bundles"→**15 as of 30.09**;
"72 `.uasset`"→**306**; crash count heading reconciled instead of silently replaced.

**Three separate wrong-pointer classes in one pass**, which is worth naming:

1. **Config line drift.** A block of explanatory comments was added to `DefaultEngine.ini` and
   pushed every cited line down ~44. The *values* (44/192) never moved. `AGENTS.md` §2.4 already
   warned that a correct value can be inherited with a stale pointer — **and then did exactly
   that itself, in the same section.** Recorded as a retraction and standing rule 20.
2. **`GNMenuAction` was built separately** from the other seven actions (`:214`, not in the
   `:181-187` block), which is why the count was 7 and not 8 in three places. A group counted
   by its contiguous run misses the odd one out.
3. **Three `GDD.md` pointers landed on headings**, not on the sentences they claimed — the kind
   of error that survives because a heading and a sentence look alike in a grep result.

---

## 6. New section added: the render gate (`AGENTS.md` §4.1)

Requested by the brief, and it is the most valuable thing I added. I read all three PNGs with
the `read` tool before writing a word about them.

**What the renders show:**

- `gn_menu_main.png` — ✅ works. Three rows, `Play` / `Open Settings` / `Quit`. ⚠ **strings are
  English-only** while the project is RU/EN bilingual.
- `Saved\shots\gn_settings.png` — ⛔ **one row, `Display Mode`, no Back button.** A label, not a
  control, plus a soft-lock. This replaced "Settings menu: Not built," which was wrong in a way
  that mattered: *not built* and *built as a stub* are different amounts of remaining work.
- `gn_calib_screen.png` — 🚧 renders and is functional (4-step wizard, `Apply` correctly greyed),
  but the `0% 20% … 100%` tick strip is **near-illegible light-grey on light-grey** and the
  title/status text is **clipped at the left viewport edge**.

**The argument I put in the doc:** 63 green assertions were all true and the screen was still
broken. Assertions are claims about *fields*; a render is the only claim about the *screen*.
The acceptance questions are three — does it render, can the player leave it, can the player read
it — because the first two pass on the settings page.

**Also corrected while I was there:** `gn_settings.png` is **not** in `Research\evidence\`. The
brief described all three as committed there; only two are (`git ls-files Research/evidence/`
returns exactly `gn_calib_screen.png` and `gn_menu_main.png`). The settings shot lives at
`Saved\shots\`, which is gitignored. **The one render that documents the worst defect is the one
nobody can find.** The section says so.

---

## 7. Unresolved — reported, not guessed

1. **`bindings=1` vs `binding_count 0`** on the three cutscene sequences. One editor inspection.
2. **The voice licence** (§3). Read the VoxCPM2 card.
3. **Whether the 12-channel SFX masters' 10-of-12-empty channels** is intended. 30/30 projects
   rendered ≠ the 7.1 deliverable has 7.1 content in it.
4. **The 26.7 % pin figure** (§37) — `obj_text` writes no vertex colours, so pin weights were
   very likely never in the file. Re-measure before tuning; my note says re-measure first, not
   "it's 26.7 %."
5. **Park art** — still `UNVERIFIED` in both directions. The factory half *is* now settled
   (not a greybox: 0 `/Engine/BasicShapes`, 15 real meshes, 82 `SM_` tokens).
6. **The crash count** (7 vs 15) — both correct for their dates. Recounted, don't inherit.

## 8. Not touched, deliberately

`README.md`, `BUILD_REPORT.md`, `AUDIO_SOURCES.md`, and everything under `Source\` and `Config\`
are other lanes'. Note for them: **`AUDIO_SOURCES.md` still registers the voice pack as
"44 YES" on a CPML basis** — that registry inherits the same false premise, and `README.md` /
`BUILD_REPORT.md` still carry the pre-30.09 asset counts and test numbers I corrected here.
`Research/DOCS_TRUTH_AUDIT.md` predates this pass and now needs a row for it.
