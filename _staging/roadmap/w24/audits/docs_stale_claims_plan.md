# Docs stale-claims plan — AGENTS.md / README.md / BUILD_REPORT.md

**Lane:** L13 (read-only docs audit; this file is the only write besides `_staging/roadmap/INDEX.md`).
**Measured:** 2026-12-17 · branch `main` · HEAD `9c01e6f` ("w24 merged gate: build Succeeded, lint
PASS 0/77, suites 405/404/1 and 412/411/1 (MISSING 0)").
**Truth source used:** `docs/ROADMAP.md:3-20`, re-read at lane close — banner is now
`2026-12-16 · w24 wave folded (voice-language persistence fix · GAP-3 sweep · GAP-19 attempt-11
measured partial · 16-lane audit wave) · UE 5.9`. Entry state at lane open was the 2026-12-10 w23
fold (`404/403/1` and `411/410/1`); the w24 gate receipt landed and commit `9c01e6f` folded w24
during the lane, so the replacement wording below targets the **folded w24 counts**:
**`-nullrhi 405 / 404 / 1`, RHI `412 / 411 / 1`, both MISSING 0**, one by-design red each
(`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`), roster **+1 / 0**
vs w23 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage-proven red at
`GNSubtitleTests.cpp:1166`), **lint PASS 0/77**, build **`Result: Succeeded`** (UBA 114.89 s);
gate receipt `_staging/roadmap/w24/w24_gate_receipt.md` (`:7` GREEN; `:144-145` found 405 =
Success 404 + Fail 1, MISSING 0; `:161-162` found 412 = Success 411 + Fail 1, MISSING 0;
`:180-181` before/after table; sabotage 405/403/2 at `:70-72`); runners
`_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log` and
`_staging/roadmap/w24/w24merged_suite_rhi_runner.log`; build `_staging/roadmap/w24/w24_merged_build.log:9`
(lint) and `:183` (`Result: Succeeded`).

> **If a later docs pass runs after a newer fold:** take the live counts from the
> `docs/ROADMAP.md` banner at that moment, never from this plan. Every replacement below is
> exact wording proposed for the state measured 2026-12-17 (HEAD `9c01e6f`).

**Do not edit here:** only the three docs' owners apply these. No file outside
`_staging/roadmap/INDEX.md` and this plan was written by lane L13.

---

## 1. Summary

| File | Stale claims found | IDs |
|---|---|---|
| `AGENTS.md` | **7** | A1–A7 |
| `README.md` | **11** | R1–R11 |
| `BUILD_REPORT.md` | **3** | B1–B3 |
| **Total** | **21** (18 in AGENTS+README) | |

Top 5 lines (the ones a reader hits first):

1. `AGENTS.md:5-19` — top status block still says w21 is the folded tree and quotes the w21 gate
   `396 / 395 / 1` and `403 / 402 / 1`; w22/w23/w24 are absent.
2. `README.md:3-8, 14-15` — ПРОХОД ПРАВДЫ horizon still `2026-12-09` / HEAD `820b5bf`; "Suite —
   newest measured" still `356 / 355 / 1` and `363 / 362 / 1`.
3. `README.md:20-27` — current Shipping artifact still declared `_ship/W18`, exe 191 000 064 B,
   sha256 `a47b7fe9…`; current is `_ship\W21`, exe 191 028 224 B, sha256 `93e4cf7a…`.
4. `README.md:450, 466, 467` — the status table rows for Бинарники / Сборка / Тесты repeat the
   `_ship/W18` archive and the w18 suite counts as current.
5. `BUILD_REPORT.md:3, 35-48` — top session block still headed w21 "CURRENT", counts
   `396 / 395 / 1` and `403 / 402 / 1`; no w22/w23/w24 block exists.

---

## 2. AGENTS.md

### A1 — `AGENTS.md:5-19` top status block (w21 fold, no w22/w23/w24)

**Current text (quoted):**
- `:5-6` "**📌 STATUS OF RECORD — 2026-12-10.** The status and plan of record is **`docs/ROADMAP.md`** (truth-folded 2026-12-10)."
- `:7` "**w21 MetaSound wiring — folded 2026-12-10.**"
- `:13-14` "Gate: suites **396 / 395 / 1** (`-nullrhi`) and **403 / 402 / 1** (RHI), MISSING 0, roster +5/0; lint **PASS 0/77**; build `Result: Succeeded`."
- `:19` "**The w19/w18 suite numbers below are the state they described, not superseded facts about w21.**"

