# w19 lane `ab-data-paths` — receipt

Date: 2026-12-09. Scope: path-only corrections for the `silero_backup` move. No build, no editor,
no MCP, no commit. Every line number below was measured this session with `rg -n` / `Read`.

## 0. The move, re-measured

- `Audio/Voice/silero_backup`: **does not exist** (`ls` → `No such file or directory`), 0 WAVs.
- `Audio/Archive/silero_backup`: **44 WAVs**.
- Record of the move: `Config/DefaultGame.ini:96-97` —
  `Audio\Voice\silero_backup\ (44 files, 10,747,144 B, CC BY-NC-SA 4.0 …) was MOVED to
  Audio\Archive\silero_backup\ on 2026-10-04`.
- Target file for `tsss_analysis.py` verified present:
  `Audio/Archive/silero_backup/grandpa_04_ru.wav`, 278 712 B.

## 1. Scripts — before/after (measured line numbers)

All six scripts live in `Audio/Voice_Upgrade/_ab_data/`. Pre-edit `git status` for this
directory was clean. No script carries an env-var/fallback mechanism (grep for
`environ|getenv` across all six: exit 1, no hits), so nothing needed preserving.

| File | Line | Before | After |
|---|---|---|---|
| `finalise_voice.py` | 20 | `SILERO = r"E:\GNight\Audio\Voice\silero_backup"` | `SILERO = r"E:\GNight\Audio\Archive\silero_backup"` |
| `render_chatterbox.py` | 17 | `BAK = r"E:\GNight\Audio\Voice\silero_backup"` | `BAK = r"E:\GNight\Audio\Archive\silero_backup"` |
| `render_voxcpm2.py` | 15 | `BAK = r"E:\GNight\Audio\Voice\silero_backup"` | `BAK = r"E:\GNight\Audio\Archive\silero_backup"` |
| `tsss_analysis.py` | 25 | `"silero ref (grandpa_04_ru)": r"E:\GNight\Audio\Voice\silero_backup\grandpa_04_ru.wav",` | `…Audio\Archive\silero_backup\grandpa_04_ru.wav",` |
| `voice_identity.py` | 20 | `BAK = r"E:\GNight\Audio\Voice\silero_backup"` | `BAK = r"E:\GNight\Audio\Archive\silero_backup"` |
| `swap_to_voxcpm2.py` | 18 | `Audio/Voice/silero_backup is a DIFFERENT,` (docstring) | `Audio/Archive/silero_backup is a DIFFERENT,` |

Conventions preserved: raw strings + backslashes in the five code constants; forward slashes in
the `swap_to_voxcpm2.py` docstring. No logic changed anywhere — each hunk is a one-line
substitution (`git diff`: `2 +-` per file).

### Deliberately left alone

- `finalise_voice.py:313`, `:315`, `:331-333` — remaining `silero_backup` occurrences are
  **print labels**, not paths (`("silero_backup", SILERO)` consumes the fixed constant).
- `render_chatterbox.py:16` — `BAK = r"E:\GNight\Audio\Voice\Voice_refs_silero"   # not used;
  real path below` is a dead assignment naming a **different** folder (`Voice_refs_silero`), and
  is overwritten on the next line. Out of scope; removing it would be a logic-adjacent cleanup
  the brief excludes.

## 2. `GDD.md:173` — disposition

Line 173 is a dated historical block (`НОВЫЙ БЛОКЕР ВЫПУСКА, открыт 25.09`) with a retraction
on line 174. The path token sits in present-tense prose (`Фолбэк-набор \`Voice\silero_backup\\\`
(44 файла) — **CC BY-NC-SA 4.0**`), so the stale-location assertion is live even though the
block is historical. Applied the brief's parenthetical remedy, path token only:

- Before: ``Фолбэк-набор `Voice\silero_backup\` (44 файла) — **CC BY-NC-SA 4.0**``
- After:  ``Фолбэк-набор `Audio\Archive\silero_backup\` (44 файла; moved 2026-10-04) — **CC BY-NC-SA 4.0**``

Retraction text (line 174), story and lore untouched — `git diff -- GDD.md` is one hunk,
one line replaced.

## 3. Verification (commands run this session)

```
python -m py_compile <each of the five .py>   → exit 0 ×5
  (PYTHONPYCACHEPREFIX set outside the repo, so no __pycache__ was written into the tree)

rg -n "Audio.Voice.silero_backup" Audio/Voice_Upgrade/_ab_data/   → exit 1 (0 matches)
rg -n "Archive.silero_backup"     Audio/Voice_Upgrade/_ab_data/   → 6 hits, one per fixed script

git status --short -- Audio/Voice_Upgrade/_ab_data/ GDD.md        → exactly the 7 lane files (M)
```

`git diff --stat` on the shared tree also lists other lanes' pre-existing modifications; the
delta attributable to this lane is exactly the six `_ab_data` scripts plus `GDD.md`, one line
each. Nothing else was touched, staged, committed or pushed.

## 4. Residual

- `AUDIO_SOURCES.md` was fixed by another lane before this one ran; not touched here.
- No other lane-owned file referenced the old path in this pass.
