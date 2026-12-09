# W19 — DOCS lane: `docs/topic/licensing-and-provenance.md` truth pass

**Date:** 2026-12-09 · **Lane:** docs-topic-licensing · **Writes:** this receipt +
`docs/topic/licensing-and-provenance.md`. No `Source/`, `Config/`, `Content/`, editor, UBT, MCP or
git operation. Every number below comes from a command run or a file read in this session.

---

## 0. Verdict

The topic doc now states the measured 2026-12-09 tree. The two substantive stale blocks were the
**VoxCPM2 voice licence** (still written as "unread" though `AUDIO_SOURCES.md` and `README.md` had
read it as Apache-2.0) and the **Content `.uasset` count** (672 → **684**). Everything else was
re-verified against its receipt; the Sangam exclusion and the purchases-forbidden rule were left
**verbatim** as instructed.

---

## 1. Corrections — claim → old → new → evidence

| # | Claim | Old text | New text | Evidence read this session |
|---|---|---|---|---|
| 1 | `antag.png` provenance | §1 row: "UNRESOLVED"; §4 analysis written under the photograph premise | §1 row: **AI-generated, CLOSED 2026-12-08 by owner ruling #4; ships as-is; no consent/ownership question remains**; §4 heading now "CLOSED … analysis below is kept as history", with the old text preserved as a retraction. The §4 loose end (v45 textures vs v44 `.blend`) is relabelled "a separate loose end (not a rights question)" | `_staging/roadmap/owner_rulings_2026-12-08.md:12` — row **#4 P1-6 antag.png**: *"Created / AI-generated. The face image is a generated asset, not a photo of a real person."* / Consequence: *"face ships as-is; no consent/ownership question remains."* Also `README.md:433` (the 2026-12-08 amendment). |
| 2 | Distribution decision | "Stated by the owner, 2026-09-28" with no in-repo source | Added the source: `README.md:433` and `:1942` (*"Личный проект для друзей, не коммерческий релиз"*, LO, 2026-09-28) and `Research/DOCS_TRUTH_AUDIT.md:30`; noted that `_staging/roadmap/owner_rulings_2026-12-08.md` has **no distribution row** (rulings #1-10 read) | `README.md:428-440` and `:1938-1948` read; `DOCS_TRUTH_AUDIT.md:30` grepped; owner-rulings file read in full (10 rows). |
| 3 | Content inventory | **672** `.uasset` (2026-12-08 15:14: Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GrandpaNight 7 incl. Cutscenes 3 · GN_Debug 6 · TempW35* 11) | **684** (2026-12-09): Art **482** · Audio **85** · `Audio_Lossy` **64** · `GN_Character` **29** · `GrandpaNight` **7** (Cutscenes 3 + PhysicalMaterials 4) · `GN_Debug` **6** · `TempW35*` **11**. The +12: 3 carousel SFX, 4 new MetaSounds, 3 lossy carousel twins, 2 `GN_Character` assets | `find Content -name '*.uasset' -type f \| wc -l` = **684**; per-subdir count table; `git ls-files Content \| grep -c '\.uasset$'` = **684** and `git status --porcelain Content` empty (tracked). Delta: `find Content/Audio/MetaSound -newermt 2026-12-09` = the 4 `MS_GN_Stinger_{Approach,Death,Jumpscare,Whisper}` (mtime 14:55; w18 E5 receipt `_staging/roadmap/w18/w18_wave_receipt.md:508-545`, JSON `w18_e5_metasound.json` lists them built); `Content/Audio/SFX` now holds `Carousel_Running` / `Carousel_SpinUp` / `Carousel_Stop` (52 SFX); `Content/Audio_Lossy` = 64 (3 carousel twins); `GN_TurnHeadBack.uasset` + `GN_Grandpa_v43_PhysicsAsset.uasset` (mtime 2026-12-09). |
| 4 | Third-party-string sweep | "A binary sweep `rg -a` … for `Quixel\|Megascans` and all 17 third-party seller names returns **0 matches**" | "**0 files** for every name of four or more characters; the sole hit is the 3-letter `EFX`, **33 byte sequences in 28 texture/mesh payloads**, proven chance (high-entropy neighbours; the UE FString-framed check `\x03\x00\x00\x00EFX\x00` = **0 files**)." Verdict unchanged: 0 Fab / 0 third-party / 0 attribution / 0 DO-NOT-SHIP | `grep -rlaE '<17 sellers>\|Quixel\|Megascans' Content --include='*.uasset'` → 28 files, and `grep -raoE` → **all 33 hits are `EFX`**. Byte dumps around two occurrences (`T_Asphalt002_Rough.uasset` offset 932 867; `PH_dead_tree_trunk.uasset` offset 7 368 963) show high-entropy binary neighbours (`…24 79 45 46 58 92 a7 d9…`), not an FString. `python -I` byte-pattern scan for `03 00 00 00 45 46 58 00` = **0 files**. Positive controls: `GN_Grandpa` = 16 files; `SM_ParkTree` = 9 files. |
| 5 | VoxCPM2 voice licence | "⛔ UNVERIFIED — … the real VoxCPM2 licence is unread"; §0 said the file does not clear the voice pack | **VoxCPM2 / Apache-2.0**, primary source the HF model card; revision pinned `32279effe8c19989596f05d353d1447f51d9e915`, `model.safetensors` SHA256 `f7f964cf…`; **43 VoxCPM2 + 1 procedural**, **0/44** live files match the archived XTTS baseline; residual = the **voice identity** cloned from Silero (**CC BY-NC-SA 4.0**), recorded `YES*` | `AUDIO_SOURCES.md`: lines 17-46 (2026-09-30 correction: "VoxCPM2 output under **Apache-2.0**. There is no Coqui model and no CPML anywhere on the playback path"; 43 VoxCPM2 + 1 procedural; 0/44 vs the archive), lines 105-115 (licence-bases table: HF card `license: apache-2.0`, closing line "free for commercial use", revision pinned), lines 120-143 (summary + headline). `README.md:1942-1946` §7.0: *"VoxCPM2, Apache-2.0 — коммерчески чист. XTTS-v2 (CPML, non-commercial) **архивирован**, не используется."* Archive measured: `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` = **44 files**; live `Audio/Voice/` = **44 WAVs**. The retraction of the CPML citation is kept as history. |
| 6 | AUDIO_SOURCES summary | "44 YES / 4 NO / 3 REPLACE / 0 unclassified" | "51 sources: **44 YES\***; **7 NO** (4 Sangam + 3 untagged rain beds; all 3 rain beds replacement-selected, pending owner approval); 0 unclassified" | `AUDIO_SOURCES.md` Summary table read at lines 115-130: 51 inventoried · 44 YES\* · 7 NO · 0 open REPLACE · 3 REPLACEMENT SELECTED · 0 unclassified. |
| 7 | AUDIO_SOURCES file facts | "54 324 B, created 2026-09-25 21:43" | "**155 897 B**, mtime 2026-12-09 00:56; first committed 2026-09-28 `2857d31` — the 54 324 B / 2026-09-25 line was the early skeleton" | `stat -c '%s %w %y' AUDIO_SOURCES.md` → 155 897 B, birth/mtime 2026-12-09 00:56; `git log --reverse --format='%ad %h' --date=short -- AUDIO_SOURCES.md` → `2026-09-28 2857d31` first commit; `git status --porcelain` empty (clean at HEAD). |
| 8 | Mastered audio tree | Not stated | Added: **`Audio/Mastered_dcfix` ships**; **`Mastered_714` is NOT shipped** — **155/155 files mono**, mono-folds all 12 stereo music cues | `_staging/W6_RECEIPT.md:28-30`: *"`Mastered_714` is **155/155 files MONO**. The music sources are natively stereo, so 714 **mono-folds all 12 music cues**. dcfix keeps all 12 stereo."* Choice of tree stated at `:17`. |
| 9 | SFX inventory | "49 synthesised SFX" | "**52 synthesised SFX**" — 49 from `_staging/audio/gen_audio.py` + 3 carousel from `.tools/audio/sfx2_gen.py`; noted `AUDIO_SOURCES.md:357-359` still reads `CANDIDATE — not imported, not approved` although w18 E8 imported them on 2026-12-09 | `Content/Audio/SFX` = **52** `.uasset` (list read; includes the 3 `Carousel_*`); `_staging/audio/gen_audio.py:1495-1503` genuinely synthesises `Rain_Bed_Medium/Heavy`, `Wind_Bed_Low/Gusty` (so the beds are not derivatives of the untagged FLACs); `AUDIO_SOURCES.md:357-359` rows read; `docs/ROADMAP.md:403` P1-12 records `INGEST accepted=64 refused=0 postcheck=6/6` and `carousel_found=3/3`; `_staging/roadmap/w18/w18_plan.md:320-337` shows E8I/E8V PASS lines. |
| 10 | Music licence | "ACE-Step 1.5 (MIT)" | Verified MIT with pins: code commit `ca1e85f…`, HF weights `cardData.license = mit` | `Research/music_generation_2026-09-28.md:32-33` (ACE-Step 1.5 code commit `ca1e85fe9430179831e6bc6be790c332190a3866`, LICENSE "MIT License / Copyright (c) 2026 ACEStep"; weights `cardData.license = mit`, ungated) and `:273-276` (licence ledger). `Content/Audio/Music` = **12** `.uasset`. |
| 11 | Rain/puddle FLAC status | "REPLACE" | "**REPLACEMENT SELECTED, pending owner approval** — nothing under `Audio/` has moved or been re-rendered, so the project file is still the untagged one" | `AUDIO_SOURCES.md` summary (0 open REPLACE; 3 REPLACEMENT SELECTED) and rows at lines 235-265 (each: *"candidate downloaded to `_staging/audio_replacements`; swap … await owner approval; not yet in the project"*). |
| 12 | Megascans / third-party rows | 672 in the "0 shipped" sentence | 684; the licence verdicts re-verified against the w17 receipt (Fab Standard License summary; full binding text not served → UNVERIFIED; legacy Epic Content License plan-dependent; 3 of 17 sellers re-read Standard License, 13 unread; Stone Material CC BY 4.0, not shipped) | `_staging/roadmap/w17_licences_receipt.md` §1.1 verbatim summary (lines 30-53), §1.3 full-text gap (lines 64-66), §2.3 legacy/plan table (lines 103-125), §3.2 per-seller table (lines 157-176), §4 ambientCG verbatim (lines 190-201), §5 Poly Haven verbatim (lines 205-217). |
| 13 | §2 heading count | "eight" host verdicts | "**eleven**" — the table really has 11 rows (ambientCG, Poly Haven, Zenodo, Sketchfab, Open Heritage 3D, CyArk, Internet Archive, Megascans, Quaternius, ShareTextures, NASA 3D) | The §2 table read in full this session; 11 rows counted. |
| 14 | Megascans research file facts | "75 138 B, 528 lines, 239 … table rows" | "**85 336 B, 628 lines, 281 table rows**; the old figures were the pre-addendum snapshot." §11.1's *"No asset is license-cleared yet."* is annotated **WRONG** by the file's own addendum at `:541` | `wc -lc Research/megascans_asset_list.md` → 628 lines / 85 336 B; `grep -c '^\|'` → 281; `grep -n "No asset is license-cleared yet"` → `:501`; `:541` reads *"§11 item 1 … is now WRONG"*. |
| 15 | Birch / Sketchfab login | §5: "plus 5 CC BY birches (when an account exists)"; §6: "One free account would unblock the birches" | §5: **"There is no birch anywhere"** — no asset under `Content/`, `anything_named_birch: []`; the park's trees are Poly Haven + ambientCG; the Sketchfab `HTTP 401` question is **moot**. §6 rule kept, with the MOOT note (rule stands for any future login need) | `find Content -iname '*birch*'` = **0**; `grep -o 'anything_named_birch[^,}]*' _staging/park_census.json` → `"anything_named_birch": []`; `AGENTS.md:617-619` and `README.md:30` record the same measurement (2026-10-01). Tree assets exist: `Content/Art/Park/SM_ParkTree_Decid.uasset`, `SM_ParkTree_Broad.uasset`, `SM_ParkFir.uasset`. |
| 16 | w17 materials ingest | Not stated | Added: the 2026-12-08 ingest introduced **no new licence** — it repointed **47/47 meshes** (69 actor-slots) at existing project materials, `slots on a /Engine/ material : 0`, and names no new external source; the only third-party assets it names are Poly Haven kit-prop meshes already covered | `_staging/roadmap/w17_materials_receipt.md` §4 (lines 72-86, incl. `:78` `stage 5: 47/47 meshes repointed, 0 left unfilled`, `:77` `slots on a /Engine/ material : 0 (none)`) and §5 (lines 88-119, incl. `:113` `affected_engine=6` on *"Poly Haven meshes not in the ingest inventory"*). |
| 17 | Shipped-tree verdict | "own/generated work (49 SFX, 12 MIT music cues, … VoxCPM2 voice pending its own row)" | "own/generated work (52 SFX, 12 MIT music cues, Blender-authored meshes, **VoxCPM2 voice under Apache-2.0**)" | Same evidence as #5, #9, #10. |