**Measured current truth:** `docs/ROADMAP.md:3-20` folds the w24 wave on 2026-12-16 (commit
`9c01e6f`): "The merged w24 tree measures **405 / 404 / 1 (`-nullrhi`)** and **412 / 411 / 1 (RHI)**,
both MISSING 0, one by-design red each; the roster is **+1 added / 0 removed** against the w23 tree
(`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, green in both populations and sabotage-proven red
at `GNSubtitleTests.cpp:1166`); lint **PASS 0/77**; build `Result: Succeeded` (UBA 114.89 s)."
History in the same banner: w23 **404 / 403 / 1** and **411 / 410 / 1** (+3
`NightWithGrandpa.Cutscene.PlayAnim*`); w22 **401 / 400 / 1** and **408 / 407 / 1** (+5: 2
`GrandpaNight.SpatialDownmix.Kernel*` + 3 `NightWithGrandpa.Cutscene.Skip*`); w21 **396 / 395 / 1**
and **403 / 402 / 1** (+5 `GrandpaNight.MetaSound.*`); w18 **356 / 355 / 1** and **363 / 362 / 1**.
w24 delivery: voice-language persistence fix — `SetLanguage` creates `Saved/GNVoice.ini` via
`GConfig->SetFile` + `SetString` + `Flush` (`Source/GrandpaNight/GNVoiceSubsystem.cpp:322-359`, +1
test, `_staging/roadmap/w24/w24_voice_persist_receipt.md`); GAP-3 sweep — 200 scripts retargeted to
`E:\fortnite\UE_5.9`, 30 kept (9 history + 21 prose), 0 unresolved, 226/226 subpaths exist
(`_staging/roadmap/w24/w24_gap3_receipt.md:10,13,17`); GAP-19 attempt 11 executed and **NOT
certified** — PASS 5 / FAIL 1 / VOID 5, top verdict `INSTRUMENT FAILED`
(`_staging/roadmap/w24/w24_gap19_receipt.md`, `gap19/gap19_pie_result.json`). Gate receipt
`_staging/roadmap/w24/w24_gate_receipt.md`.

**Proposed replacement text (exact):**

```markdown
> **📌 STATUS OF RECORD — 2026-12-16.** The status and plan of record is
> **`docs/ROADMAP.md`** (truth-folded 2026-12-16). This file is orientation and rules; where a
> number below disagrees with ROADMAP §2/§3.2, ROADMAP wins.
>
> **w24 merged gate — folded 2026-12-16 (commit `9c01e6f`).** The merged w24 tree measures
> **405 / 404 / 1** (`-nullrhi`) and **412 / 411 / 1** (RHI), both MISSING 0, one by-design red each;
> the roster is **+1 added / 0 removed** against w23 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`,
> green in both populations, sabotage-proven red at `GNSubtitleTests.cpp:1166`); lint **PASS 0/77**;
> build `Result: Succeeded` (UBA 114.89 s). Delivered: RU/EN voice-language persistence fix
> (`GNVoiceSubsystem.cpp:322-359`; `_staging/roadmap/w24/w24_voice_persist_receipt.md`); GAP-3
> stale-engine sweep (200 scripts retargeted to `E:\fortnite\UE_5.9`, 30 kept;
> `_staging/roadmap/w24/w24_gap3_receipt.md`); GAP-19 attempt 11 executed and **NOT certified**
> (PASS 5 / FAIL 1 / VOID 5; `_staging/roadmap/w24/w24_gap19_receipt.md`). Gate receipt
> `_staging/roadmap/w24/w24_gate_receipt.md`.
>
> **History — earlier folded trees:** w23 **404 / 403 / 1** and **411 / 410 / 1** (+3
> `NightWithGrandpa.Cutscene.PlayAnim*`); w22 **401 / 400 / 1** and **408 / 407 / 1** (+5: 2
> `GrandpaNight.SpatialDownmix.Kernel*` + 3 `NightWithGrandpa.Cutscene.Skip*`); w21
> **396 / 395 / 1** and **403 / 402 / 1** (+5 `GrandpaNight.MetaSound.*`); w18 **356 / 355 / 1**
> and **363 / 362 / 1**. The suite numbers in the w18/w19/w21 blocks below describe those trees;
> they are not superseded facts about w24. **W12 delivered 2026-12-10:** cook inclusion at
> `Config/DefaultGame.ini:209`, both MetaSound seam branches proven in packaged Development
> archives, **`_ship\W21` is the current release archive**
> (`_staging/roadmap/w12/w12_release_receipt.md`).
```

### A2 — `AGENTS.md:199` "RULED-BUT-NOT-BUILT: P2-10 MetaSound wiring … CS_03 re-shoot"

**Current text (quoted):**
> `:198-200` "Still OPEN / RULED-BUT-NOT-BUILT: **P2-10 MetaSound wiring** (ruled WIRE, no lane yet), the **V5.5 render gates** for the new HUD/menu widgets and the **CS_03 re-shoot** (editor work, owed)."

**Measured current truth:** this sentence is inside the 2026-12-08 w17 block, whose build-statuses
line `:206` already says "SUPERSEDED 2026-12-09", but the RULED-BUT-NOT-BUILT list was never
updated. All three closed later: P2-10 MetaSound **WIRED** in w21 (5 `GrandpaNight.MetaSound.*`
tests; gate 396/395/1 and 403/402/1, `_staging/roadmap/w21/w21_wave_receipt.md:90-95`) and cooked
in W12 (`_ship\W21`, `_staging/roadmap/w12/w12_release_receipt.md:23,39-41,58-59,81-82,144`); the
V5.5 HUD/menu render gates **PASS** in w18 E2 (UMG front-end 4/4 with `scroll_proof=True`, HUD 4/4;
AGENTS header `:214-215`); the CS_03 re-shoot delivered in w19 (`EYES_COUNT VERDICT: PASS
eyes_clearly=43 eyes_incl_slivers=43 N_unique=44 bar=17/20 validity=OK`,
`_staging/roadmap/w19_cs03_eyes_receipt.md:14`) and the CS_03 head-turn both halves in w23 (baked
beat keys 7→8, `_staging/roadmap/w23/w23_editor_receipt.md:21,76`; receiver `PlayAnim`,
`_staging/roadmap/w23/w23_handler_receipt.md:4-5`, commit `2340989`).

**Proposed replacement text (exact):** replace the one sentence with:
> **History (this w17 paragraph is kept as history — all three items closed later):** P2-10 MetaSound wiring — WIRED in w21 (`_staging/roadmap/w21/w21_wave_receipt.md`) and cooked in W12 (`_ship\W21`, `_staging/roadmap/w12/w12_release_receipt.md`); V5.5 HUD/menu render gates — PASS in w18 E2 (4/4 each); CS_03 re-shoot — w19 (`eyes_clearly=43 eyes_incl_slivers=43 N_unique=44`, `_staging/roadmap/w19_cs03_eyes_receipt.md:14`) plus the w23 head-turn bake (CS_03_Dawn keys 7→8, commit `2340989`, `_staging/roadmap/w23/w23_editor_receipt.md:21`).

### A3 — `AGENTS.md:934` AAA art detail (1 of 27, two "structural" blockers)

**Current text (quoted):**
> "🚧 **~5 %, and NOT "aspirational but progressing" — the measured figure is 1 of 27 checklist items, and ZERO of its four acceptance gates have ever executed.** ⛔ **Two of those gates are structurally unreachable, not merely undone:** `GN_Face` has **NO Normal input** and is `MSM_DefaultLit`, so pores and SSS cannot run; `GN_Cloth` is `BLEND_Opaque`, so the Masked tatter pass is **impossible by blend mode**."

**Measured current truth:** `_staging/roadmap/w22/w22_status_audit.md:45` (P1-5 row) — byte scan
unchanged: "`design_aaa_gates.md` corrects the row's framing: it is **0 of 27** (not 1),
`MSM_DefaultLit` does not block the Normal input (the normal map asset is absent), and
`BLEND_Opaque` is causally backwards (the `T_Cloth_Tatter` mask asset does not exist). … | **OPEN**
— with premise corrections; 0/27, 0/4; design ready, no ruling |" citing
`_staging/roadmap/design_aaa_gates.md:24-33`, `:112-116`.

**Proposed replacement text (exact):**
> | AAA art detail | 🚧 **~5 % — measured 0 of 27 checklist items, and 0 of 4 acceptance gates executed** (`_staging/roadmap/w22/w22_status_audit.md:45`, correcting the earlier "1 of 27"). Both earlier "structural" blockers were premise errors: `GN_Face` is `MSM_DefaultLit`, but that does not block Normal input — the normal-map asset is simply absent; `GN_Cloth` is `BLEND_Opaque` and the masked tatter pass is missing because the `T_Cloth_Tatter` mask asset does not exist. Still OPEN — design ready (`_staging/roadmap/design_aaa_gates.md:24-33, :112-116`), no owner ruling |

### A4 — `AGENTS.md:945` Navmesh row (tower z=1050 reads 0/441)

**Current text (quoted):**
> "⛔ **But the tower grid at z=1050 still reads `tested=441 on_mesh=0` with an explicit `query_extent=300`** (w18 E7, `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`), so tower coverage is **plane-dependent and NOT settled**."

**Measured current truth:** `_staging/roadmap/w23/w23_editor_receipt.md:16-25` — editor pack stage 3
**PASS**: "`z=1050: 2/441`, band 690–1150; ground controls 441/441" (`:23`). The earlier w18 E7
`on_mesh=0` reading at z=1050 is superseded by that measurement.

**Proposed replacement text (exact):** replace the quoted sentence with:
> 🔁 **2026-12-10 (w23 editor stage 3, PASS): the tower grid at z=1050 reads `z=1050: 2/441`, band 690–1150, with ground controls 441/441** (`_staging/roadmap/w23/w23_editor_receipt.md:23`); the earlier w18 E7 `on_mesh=0` reading at z=1050 is superseded. Tower coverage is a band-limited bake (band 690–1150) over a 441/441 ground plane.

### A5 — `AGENTS.md:949` Tests row (CURRENT counts are w18: 356/355/1 and 363/362/1)

**Current text (quoted):**
> "✅ **2026-12-09 (w19 docs pass): the CURRENT counts are 356 found / 355 Success / 1 Fail (`-nullrhi`) and 363 / 362 / 1 (RHI), both MISSING 0, on the merged w18 tree at HEAD `820b5bf`.**"

**Measured current truth:** w24 folded gate (`docs/ROADMAP.md:3-15`; commit `9c01e6f`):
`-nullrhi` **405 found / 404 Success / 1 Fail**, RHI **412 found / 411 Success / 1 Fail**, both
MISSING 0, one by-design red each (`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`);
roster +1/0 vs w23 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage 405/403/2);
`_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181`; runner logs
`_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log` and `w24merged_suite_rhi_runner.log`.
History: w23 404/403/1 and 411/410/1 (`_staging/roadmap/w23/w23merged_suite_nullrhi_runner.log:28-31`,
`w23merged_suite_rhi_runner.log:43-46`); w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1;
w19 391/390/1 and 398/397/1; w18 356/355/1 and 363/362/1.

