# W25-L5 — docs stale-claims application receipt

**Lane:** W25-L5 (docs stale-claim apply, write lane).
**Date:** 2026-12-17 · branch `main` · HEAD `d7c8b3b` ("w24 audit follow-up: 16-lane audit wave delivered; GAP-19 attempt-11 forensics + driver patch").
**Plan source:** `_staging/roadmap/w24/audits/docs_stale_claims_plan.md` (485 lines, lane L13, measured 2026-12-17 at HEAD `9c01e6f`).
**Files edited (owned):** `AGENTS.md`, `README.md`, `BUILD_REPORT.md`.
**Files not touched:** `docs/ROADMAP.md`, `docs/topic/*`, `_staging/roadmap/INDEX.md`, any `Source/` file.
**No commit / push / build / editor launch** performed by this lane.

## Truth check against the folded w24 ROADMAP state

Re-read `docs/ROADMAP.md:3-23` this session. It confirms the required current numbers used throughout the replacements:

- `-nullrhi` **405 / 404 / 1**, RHI **412 / 411 / 1**, both MISSING 0, one by-design red each;
- roster **+1 added / 0 removed** (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, sabotage-proven red at `GNSubtitleTests.cpp:1166`);
- lint **PASS 0/77**; build `Result: Succeeded` (UBA 114.89 s);
- current release archive **`_ship\W21`** (W12, 2026-12-10), Shipping exe **191 028 224 B**, sha256 `93e4cf7a…81fea`, launcher 174 080 B `dafbe108…3f25`, pak 12 565 019 B `17ac4833…7590`, utoc 8 MetaSound + 46 SFX.

No replacement value in the plan contradicted this state; no older value had to be substituted. Note: HEAD moved from the plan's measurement commit `9c01e6f` to `d7c8b3b` (the w24 audit follow-up commit, which does not change the folded w24 numbers). The replacement wording retains `9c01e6f` as the w24 merged-gate commit, as the plan specifies.

## Applied rows (21 / 21)

Line numbers are post-edit line numbers in the working tree.

| ID | Status | File | Lines (post-edit) | Note |
|---|---|---|---|---|
| A1 | APPLIED | `AGENTS.md` | 5–28 | Replaced the w21 status block with the w24 merged-gate block + folded-tree history. Deviation from the literal plan block: kept the checked-not-stale sentence "⛔ Still owed: no human listen." (plan §5 lists it as not stale; no w20–w24 receipt closes it). |
| A2 | APPLIED | `AGENTS.md` | 207 | Replaced the RULED-BUT-NOT-BUILT sentence inside the w17 paragraph with the plan's history sentence; paragraph kept as history. |
| A3 | APPLIED | `AGENTS.md` | 941 | AAA art detail row replaced verbatim with the 0/27 + premise-correction row. |
| A4 | APPLIED | `AGENTS.md` | 952 | Replaced the tower z=1050 `on_mesh=0` sentence inside the Navmesh row with the w23 `z=1050: 2/441`, band 690–1150, ground 441/441 sentence. |
| A5 | APPLIED | `AGENTS.md` | 956 | Replaced the opening bold sentence of the Tests row with the w24 CURRENT sentence + history list; rest of row kept as history. |
| A6 | APPLIED | `AGENTS.md` | 946 | MetaSounds row: prefixed the `396/395/1` & `403/402/1` gate span with the w21-fold history framing pointing at w24 405/404/1 and 412/411/1. |
| A7 | APPLIED | `AGENTS.md` | 950 | Cutscenes/chases row: replaced the "eyes count still owed" tail and the "FRAMING QUALITY open" sentence with the w19 43/43/44 + w23 head-turn (keys 7→8, `2340989`) wording. |
| R1 | APPLIED | `README.md` | 3–9 | ПРОХОД ПРАВДЫ header block replaced with the 2026-12-16 / w24 / `9c01e6f` block. |
| R2 | APPLIED | `README.md` | 15–22 | Suite bullet replaced. Plan quoted only its first two lines; the whole 6-line bullet was replaced so no dangling w18 log/VERDICT text remained. |
| R3 | APPLIED | `README.md` | 23–32 | Shipping-artifact bullet replaced with `_ship\W21` (exe 191 028 224 B, sha `93e4cf7a…`), W18 kept as one-line history. |
| R4 | APPLIED | `README.md` | 33, 46 | Prefixed the `_ship/W18` packaged-night bullet with "История (архив `_ship/W18`, 2026-12-09):"; appended the new "Текущий архив `_ship\W21`" bullet (packaged branch A/B proof; full packaged night over W21 `UNVERIFIED`). |
| R5 | APPLIED | `README.md` | 456 | Replaced the opening Бинарники span through "(оба sha256 посчитаны в этой сессии, совпали)." with the `_ship\W21` current text + "История:" line. The W18 tail from "Кук — попытка 3" onward was left untouched as historical detail (plan's stated scope was the opening sentence through "равен собранному"). |
| R6 | APPLIED | `README.md` | 471 | PIE row: `merged w18 дал 356/355/1 и 363/362/1` clause replaced with `merged w24 дал 405/404/1 и 412/411/1 (… история: w18 356/355/1 и 363/362/1)`. |
| R7 | APPLIED | `README.md` | 472 | Сборка row: W18 opening sentence (through the launcher sha) replaced with the `_ship\W21` W12 text + history sentence; W18 tail left untouched per plan scope. |
| R8 | APPLIED | `README.md` | 473 | Тесты row: opening "NEWEST MEASURED" sentence and red-pointer sentence replaced with w24 merged gate certified text + history list. |
| R9 | APPLIED | `README.md` | 1043 | Claim 9 opening bold span (through `.utoc` 507 016 Б … карту);) replaced with `_ship\W21` current text + "История (W18)" note; the rest after "смок" untouched. |
| R10 | APPLIED | `README.md` | 1256 | Inserted the current `_ship\W21` paragraph before the existing 191 000 064 B / `_ship/W18` paragraph and prefixed it "**История (W18, 2026-12-09):**". |
| R11 | APPLIED | `README.md` | 1372–1373 | Replaced `merged-сюита w18 … 356/355/1 и 363/362/1` with `merged-сюита w24 … 405/404/1 и 412/411/1 (… история: w18 356/355/1 и 363/362/1)`. |
| B1 | APPLIED | `BUILD_REPORT.md` | 3–10 | Inserted the new 2026-12-16 w24 "SESSION RECORD … CURRENT" block above the w21 block. The w21 block is left in full, untouched (its own "CURRENT" header is superseded by the new block, per plan). |
| B2 | APPLIED | `BUILD_REPORT.md` | 43, 52 | Heading changed to "Post-review re-gate (w21 history — 5 tests)"; optional note appended to the `-nullrhi` 396/395/1 line ("w21 gate; current counts: 405/404/1 and 412/411/1 — see the 2026-12-16 block above"). RHI line 403/402/1 left unchanged under the history heading. |
| B3 | APPLIED | `BUILD_REPORT.md` | 87 | w18 header supersede pointer redirected to the 2026-12-16 w24 block (and `docs/ROADMAP.md:3-20`), noting the intervening w21 block is itself history. |

