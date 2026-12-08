# W17 — GDD amendment receipt (rulings #6 and #2)

**Date:** 2026-12-08 · **Lane:** GDD amendments · **Authority:** `_staging/roadmap/owner_rulings_2026-12-08.md`
rulings **#6** (G-1, death presentation) and **#2** (P1-3, CS_FINALE headwear).
**Files touched:** `GDD.md`, `Research/CUTSCENE_SPECS.md`, `Research/CAP_HOOD_RULING.md`,
`_staging/roadmap/p1_3_cap_ruling_brief.md`, `docs/topic/horror-mechanics.md`. No `Source/`,
`Config/`, `Content/` or any other file. No git ops.

Every quote below was produced by an edit on the file in this session; the "was" halves were
re-read from disk immediately before the edit (GDD line numbers re-measured this session; the
numbers in `owner_rulings` / the brief were re-read, not inherited).

---

## 1. Ruling #6 — G-1 death presentation (`GDD.md:95`)

Shipped presentation, verified from source this session:

| Step | Evidence |
|---|---|
| Jumpscare (face, white-noise stinger, red screen) | `GrandpaNightGameMode.cpp:1833` `TickJumpscare`, `:1851` `CommitDeath("jumpscare_handoff")`; `GNAudioPlayMap.cpp:287-288` `Stinger_Jumpscare` |
| Red → black fade (1.2 s, per `ui_spec_2026-09-27.md` §3.5) | `GrandpaNightGameMode.cpp:1980` `PlayDeathFadeToBlack()` (comment `:1975-1977`) |
| Silence | `GNAudioPlayMap.cpp:279-280` `DeathSilence` plays NO SFX, NO MUSIC, NO VOICE, on purpose |
| Result page «Вас поймали» / «Дед догнал вас.», one row «Return to Menu» | `GrandpaNightGameMode.cpp:3098-3100` `OpenNightResult(Caught)`; `GNMenuWidget.cpp:740-743` title, `:3292-3295` line, `:2741` `AddRow(EGNMenuAction::ReturnToMenu)` |

**Old (`GDD.md:95`, verbatim):**

> **Смерть:** джампскейр — лицо Деда с antag.png враскачку, белый шум, красный экран, «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — нет. Просто тишина и «дождь продолжается» на чёрном.

**New (`GDD.md:95`, verbatim):**

> **Смерть:** джампскейр — лицо Деда с antag.png враскачку, белый шум, красный экран, «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — нет. Просто тишина: красное уходит в чёрное, и на чёрном — тихое «Вас поймали. Дед догнал вас.», отсюда игрок сам возвращается в меню.

Minimal edit: the jumpscare half is untouched; only the contradicted second sentence was replaced,
keeping «Просто тишина» because the shipped fail state IS silence.

⚠ **Cross-lane residual (not my file):** `Source/GrandpaNight/GNAudioPlayMap.cpp:276` quotes the
OLD sentence in full as the `DeathSilence` row's justification. The amended sentence still says
«Просто тишина», so the row's contract remains true, but its quoted text is now stale. A
Source-owning lane should re-quote `GDD.md:95`; I did not touch `Source/`.

---

## 2. Ruling #2 — P1-3 headwear: HOOD (`GDD.md:79`, `:208`, `:227`)

Ruling: the existing hood pushed back by a one-clip head-tilt animation; one PIE render gate at
the CS_FINALE station; **LIGHT is the recorded fallback**. Three GDD beats amended to
«откидывает капюшон» — the prior analysis documents' own proposed wording
(`CAP_HOOD_RULING.md` §4.1). §8's hood description (`GDD.md:197`) and §3's «Не сохранилось …
кепка» (`GDD.md:111`) were **not touched**, per the brief.

### `GDD.md:79` (§1, Фаза 3)

- **Was:** «Дед останавливается на пороге, **снимает кепку**, и на секунду это снова просто старик, который шёл проверять карусели.»
- **Now:** «Дед останавливается на пороге, **откидывает капюшон**, и на секунду это снова просто старик, который шёл проверять карусели.»

### `GDD.md:208` (§10, Фаза 4)