**Proposed replacement text (exact):** replace the opening bold sentence (keep the rest of the row
as labelled history) with:
> ✅ **2026-12-16 (w24 merged gate, commit `9c01e6f`): the CURRENT counts are 405 found / 404 Success / 1 Fail (`-nullrhi`) and 412 / 411 / 1 (RHI), both MISSING 0, on the merged w24 tree.** One by-design red each (`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`); roster +1/0 vs w23 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage-proven red at `GNSubtitleTests.cpp:1166`); lint PASS 0/77; build `Result: Succeeded` (UBA 114.89 s). Sources: `docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181`; `_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log`; `_staging/roadmap/w24/w24merged_suite_rhi_runner.log`. **History:** w23 404/403/1 and 411/410/1; w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1; w19 391/390/1 and 398/397/1; w18 356/355/1 and 363/362/1.

### A6 — `AGENTS.md:939` MetaSounds row (w21 gate counts inside the row)

**Current text (quoted):** "Gate: suites **396/395/1** and **403/402/1** (MISSING 0), lint PASS 0/77."

**Measured current truth:** those are the w21 gate counts of record
(`_staging/roadmap/w21/w21_wave_receipt.md:90-95`), historical; the current tree is w24
405/404/1 and 412/411/1 (`docs/ROADMAP.md:3-15`).

**Proposed replacement text (exact):** replace that span with:
> Gate at the w21 fold (history; current counts are in the status block above and `docs/ROADMAP.md` banner — w24: 405/404/1 and 412/411/1): suites **396/395/1** and **403/402/1** (MISSING 0), lint PASS 0/77.

### A7 — `AGENTS.md:943` Cutscenes/chases row ("CS_03 eyes count is still owed")