**Status summary:** APPLIED **21**, DEVIATION **0**, NOT FOUND **0**. The A1/R2/R5/R7 note-only adaptations are recorded above; no plan wording was contradicted.

### Checked-and-NOT-stale items left untouched

- `AGENTS.md` w18 block (`356/355/1` and `363/362/1`) — kept as history; A1 now says so explicitly.
- `AGENTS.md` W12 / `Config/DefaultGame.ini:209` / `_ship\W21` / "no human listen" — preserved (sentence retained in A1).
- `README.md:10-14` engine 5.9 lines — untouched.
- `BUILD_REPORT.md:1` UE 5.8.3 historical / 5.9 at HEAD — untouched.
- `BUILD_REPORT.md` "The w21 gate (pre-review — 4 tests)" block (395/394/1, 402/401/1) — untouched.

## Final stale-wording grep (after edits)

Commands: `grep -c -F` / `grep -n -o -E` on the three owned files. `_ship/W18` counts include the backslash form separately.

| Pattern | AGENTS.md | README.md | BUILD_REPORT.md | Classification of remaining hits |
|---|---|---|---|---|
| `_ship/W18` (forward slash) | 0 | 5 | 1 | All history or negation: README lines 23 ("не `_ship/W18`"), 32 ("История"), 33 ("История (архив …)"), 456 (negation + "История:" + W18 packaged-night tail), 1256 ("История (W18)"). BUILD_REPORT line 137 is inside the w18 block, now headed History by B3. |
| `_ship\W18` (backslash) | 3 | 0 | 6 | AGENTS lines 96, 233, 235 (inside W12/W18 history blocks). BUILD_REPORT lines 94, 97, 101, 144, 246, 2892 (inside the w18 history block / dated 2026-12-09 history table). |
| `356/355/1` | 4 | 5 | 1 | AGENTS lines 41, 214, 230, 956; README lines 22, 111, 471, 473, 1373; BUILD_REPORT line 2892 (dated 2026-12-09 table). Every occurrence is history-labelled or dated past-receipt text; none is presented as current. Spaced form `356 / 355 / 1` appears once in AGENTS (line 23, folded-tree history) only. |
| `363/362/1` | 4 | 5 | 1 | Same history lines as above (AGENTS 42, 214, 230, 956; README 22, 111, 471, 473, 1373; BUILD_REPORT 2892). Spaced form once in AGENTS (line 24 history). |
| `396/395/1` | 2 | 2 | 2 | AGENTS lines 946 (now "Gate at the w21 fold (history; …)") and 956 (history list); README lines 21 and 473 (history lists); BUILD_REPORT lines 9 (w24 history list) and 61 (w21 history sabotage line). Spaced form `396 / 395 / 1` once in BUILD_REPORT line 52, annotated with current w24 counts. |
| `403/402/1` | 2 | 2 | 1 | AGENTS lines 946 and 956; README lines 21 and 473; BUILD_REPORT line 9. Spaced form `403 / 402 / 1` once in BUILD_REPORT line 54, under the "w21 history" heading. |

No occurrence of these patterns remains as unlabelled "current" wording in the three owned files.

## Diff summary

`git diff --stat` at receipt time: `AGENTS.md` 28 insertions / 21 deletions · `README.md` 33 / 27 · `BUILD_REPORT.md` 11 / 3 (72 insertions, 51 deletions total). No other tracked file modified by this lane.