---

## 2. Kept verbatim (as instructed)

- **The Sangam exclusion** — §0 table row ("The 4 `Sangam` tracks"), §1 row ("`Sangam — Swallowed
  Into The Abyss` (4 tracks)"), and the verbatim tag paragraph were **not edited**. Verification
  only: `git ls-files Audio/QUARANTINE_NONSHIPPABLE` returns **0** and `git check-ignore -v` names
  `.gitignore:93 Audio/QUARANTINE_NONSHIPPABLE/`, so the "must not be in the git repo" clause holds.
- **Purchases are forbidden** — §6 first bullet unchanged.
- **The font paragraph** — §5 "PT Sans and Playfair Display are OFL; Golos Text declares none"
  unchanged. ⚠ The brief's phrase "Sangam font exclusion" does not match anything on disk: there is
  **no font named Sangam** in the repo. The only Sangam exclusion is the 4 commercial tracks, kept
  verbatim; the font paragraph was also left untouched.

---

## 3. UNVERIFIED / not re-fetched this pass

1. **The §2 host verdicts are web readings**, dated 2026-09-25 / 2026-12-08; no fetch was made this
   session (docs lane, no MCP). The Fab/Megascans/third-party/ambientCG/Poly Haven portions were
   re-verified against `w17_licences_receipt.md`; Zenodo/Sketchfab/OH3D/CyArk/Internet
   Archive/Quaternius/ShareTextures/NASA rows keep their primary-source readings as written.
2. **§2.1 "Checked against eight hosts"** — a web-research claim, left untouched.
3. **`antag.png` "11 derivatives in `Art/WIP/`"** — not re-counted this session; the ruling makes it
   moot for rights.
4. **The 4 REAPER masters** — `Audio/Rendered/` exists (21 files at depth 1), but the four specific
   master files were not enumerated.
5. **The carousel ledger status** — `AUDIO_SOURCES.md:357-359` remains `CANDIDATE`; flipping it to
   `YES` is the owner's listening decision (the w18 plan says so at `:336-337`), not a docs edit.

---

## 4. Files read this session (evidence base)

- `docs/topic/licensing-and-provenance.md` (target, full)
- `_staging/roadmap/owner_rulings_2026-12-08.md` (full)
- `README.md:428-440`, `:1938-1948`
- `Research/DOCS_TRUTH_AUDIT.md:30` (grep)
- `docs/ROADMAP.md:386-404` (P1 table incl. P1-12 carousel)
- `AUDIO_SOURCES.md` lines 1-160, 180-205, 235-265 (headers, correction, summary, licence bases)
- `_staging/W6_RECEIPT.md:1-70`
- `_staging/roadmap/w17_licences_receipt.md:1-120`, `:140-219`
- `_staging/roadmap/w17_materials_receipt.md:1-140`
- `Research/music_generation_2026-09-28.md` (MIT ledger lines 32-36, 273-276)
- `Research/megascans_asset_list.md` (metadata + lines 501/541)
- `_staging/roadmap/w18/w18_wave_receipt.md:508-545` (E5 MetaSounds) + `w18_e5_metasound.json`
- `_staging/roadmap/w18/w18_plan.md:320-337` (E8 carousel ingest)
- `AGENTS.md:617-619` (birch moot)
- Commands: `find Content …`, `git ls-files`, `git status`, `git log`, `grep -rlaE`
  (17 seller names + Quixel/Megascans), `grep -raoE`, byte dumps with `dd`/`od`, `python -I`
  FString-framed scan, `stat`, `wc`, `grep -c`.

**Not modified:** `Source/`, `Config/`, `Content/`, `AUDIO_SOURCES.md`, `README.md`, `ROADMAP.md`,
`AGENTS.md`, any git state.