**Current text (quoted):**
> "✅ **Re-confirmed at HEAD `820b5bf` (2026-12-09): `CameraCutsAreBound` is Success in the merged RHI run (`_staging/testrun_w18merged_rhi.log.copy:6069`), and the framing half of the question is answered by the w18 E3P staged-hold PIE frame (see the W18 block and ROADMAP §4 P1-4); the CS_03 eyes count is still owed.**"
> Also in the same row: "**What remains open is FRAMING QUALITY** — whether each cut actually composes the antagonist needs a PIE capture (the CS_03 eyes bar below is that question)."

**Measured current truth:** the eyes count was delivered in w19 —
`_staging/roadmap/w19_cs03_eyes_receipt.md:14`:
`EYES_COUNT VERDICT: PASS eyes_clearly=43 eyes_incl_slivers=43 N_unique=44 bar=17/20 validity=OK`
(AGENTS' own header `:70-73` already records it closed). The CS_03 head-turn was delivered in w23
both halves: baked event keys 7→8 (`_staging/roadmap/w23/w23_editor_receipt.md:21`, `:76`) and
receiver `PlayAnim` (`_staging/roadmap/w23/w23_handler_receipt.md:4-5`,
`GNCutsceneReceiver.cpp:414-417`, commit `2340989`). The one residual from the packaged-night lane
is evasive play, not framing: the w19 packaged night over W18 had the player stand still
(`_staging/roadmap/w19_packaged_night_receipt.md`, per AGENTS header `:87-92`).

**Proposed replacement text (exact):** replace the tail of the quoted sentence
"the CS_03 eyes count is still owed.**" with:
> the CS_03 eyes count was delivered in w19 (43/43/44, `_staging/roadmap/w19_cs03_eyes_receipt.md:14`) and the CS_03 head-turn beat was baked in w23 (keys 7→8, commit `2340989`, `_staging/roadmap/w23/w23_editor_receipt.md:21`).**
And replace "**What remains open is FRAMING QUALITY** — whether each cut actually composes the antagonist needs a PIE capture (the CS_03 eyes bar below is that question)." with:
> **Framing quality is measured (w19: 43/43/44)**; what remains open is evasive play in a packaged night (the packaged-night receipt stood still through both chase windows) and the w23 head-turn reception in a packaged run.

---

## 3. README.md

### R1 — `README.md:3-8` ПРОХОД ПРАВДЫ horizon 2026-12-09 / w18 / HEAD `820b5bf`

**Current text (quoted):**
- `:3` "## ✅ ПРОХОД ПРАВДЫ 2026-12-09 — горизонт поднят с 2026-10-05 до волны w18"
- `:6-8` "HEAD на момент прохода — **`820b5bf`** (не `b0cb55e`: после него легли `58cd0f6` → `2df8f86` → `29ec890` → `6950778` → `820b5bf`)."

**Measured current truth:** `docs/ROADMAP.md:3-20` folds the w24 wave on 2026-12-16: 405/404/1
(`-nullrhi`) and 412/411/1 (RHI), MISSING 0, roster +1/0 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`),
lint PASS 0/77, build `Result: Succeeded` (UBA 114.89 s); commit `9c01e6f` ("w24 merged gate: build
Succeeded, lint PASS 0/77, suites 405/404/1 and 412/411/1 (MISSING 0)") is HEAD as measured by
`git log -1`.

**Proposed replacement text (exact):** replace `README.md:3-8` with:
```markdown
> ## ✅ ПРОХОД ПРАВДЫ 2026-12-16 — горизонт поднят до волны w24 (merged gate `9c01e6f`)
>
> **Truth pass 2026-12-16 — horizon raised to the w24 wave; receipts in `docs/ROADMAP.md` §2/§7.**
> Этот проход читал диск и исходники 2026-12-16/17; каждое заменённое число ниже имеет свою
> квитанцию. HEAD на момент прохода — **`9c01e6f`** («w24 merged gate: build Succeeded, lint PASS
> 0/77, suites 405/404/1 and 412/411/1 (MISSING 0)»). Прежний горизонт 2026-12-09 / w18 / HEAD
> `820b5bf` — история, см. блоки ниже.
```

### R2 — `README.md:14-15` Suite counts 356/355/1 and 363/362/1

**Current text (quoted):**
> `:14-15` "- **Suite — newest measured, НЕ сертифицированный гейт:** `-nullrhi` **356 found / 355 Success / 1 Fail**, RHI **363 / 362 / 1**, обе **MISSING 0**, единственный красный в обеих — by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`"

**Measured current truth:** w24 merged gate (certified): `-nullrhi` **405 found / 404 Success /
1 Fail**, RHI **412 / 411 / 1**, both MISSING 0, roster +1/0 vs w23, sabotage 405/403/2; lint PASS
0/77; build `Result: Succeeded` (`docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181`).
History: w23 404/403/1 and 411/410/1; w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1;
w18 356/355/1 and 363/362/1.

**Proposed replacement text (exact):**
```markdown
> - **Suite — w24 merged gate (`9c01e6f`), сертифицированный:** `-nullrhi` **405 found / 404
>   Success / 1 Fail**, RHI **412 / 411 / 1**, обе **MISSING 0**, единственный красный в обеих —
>   by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`;
>   roster +1/0 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage-proven red at
>   `GNSubtitleTests.cpp:1166`); lint PASS 0/77; build `Result: Succeeded` (UBA 114.89 s).
>   `docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181`.
>   **История:** w23 404/403/1 и 411/410/1; w22 401/400/1 и 408/407/1; w21 396/395/1 и 403/402/1;
>   w18 356/355/1 и 363/362/1.
```

### R3 — `README.md:20-27` Shipping-артефакт `_ship/W18` (exe 191 000 064 Б)

**Current text (quoted):**
> `:20-23` "**Shipping-артефакт — `_ship/W18`, не `_ship/Roadmap`:** launcher `_ship/W18/Windows/GrandpaNight.exe` **174 080 Б**, sha256 `dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25`; staged `…/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 000 064 Б**, sha256 `a47b7fe9…2e99f`"