- **Was:** «Финал: 6:00, Дед **снимает кепку** у подъезда (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.»
- **Now:** «Финал: 6:00, Дед **откидывает капюшон** у подъезда (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.»

### `GDD.md:227` (§11, CS_FINALE)

- **Was:** «**CS_FINALE (~90с)**: дождь стихает → Дед у подъезда **снимает кепку** → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.»
- **Now:** «**CS_FINALE (~90с)**: дождь стихает → Дед у подъезда **откидывает капюшон** → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.»

Scene meaning preserved: the gesture still turns the endoskeleton into «просто старик» for a
second; what changes is the object, because §8 deleted the cap and made the hood the only garment.

---

## 3. `Research/CUTSCENE_SPECS.md` — shot 3's blocker closed

All pointers re-read this session; the doc's own `GDD.md:158-162` header was pre-rewrite and is
now `GDD.md:225-227`.

| Where | Change |
|---|---|
| Header `:15` | pointer `GDD.md:158-162` → **`GDD.md:225-227`** (measured) |
| Companion line `:5` | `CAP_HOOD_RULING.md (the finale blocker)` → `(headwear — RULED 2026-12-08: HOOD, see §7.1)` |
| §0 quote block `:19` / `:24` | CS_FINALE quote + EN gloss updated to «откидывает капюшон» / "pushes the hood back" |
| **§7.1** `:326` | heading `⚠ Shot 3 is BLOCKED` → **`✅ Shot 3's blocker is CLOSED — RULED 2026-12-08: HOOD`**; body states the beat (head tipped back; hood crown 100 % `head`-weighted above z 170 cm rotates with it; clavicle collar stays; brow exposed), the one PIE render gate, and LIGHT as the recorded fallback |
| Shot 3 row `:338` | screen cell → `THE HEADWEAR BEAT — RULED HOOD (2026-12-08): he tips his head back and the hood falls back off the brow`; note now quotes the amended GDD §11 and the §1 line at its measured pointer `GDD.md:79` (was `:29`) |
| §7.3 dep #2 `:352` | `❌ BLOCKING shot 3 only` → **`✅ CLOSED 2026-12-08: HOOD`** |
| §7.3 dep #13 `:363` | hood-off mechanism → **moot** under HOOD |
| §7.4 `:371` | quote of §1 updated to «откидывает капюшон» at `GDD.md:79` |
| §9 coverage row `:432` | CS_FINALE "blocked on" now names the level and dawn track, **headwear ✅ ruled** |
| §10 UNVERIFIED #4 `:446` | `Unresolved` → **`RESOLVED 2026-12-08: HOOD`**; keeps the honest residual: the *visual direction* (brim lifts vs. shell shears) is still `UNVERIFIED` and is what the one render gate measures |

## 4. RULED marks added

- `Research/CAP_HOOD_RULING.md` — `⚖ RULED 2026-12-08: HOOD` block inserted directly under the
  title: ruling quoted, GDD lines amended, prior pointers noted as pre-rewrite, and §4.2's weight
  gate noted as now measured (crown 100 % `head` above z 170 cm) — the open question is the render.
- `_staging/roadmap/p1_3_cap_ruling_brief.md` — same dated `⚖ RULED 2026-12-08: HOOD` block under
  the header, with the applied-file list and a pointer to this receipt.

## 5. `docs/topic/horror-mechanics.md` — CS_FINALE row updated, CS_MIDPOINT mis-attribution fixed

- **CS_FINALE row:** description now "pushes the hood back"; state cell carries the ruling
  (`✅ headwear RULED 2026-12-08: HOOD` — one-clip head-tilt, one PIE render gate, LIGHT the
  recorded fallback); remaining blocker = the level.
- **CS_MIDPOINT row:** the "Blocked on content — a cap the GDD deleted" note was **mis-attributed**
  and is now marked so: `GDD.md:226` gives CS_MIDPOINT no headwear beat; real blockers are the
  level (`L_TowerNight`) and the turn-to-camera AnimSequence.

---

## 6. Verification (commands run this session)

- `Grep "снимает кепку" → GDD.md`: **0 hits** after the edit; before: `:79`, `:208`, `:227`.
- `Grep "снимает кепку" → Research/CUTSCENE_SPECS.md`: **0 hits** after the edit.
- `Grep "откидывает капюшон" → GDD.md`: **:79, :208, :227** — exactly the three ruled beats.
- `Grep "кепк" → GDD.md`: remaining hits at `:72`, `:103`, `:110`, `:111` — all pre-existing
  historical text (§1's early antagonist sketch, §3's supersession note and "did not survive"
  line). **Deliberately untouched**, per the brief; they are consistent with §8 (which deleted
  the cap) and were not the ruled passages.
- Death page strings «Вас поймали» / «Дед догнал вас.» verified against `GNMenuWidget.cpp:740-743`
  and `:3292-3295`; the row `ReturnToMenu` at `:2741`; the one-path result call at
  `GrandpaNightGameMode.cpp:3098-3100`.

## 7. Residuals / not done here

| # | Item | Owner |
|---|---|---|
| 1 | The head-tilt **render gate** (does the brow clearly clear? brim lifts vs. shell shears) | the CS_FINALE implementation lane, one PIE frame at the station |
| 2 | ✅ **CLOSED 2026-12-08 — see §8.** `GNAudioPlayMap.cpp:276` quoted the old GDD:95 sentence; the comment is re-quoted under a single-file ownership extension | this lane |
| 3 | `docs/ROADMAP.md` P1-3 row and the G-1 row still carry the pre-ruling state | the docs lane (folds `owner_rulings` into ROADMAP §8 / rows) |
| 4 | `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` `CS_FINALE.1` "blocking beat, currently TBD" | not in this lane's file list |
| 5 | **NEW, found while closing #2:** `Source/GrandpaNight/GrandpaNightGameMode.cpp:3693` quotes the SAME old sentence — `// GDD.md:51: «Просто тишина и "дождь продолжается" на чёрном». This fires a` (measured this session, read-only). **NOT touched** — my ownership extension covered `GNAudioPlayMap.cpp` only | a GameMode-owning lane |

---

## 8. Stale GDD:95 quote in `GNAudioPlayMap.cpp` — FIXED (comment-only)

**Ownership:** assigned to this lane by the team lead with an explicit single-file extension covering
`Source/GrandpaNight/GNAudioPlayMap.cpp` and no other Source file.

**Measured line:** `:276` (re-read this session immediately before and after the edit; the
`DeathSilence` row is at `:280-281`, the `белый шум` comment at `:283-289`).

**Old (verbatim, `:276-278`):**

```cpp
		// GDD.md:95 in full: «Просто тишина и "дождь продолжается" на чёрном».
		// This row has NO SFX, NO MUSIC AND NO VOICE, ON PURPOSE. Read the block
		// in FireBeat before adding any of the three.
```

**New (verbatim, `:276-279`):**

```cpp
		// GDD.md:95 in full: «Просто тишина: красное уходит в чёрное, и на чёрном —
		// тихое "Вас поймали. Дед догнал вас.", отсюда игрок сам возвращается в меню».
		// This row has NO SFX, NO MUSIC AND NO VOICE, ON PURPOSE. Read the block
		// in FireBeat before adding any of the three.
```

The quote spans two comment lines to keep the file's line width; the quoted text is **the whole
amended fail-state sentence**, so the `in full` label stays true (it would not have been if the
trailing «отсюда игрок сам возвращается в меню» were dropped). Contract sentences untouched; the
row's `TEXT("GDD.md:95")` field untouched — the pointer is still correct.

**Verification — `git diff --stat Source/GrandpaNight/GNAudioPlayMap.cpp` (verbatim):**

```
warning: in the working copy of 'Source/GrandpaNight/GNAudioPlayMap.cpp', LF will be replaced by CRLF the next time Git touches it
 Source/GrandpaNight/GNAudioPlayMap.cpp | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
```

1 file, +2/−1, confined to the comment block — zero code change (the edit replaces one comment line
with two; no statement, signature, field or row literal was edited). **No build, no commit** — a
comment cannot affect compilation, and the instruction was explicit. The LF/CRLF line is a checkout
warning, not a content change.

**Second stale quote, NOT fixed here (now residual #5):** `Source/GrandpaNight/GrandpaNightGameMode.cpp:3693`
carries the old sentence with a `GDD.md:51` pointer (`// GDD.md:51: «Просто тишина и "дождь
продолжается" на чёрном». This fires a`). Same defect class, different file; outside this lane's
ownership extension, so it is reported, not touched.