**Measured current truth:** `_ship\W21` (W12, 2026-12-10) is the current release archive
(`docs/ROADMAP.md:21-23`). `_staging/roadmap/w12/w12_release_receipt.md:53-61`:
launcher `Windows/GrandpaNight.exe` 174 080 B sha256
`dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25`;
`Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 028 224 B** sha256
`93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea` (byte-identical to built,
`:63-65`); `pakchunk0-Windows.pak` **12 565 019 B** sha256
`17ac4833883d6ce125478fc1f579faed9f7e696eb716d10620a139f6318d7590`;
`.ucas` 744 801 392 B; `.utoc` 516 730 B. utoc content: 8 `/Game/Audio/MetaSound` + 46
`/Game/Audio/SFX` (W18 0/0), +7 616 146 B (`:79-85`, `:96-99`); cook `BUILD SUCCESSFUL`,
`EXITCODE=0` (`:39-41`).

**Proposed replacement text (exact):**
```markdown
> - **Shipping-артефакт — `_ship\W21` (W12, 2026-12-10), не `_ship/W18` и не `_ship/Roadmap`:**
>   launcher `_ship\W21\Windows\GrandpaNight.exe` **174 080 Б**, sha256
>   `dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25`; staged
>   `…/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256
>   `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea` — **байт-в-байт равен**
>   собранному; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256
>   `17ac4833883d6ce125478fc1f579faed9f7e696eb716d10620a139f6318d7590`; `.ucas` 744 801 392 Б;
>   `.utoc` 516 730 Б. В utoc: **8** `/Game/Audio/MetaSound` + **46** `/Game/Audio/SFX`
>   (W18: 0/0), +7 616 146 Б. Receipt: `_staging/roadmap/w12/w12_release_receipt.md:53-61,79-85,96-99`.
>   **История:** `_ship/W18` (2026-12-09) — exe 191 000 064 Б, sha256 `a47b7fe9…2e99f`.
```

### R4 — `README.md:28` packaged night over `_ship/W18` presented as current

**Current text (quoted):**
> `:28` "**Ночь в упакованной сборке `_ship/W18` — СДАНА 2026-12-09 (lane packaged-night):**"

**Measured current truth:** the W18 packaged night is real and stays as a receipt
(`_staging/roadmap/w19_packaged_night_receipt.md`) but it belongs to the *previous* archive. Current
archive `_ship\W21` (W12) has its own packaged proof: both MetaSound seam branches in packaged
Development archives — branch A `usable=1` + 4 `metasound play`, branch B `missing … falling back`
+ 4 WAV `surface step` (`_staging/roadmap/w12/w12_release_receipt.md:130-185`). A full packaged
night on `_ship\W21` was not found in this session's receipts — **UNVERIFIED**.

**Proposed replacement text (exact):** prefix the line with history label and append the current
state after that paragraph:
> **История (архив `_ship/W18`, 2026-12-09):** ночь в упакованной сборке `_ship/W18` — СДАНА 2026-12-09 (lane packaged-night) …
> **Текущий архив `_ship\W21` (2026-12-10):** обе ветки MetaSound-шва доказаны в упакованных Development-архивах (A: `usable=1` + 4 `metasound play`; B: `missing … falling back` + 4 WAV `surface step`, `_staging/roadmap/w12/w12_release_receipt.md:130-185`); полный ночной прогон на упакованном `_ship\W21` — `UNVERIFIED` (в квитанциях этой сессии не найден).

### R5 — `README.md:450` Бинарники row (`_ship/W18`, 191 000 064 Б)

**Current text (quoted):**
> "✅ **ПРАВКА 2026-12-09 (w18, попытка 3): действующий архив — `_ship/W18`, не `_ship\Roadmap`.** Перемерено этой сессией: launcher `_ship/W18/Windows/GrandpaNight.exe` **174 080 Б, sha256 `dafbe108…3f25`**; staged exe `_ship/W18/Windows/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 000 064 Б, sha256 `a47b7fe9…e99f`** — и он **побайтово равен** собранному"

**Measured current truth:** as R3 — `_ship\W21` is current (`docs/ROADMAP.md:21-23`;
`_staging/roadmap/w12/w12_release_receipt.md:53-61`): exe 191 028 224 B `93e4cf7a…81fea`, pak
12 565 019 B `17ac4833…7590`, ucas 744 801 392 B, utoc 516 730 B, launcher 174 080 B
`dafbe108…3f25`, utoc 8 MetaSound + 46 SFX.

**Proposed replacement text (exact):** replace the first sentence through "…равен собранному" with:
> ✅ **ПРАВКА 2026-12-16: действующий архив — `_ship\W21` (W12, 2026-12-10), не `_ship/W18` и не `_ship\Roadmap`.** Перемерено: launcher `_ship\W21\Windows\GrandpaNight.exe` **174 080 Б, sha256 `dafbe108…3f25`**; exe **191 028 224 Б, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`** — побайтово равен собранному; `pakchunk0-Windows.pak` **12 565 019 Б, sha256 `17ac4833…7590`**; `.ucas` 744 801 392 Б; `.utoc` 516 730 Б; в utoc 8 MetaSound + 46 SFX (W18: 0/0), +7 616 146 Б (`_staging/roadmap/w12/w12_release_receipt.md:53-61,79-85,96-99`). **История:** `_ship/W18` — exe 191 000 064 Б, sha256 `a47b7fe9…e99f`; `_ship\Roadmap` — WAYPOINT, не релиз.

### R6 — `README.md:465` PIE row ("merged w18 дал 356/355/1 и 363/362/1")

**Current text (quoted):**
> "✅ **Сборка и suite с тех пор прогонялись:** merged w18 дал 356/355/1 и 363/362/1 (строка «Тесты»); ⛔ **ночной PIE-прогон на 480 с ещё не делался** — это открытый пункт ROADMAP P1-2"

**Measured current truth:** w24 merged gate is 405/404/1 and 412/411/1 (`docs/ROADMAP.md:3-15`). The
480 s PIE night status is outside this audit; leave that clause alone.

**Proposed replacement text (exact):**
> ✅ **Сборка и suite с тех пор прогонялись:** merged w24 дал 405/404/1 и 412/411/1 (строка «Тесты»; история: w18 356/355/1 и 363/362/1); ⛔ **ночной PIE-прогон на 480 с ещё не делался** — это открытый пункт ROADMAP P1-2

### R7 — `README.md:466` Сборка row (`_ship/W18`, 191 000 064 Б)

**Current text (quoted):**
> "| **Сборка** | ✅ **ПРАВКА 2026-12-09 (w18, попытка 3): действующий архив — `_ship/W18`.** Перемерено этой сессией: `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 000 064 Б** (2026-12-09 16:59), sha256 `a47b7fe91d70…e99f`; staged exe `_ship/W18/Windows/NightWithGrandpa/Binaries/Win64/…` — **тот же sha256**, побайтово; launcher **174 080 Б**, sha256 `dafbe108be1f…3f25`."

**Measured current truth:** as R3/R5 (`_ship\W21`, W12; `_staging/roadmap/w12/w12_release_receipt.md:39-61`).
The LTO paragraph inside this same row (1 254 `.obj`, `/LTCG` once, `/GL` on 74 surviving rsp) was
not re-measured here and is not part of this claim.

**Proposed replacement text (exact):** replace the W18 opening sentence (up to and including the
launcher sha) with:
> ✅ **ПРАВКА 2026-12-16: действующий архив — `_ship\W21` (W12, 2026-12-10).** `GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256 `17ac4833…7590`; `.utoc` 516 730 Б; launcher **174 080 Б**, sha256 `dafbe108…3f25`; кук `BUILD SUCCESSFUL`, `EXITCODE=0` (`_staging/roadmap/w12/w12_release_receipt.md:39-61`). **История:** W18 — exe 191 000 064 Б, sha256 `a47b7fe9…e99f`; кук `cook EXITCODE=0` (`_staging/w18_cook_w3.log:122`).

### R8 — `README.md:467` Тесты row (356/355/1 and 363/362/1 as NEWEST MEASURED)

**Current text (quoted):**
> "✅ **ПРАВКА 2026-12-09 — NEWEST MEASURED (не сертифицированный гейт), пересчитано из собственных строк каждого лога этой сессией:** `-nullrhi` **356 found / 355 Success / 1 Fail**, RHI **363 / 362 / 1**; обе **MISSING 0**, `no verdict 0`, `crash lines 0`. Единственный красный в обеих — by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (`_staging/w18merged_nullrhi_runner2.log:28,45-46`; `_staging/w18merged_rhi_runner2.log:43,60-61`)."

**Measured current truth:** w24 merged gate (`9c01e6f`), certified: `-nullrhi` 405 found / 404
Success / 1 Fail; RHI 412 / 411 / 1; both MISSING 0; one by-design red each; roster +1/0
(`GrandpaNight.Voice.LanguagePersistsToAnIniFile`); sabotage 405/403/2; lint PASS 0/77; build
Succeeded (`docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181,70-72`;
runner logs under `_staging/roadmap/w24/`).

**Proposed replacement text (exact):** replace the opening sentence and the red-pointer sentence with:
> "✅ **ПРАВКА 2026-12-16 — w24 merged gate (`9c01e6f`), сертифицированный:** `-nullrhi` **405 found / 404 Success / 1 Fail**, RHI **412 / 411 / 1**; обе **MISSING 0**, `no verdict 0`, `crash lines 0`. Единственный красный в обеих — by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`; roster +1/0 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage-proven red at `GNSubtitleTests.cpp:1166`); lint PASS 0/77; build `Result: Succeeded` (`docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md:7,144-145,161-162,180-181,70-72`; `_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log`; `_staging/roadmap/w24/w24merged_suite_rhi_runner.log`). **История:** w23 404/403/1 и 411/410/1; w22 401/400/1 и 408/407/1; w21 396/395/1 и 403/402/1; w18 356/355/1 и 363/362/1 (`_staging/w18merged_nullrhi_runner2.log`, `_staging/w18merged_rhi_runner2.log` — история)."

### R9 — `README.md:1037` claim 9 (`_ship/W18`, `.utoc` 507 016 Б)

**Current text (quoted):**
> "| 9 | **C++ собирается зелёным** | ✅ **ПРАВКА 2026-12-09 (w18, попытка 3): `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` 191 000 064 Б, sha256 `a47b7fe9…e99f`, staged-копия в `_ship/W18` побайтово та же (оба sha256 посчитаны этой сессией)**; кук `_staging/w18_cook_w3.log:122` `cook EXITCODE=0`, `.utoc` 507 016 Б со всеми 4 картами (байт-скан этой сессии — по 1 попаданию на карту)"

**Measured current truth:** `_ship\W21` current: exe 191 028 224 B, sha256
`93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`, pak 12 565 019 B sha256
`17ac4833…7590`, `.utoc` 516 730 B, utoc 8 MetaSound + 46 SFX (`_staging/roadmap/w12/w12_release_receipt.md:53-61,79-85`).
The W18 utoc map scan (4 maps) is not re-verified in W21 by this session — UNVERIFIED here.

**Proposed replacement text (exact):** replace the opening bold portion through "`.utoc` 507 016 Б …" with:
> "| 9 | **C++ собирается зелёным** | ✅ **ПРАВКА 2026-12-16 (W12): `_ship\W21` — действующий архив: `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` 191 028 224 Б, sha256 `93e4cf7a…81fea`, staged-копия в `_ship\W21` побайтово та же; `pakchunk0-Windows.pak` 12 565 019 Б, sha256 `17ac4833…7590`; `.utoc` 516 730 Б; кук `BUILD SUCCESSFUL`, `EXITCODE=0` (`_staging/roadmap/w12/w12_release_receipt.md:39-61,79-85`).** **История (W18):** exe 191 000 064 Б, sha256 `a47b7fe9…e99f`, кук `_staging/w18_cook_w3.log:122`, `.utoc` 507 016 Б со всеми 4 картами (байт-скан 2026-12-09)."

### R10 — `README.md:1250` Shipping exe W18 hash as current

**Current text (quoted):**
> "✅ **ПРАВКА 2026-12-09 (w18, попытка 3): `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` = 191 000 064 Б, 2026-12-09 16:59, sha256 `a47b7fe91d702ae732a78e332784c614756a153b71ddfa5090b51d3d7ba2e99f`; staged-копия в `_ship/W18/Windows/NightWithGrandpa/Binaries/Win64/` — тот же sha256 (оба посчитаны этой сессией).**"

**Measured current truth:** W12 recook superseded W18: Shipping exe 191 028 224 B sha256
`93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`, pak 12 565 019 B sha256
`17ac4833…7590`, launcher 174 080 B `dafbe108…` (`_staging/roadmap/w12/w12_release_receipt.md:53-61`;
`docs/ROADMAP.md:21-23`).

**Proposed replacement text (exact):** prefix the existing paragraph with "**История (W18, 2026-12-09):** "
and insert before it:
> **Действующий архив — `_ship\W21` (W12, 2026-12-10):** `GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256 `17ac4833…7590`; launcher **174 080 Б**, sha256 `dafbe108…3f25` (`_staging/roadmap/w12/w12_release_receipt.md:53-61`). **История (W18, 2026-12-09):** … (существующий текст о 191 000 064 Б и `_ship/W18` без изменений).

### R11 — `README.md:1366-1367` "merged-сюита w18 … 356/355/1 и 363/362/1"

**Current text (quoted):**
> `:1366-1367` "> 3 044 строки, и **она уже собрана и прогнана**: merged-сюита w18 на этом дереве дала 356/355/1 и 363/362/1 (строка «Тесты»), так что «сборка и suite ещё не прогонялись» относится к моменту"

**Measured current truth:** w24 merged gate 405/404/1 and 412/411/1 (`docs/ROADMAP.md:3-15`;
`_staging/roadmap/w24/w24_gate_receipt.md:144-145,161-162`).

**Proposed replacement text (exact):**
> merged-сюита w24 на этом дереве дала 405/404/1 и 412/411/1 (строка «Тесты»; история: w18 356/355/1 и 363/362/1), так что «сборка и suite ещё не прогонялись» относится к моменту

---

## 4. BUILD_REPORT.md

### B1 — `BUILD_REPORT.md:3` top block still w21 "CURRENT"

**Current text (quoted):**
> "> ## SESSION RECORD OF 2026-12-10 (w21 MetaSound wiring wave) — ⛔ **CURRENT: supersedes the w18 block below on status and on every count. The w18 block is kept in full, untouched, as the state it described.**"

**Measured current truth:** `docs/ROADMAP.md:3-20` folds w24 (2026-12-16, commit `9c01e6f`);
BUILD_REPORT has only two `SESSION RECORD OF` headers (`git`-read: `:3` w21 and `:79` w18 — no
w22/w23/w24 block). w24: 405/404/1 and 412/411/1, MISSING 0, roster +1/0, lint PASS 0/77, build
Succeeded (UBA 114.89 s), gate receipt GREEN; sabotage 405/403/2.

**Proposed replacement text (exact):** insert a new block above the w21 block:
```markdown
> ## SESSION RECORD OF 2026-12-16 (w24 wave folded — commit `9c01e6f`) — ⛔ **CURRENT: supersedes the w21 block below on status and on every count. The w21/w18 blocks are kept in full, untouched, as the state they described.**
>
> **Gate (certified, `docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md`):** lint PASS 0/77; Editor build `Result: Succeeded` (UBA 114.89 s); `-nullrhi` **405 / 404 / 1**, RHI **412 / 411 / 1**, both MISSING 0, one by-design red each; roster **+1 / 0** (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, green in both populations, sabotage-proven red at `GNSubtitleTests.cpp:1166`; sabotage arm 405/403/2).
>
> **Delivered:** RU/EN voice-language persistence fix — `SetLanguage` creates `Saved/GNVoice.ini` via `GConfig->SetFile` + `SetString` + `Flush` (`Source/GrandpaNight/GNVoiceSubsystem.cpp:322-359`, +1 test; `_staging/roadmap/w24/w24_voice_persist_receipt.md`); GAP-3 sweep — 200 scripts retargeted to `E:\fortnite\UE_5.9`, 30 kept, 0 unresolved (`_staging/roadmap/w24/w24_gap3_receipt.md`); GAP-19 attempt 11 executed and **NOT certified** — PASS 5 / FAIL 1 / VOID 5 (`_staging/roadmap/w24/w24_gap19_receipt.md`).
>
> **History:** w23 404/403/1 and 411/410/1 (+3 `NightWithGrandpa.Cutscene.PlayAnim*`, `_staging/roadmap/w23/w23_editor_receipt.md`, `w23_handler_receipt.md`); w22 401/400/1 and 408/407/1 (+5); w21 396/395/1 and 403/402/1 (+5 `GrandpaNight.MetaSound.*`).
```

### B2 — `BUILD_REPORT.md:35, 44-48` "Post-review re-gate (CURRENT — 5 tests)" / 396-395-1 / 403-402-1

**Current text (quoted):**
- `:35` "> ### Post-review re-gate (CURRENT — 5 tests)"
- `:44` "> - **Suite `-nullrhi`** **396 / 395 / 1, MISSING 0** — runner `_staging/w21fix2_suite_nullrhi.log:10-13`;"
- `:46` ">   **403 / 402 / 1, MISSING 0** — runner `_staging/w21fix2_suite_rhi.log:10-13`; copy banner"

**Measured current truth:** these are the w21 gate counts of record
(`_staging/roadmap/w21/w21_wave_receipt.md:90-95`), historical; the current tree is w24
405/404/1 and 412/411/1 (`docs/ROADMAP.md:3-15`; commit `9c01e6f`).

**Proposed replacement text (exact):**
- `:35` → "> ### Post-review re-gate (w21 history — 5 tests)"
- `:44-48` unchanged (the counts are right for w21; the heading now marks them history and the new
  top block above carries the current counts). Optionally append to `:44`: "*(w21 gate; current
  counts: 405/404/1 and 412/411/1 — see the 2026-12-16 block above.)*"

### B3 — `BUILD_REPORT.md:79` w18 header pointer to the "w21 block above" as superseding

**Current text (quoted):**
> "> ## SESSION RECORD OF 2026-12-09 (w18 wave · release · merged build+suite; W19 open) — **History: superseded on status and counts by the 2026-12-10 w21 block above.**"

**Measured current truth:** after B1 the chain is w18 → w21 → w24; ROADMAP banner `docs/ROADMAP.md:3-20`
is the current truth. (w21 counts 396/395/1 and 403/402/1; w24 counts 405/404/1 and 412/411/1.)

**Proposed replacement text (exact):**
> "> ## SESSION RECORD OF 2026-12-09 (w18 wave · release · merged build+suite; W19 open) — **History: superseded on status and counts by the 2026-12-16 w24 block above (and `docs/ROADMAP.md:3-20`); the 2026-12-10 w21 block between them is itself history.**"

---

## 5. Checked and NOT stale (so the docs pass does not churn them)

- `AGENTS.md:6` — "The status and plan of record is **`docs/ROADMAP.md`**": correct policy; ROADMAP
  itself is the truth source (only its content moved to w24).
- `AGENTS.md:16-18` — W12 / `Config/DefaultGame.ini:209` / `_ship\W21` current release archive /
  "Still owed: no human listen": all confirmed by `_staging/roadmap/w12/w12_release_receipt.md`
  and `docs/ROADMAP.md:21-23`; no human listen not closed by any w20–w24 receipt.
- `AGENTS.md:20-31` — w18 block 356/355/1 + 363/362/1: correct *history*; A1's replacement says
  so explicitly.
- `BUILD_REPORT.md:1` — "UE **5.8.3** historical · **5.9** at HEAD since `ce1fa9e`": correct.
- `README.md:10-13` — Engine 5.9 (`NightWithGrandpa.uproject:3`, `Build.version` CL 60738873):
  correct.
- `README.md:11` (AGENTS header `:18`) — "no human listen" still owed: confirmed, no receipt in
  w20–w24 closes it.
- `BUILD_REPORT.md:8-33` — "The w21 gate (pre-review — 4 tests)" with 395/394/1 and 402/401/1:
  already labelled pre-review history in its own heading; leave untouched.

---

## 6. Counts and receipt pointers used by this plan (all read this session)

| Source | What it establishes |
|---|---|
| `docs/ROADMAP.md:3-20` | Current truth: w24 folded 2026-12-16 — 405/404/1 and 412/411/1, MISSING 0, roster +1/0 (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage red at `GNSubtitleTests.cpp:1166`), lint PASS 0/77, build `Result: Succeeded` (UBA 114.89 s); history w23 404/403/1 & 411/410/1, w22 401/400/1 & 408/407/1, w21 396/395/1 & 403/402/1, w18 356/355/1 & 363/362/1; `_ship\W21` current archive; GAP-3 200 retargeted / 30 kept; GAP-19 PASS 5 / FAIL 1 / VOID 5 |
| `_staging/roadmap/w24/w24_gate_receipt.md:7, 70-72, 144-145, 161-162, 180-181` | Gate GREEN — lint 0/77, build Succeeded, 405/404/1 & 412/411/1 MISSING 0, sabotage 405/403/2 |
| `_staging/roadmap/w24/w24_voice_persist_receipt.md:113-124` | Expected +1 test (405/412 before the gate ran); sabotage recipe; fix at `GNVoiceSubsystem.cpp:310-359` |
| `_staging/roadmap/w23/w23_editor_receipt.md:16-25, 76` | 4 PASS / 1 FAIL; CS_03_Dawn keys 7→8; tower z=1050 `2/441` band 690–1150, ground 441/441; RU/EN persistence FAIL (fixed w24) |
| `_staging/roadmap/w23/w23_handler_receipt.md:4-5` | `PlayAnim` fourth cutscene action committed in `2340989` |
| `_staging/roadmap/w23/w23merged_suite_nullrhi_runner.log:28-31`, `..._rhi_runner.log:43-46` | w23 404/403/1 and 411/410/1, MISSING 0 |
| `_staging/roadmap/w22/w22_status_audit.md:45` | AAA 0 of 27 (not 1); `MSM_DefaultLit` and `BLEND_Opaque` premise corrections |
| `_staging/roadmap/w19_cs03_eyes_receipt.md:14` | `EYES_COUNT VERDICT: PASS eyes_clearly=43 eyes_incl_slivers=43 N_unique=44 bar=17/20 validity=OK` |
| `_staging/roadmap/w12/w12_release_receipt.md:23, 39-41, 53-61, 79-85, 96-99, 130-185` | W12: `Config/DefaultGame.ini:209`; cook `BUILD SUCCESSFUL`/`EXITCODE=0`; `_ship\W21` hashes/sizes; utoc 8 MetaSound + 46 SFX (W18 0/0), +7 616 146 B; packaged branch A/B proofs |
| `git log -1 --format='%h %ci %s'` / `git log -1 -- docs/ROADMAP.md` | HEAD `9c01e6f`, `2026-12-17 00:35:03 +0500`, "w24 merged gate: build Succeeded, lint PASS 0/77, suites 405/404/1 and 412/411/1 (MISSING 0)" |
