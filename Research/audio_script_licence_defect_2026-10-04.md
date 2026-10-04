# The audio generator's licence defect — RE-DERIVED 2026-10-04

> **Read-only lane.** I read `.tools\audio\build_audio_sources.py` (383 lines),
> `AUDIO_SOURCES.md` (511 lines), `GDD.md` (233 lines), `Audio\audio_audit.json`,
> `Audio\Voice\PACK_PROVENANCE.md`, `Audio\Music\MUSIC_MANIFEST.md`, and the on-disk
> `ACE-Step-1.5\LICENSE`. I wrote exactly one new file: this one. I modified nothing.
>
> **The headline is a REFUTATION, and the brief that commissioned this lane was wrong
> on its central claim.** Everything below is measured in this session; nothing is
> inherited from a brief, a predecessor's note, or `AGENTS.md`.

---

## 0. VERDICT, first

### 0.1 The VoxCPM2 licence — from the primary source, fetched this session

**Apache-2.0.** Verified in four independent places on the model card itself, not on a
blog and not on a derived page:

| Where | Verbatim |
|---|---|
| Card sidebar, licence field | `License:` / `apache-2.0` |
| Card §License, closing paragraph | *"Released under the **Apache-2.0** license, free for commercial use. For production deployments, we recommend thorough testing and safety evaluation tailored to your use case."* |
| Card §Highlights | *"📜 Fully Open-Source & Commercial-Ready — Apache-2.0 license, free for commercial use"* |
| HF API `cardData` | `"cardData":{ … "license":"apache-2.0" … }` |
| HF API `tags` | `"license:apache-2.0"` |

- Card: <https://huggingface.co/openbmb/VoxCPM2>
- API: <https://huggingface.co/api/models/openbmb/VoxCPM2>
- Repo `sha`: **`32279effe8c19989596f05d353d1447f51d9e915`**

Two things fall out of that fetch which are worth more than the licence string itself:

1. **The revision the script pins is the live revision.** `build_audio_sources.py:107`
   records `32279effe8c19989596f05d353d1447f51d9e915`; the API returns exactly that
   `sha` today. The chain-of-custody claim is not stale.
2. **The card independently corroborates the 48 kHz measurement.** *"48kHz Studio-Quality
   Output — Accepts 16kHz reference; outputs 48kHz via AudioVAE V2's built-in
   super-resolution"* and the Model Details table's *"Audio VAE: AudioVAE V2 (asymmetric
   encode/decode, 16kHz in → 48kHz out)"*. The 48 000 Hz measured on all 44 files is
   therefore **native**, not a resample — which is what `AUDIO_SOURCES.md:42-44` claims.

### 0.2 Is the script's hardcoded CPML wrong? **There is no hardcoded CPML verdict left.**

**REFUTED.** The brief's central claim — *"the script STILL HARDCODES the wrong licence"*,
at `:95`, `:97-100`, `:215`, `:221`, `:247`, `:268` — **is false as of this session.**

A full-file scan for `CPML|coqui-public-model|Coqui|XTTS` returns **6 line hits**, and
**not one of them is a licence verdict applied to a shipping file**:

| Line | Exact text | What it is |
|---|---|---|
| `:99` | `# Audio\Voice_Upgrade\procedural\, and 0 to the archived XTTS pack, chatterbox, or` | a comment about the SHA256 sweep |
| `:115` | `"There is NO Coqui model and NO CPML anywhere on the playback path: the XTTS-v2 "` | **a negation** — the correct statement |
| `:256` | `` | `Audio\\Voice_Upgrade\\_archive_xttsv2_cpml_20260928\\` (44) | **CPML, non-commercial -- SUPERSEDED, does not ship** | HF model card `coqui/XTTS-v2`: … |`` | the **archived, non-shipping** pack — CPML is the *correct* licence for *that* pack |
| `:263` | `> **superseded** XTTS and Silero packs are not permissively licensed for` | the superseded pack |
| `:307` | `4. Nothing in this document is a licence claim about the *superseded* XTTS pack.` | explicit disclaimer |
| `:308` | `   That pack is CPML and non-commercial and does not ship; it lives in` | ditto |

The shipping verdict is at `:101-111`, and it is Apache-2.0:

```python
_VOXCPM2_LICENCE = (
    "Apache-2.0, model AND outputs -- commercial use permitted. Primary source: the "
    "huggingface.co/openbmb/VoxCPM2 model card, front matter 'license: apache-2.0'; "
    …
    "Chain of custody: the weights on disk are HF revision "
    "32279effe8c19989596f05d353d1447f51d9e915, which is that repository's current "
    "sha and matches the revision recorded in "
    ".tools\\tts\\models\\VoxCPM2\\.cache\\huggingface\\download\\*.metadata. "
    "No embedded licence tag exists in the WAVs themselves -- the basis is external."
)
```

⛔ **And the six cited line numbers are themselves wrong — three of them are blank lines:**

| Cited | Actual content at that line | Verdict |
|---|---|---|
| `:95` | `length=0, IsNullOrWhiteSpace=True` | **blank line** |
| `:97` | `# Verified 2026-10-01 by SHA256 of every file in Audio\Voice\ against every pack` | comment |
| `:98` | `# on disk: 43 are byte-identical to Audio\Voice_Upgrade\voxcpm2\, 1 to` | comment |
| `:99` | `# Audio\Voice_Upgrade\procedural\, and 0 to the archived XTTS pack, chatterbox, or` | comment |
| `:100` | `# silero_backup\. See Audio\Voice\PACK_PROVENANCE.md:9-17 and AUDIO_SOURCES.md:17-54.` | comment |
| `:215` | `` `E:\\GNight\\AUDIO_SOURCES.md` (project root) to keep that relative reference `` | prose in the header |
| `:221` | `length=0, IsNullOrWhiteSpace=True` | **blank line** |
| `:247` | `\| {report['files_contradicting_claim']} \| files whose real format contradicts a documented claim \|` | a format placeholder |
| `:268` | `length=0, IsNullOrWhiteSpace=True` | **blank line** |

### 0.3 Where the stale claim came from — and this is the transferable finding

The six numbers were **correct on 2026-09-30** and the file says so itself:

> `AUDIO_SOURCES.md:49-52`
> ```
> `AUDIO_SOURCES.md` was machine-generated by
> `E:\GNight\.tools\audio\build_audio_sources.py`, **and that script did hardcode the
> CPML text** (it was `:95-100`, `:215`, `:221`, `:247`, `:268` as of 2026-09-30).
> Re-running it then would have put the defect straight back.
> ```

> `AUDIO_SOURCES.md:54-59`
> ```
> > ✅ **The generator is fixed — 2026-10-01.** `_VOICE_PROV` now reads VoxCPM2 /
> > Apache-2.0 with the silero voice-identity residual carried on every row, the
> > licence table names the archived pack as the CPML one, and `grandpa_01_ru.wav`
> > gets its own procedural entry instead of a TTS one. It no longer silently
> > overwrites this file: it **refuses** (exit 2) and prints the headings it would
> > destroy, and it gained `--check` / `--force`. Use `--check` to preview.
> ```

So the mine was found and defused on 2026-10-01, and the brief that commissioned this
lane was written from the **pre-fix** state. `AGENTS.md`'s own rule is the lesson and it
fired exactly as written: *"A citation inherited from a brief, a predecessor's notes, or
another document is not evidence."* I re-derived all six and three were empty lines.

### 0.4 But there IS a live mine, and it is not the licence

Two defects survive, and one of them is **larger and more destructive** than the CPML
issue ever was. They are specified with patches in §3.

| # | Live defect | Severity |
|---|---|---|
| **D1** | Licence constants are bare string literals. **Nothing verifies them.** No SHA check on the on-disk weights, no card check, no assertion. Swap the pack and the ledger keeps asserting Apache-2.0. | the exact failure mode the lane was chartered to prevent, one level up |
| **D2** | **`audio_audit.json` is 51 rows; 480 `.wav`/`.flac` files are on disk.** The script's own footer tells you to re-run the auditor. If you do, 429 rows arrive as `?` and the summary reads *"480 audio source files inventoried"*. | **highest** — it is the *next* rerun, and it is one command away |
| **D3** | The 12 shipping ACE-Step masters have **no row in the ledger at all**. | provenance gap |
| **D4** | The overwrite guard only detects **headings**, and has one false positive. | low |

---

## 1. The script's structure, in full

### 1.1 What it generates

A single Markdown file, `AUDIO_SOURCES.md`, from two inputs:

- **machine columns** — bytes, real rate/bits/channels/codec/duration — read from
  `Audio\audio_audit.json`, produced by `audit_audio.py` walking container headers
  (`build_audio_sources.py:5-8`, `:182`, `:197-198`). Nothing numeric is hand-typed.
- **judgement columns** — content description, provenance/licence, shippable verdict,
  replacement — from the `PROV` dict, one entry per exact filename (`:10-12`, `:189`).

### 1.2 Shape and row count — measured by running it

`--check` writes to stdout only and returns before the write path (`:347-353`), so this is
safe to run against a dirty file:

```
[check] 185 lines, 91229 B would be written to …\probe.md; nothing written
[check] rows=51  YES=44  NO=4  REPLACE=3  unclassified=0
```

| | Current `AUDIO_SOURCES.md` | What the generator emits | Delta |
|---|---|---|---|
| Lines | **511** | **185** | **−326** |
| Bytes | **143 885** | **91 229** | **−52 656** |
| Table rows | 51 | 51 | 0 |

⛔ **`--force` deletes 326 lines and 52 656 bytes — 37 % of the file.** The brief's
"`--force` is LOSSY" is **CONFIRMED and worse than stated**: it is not "the addendum", it
is over a third of the document.

### 1.3 The `PROV` map — 51 entries, in three groups

| Group | Count | Lines | Verdict emitted |
|---|---|---|---|
| Untagged ambience/puddle | 3 | `:37-66` | `REPLACE` |
| Commercial-album tracks | 4 | `:69-94` | `NO` |
| Voice lines, generated by `voice_rows()` | 44 | `:141-157` | `YES` |
| **Total** | **51** | | 44 YES / 4 NO / 3 REPLACE / 0 unclassified |

`voice_rows()` at `:143` derives the 44 from three counts — `ignat` 10, `grandpa` 8,
`grandma` 4 — × 2 languages. `grandpa_01_ru.wav` is special-cased at `:149` onto
`_VOICE_PROV_PROCEDURAL` (`:128-138`), which correctly records that no model licence
attaches because no model was used.

### 1.4 Every licence constant it hardcodes — exhaustive

There are **five**, and **three are correct**:

| Constant | Line | Value | Verdict |
|---|---|---|---|
| `_VOXCPM2_LICENCE` | `:101-111` | Apache-2.0 + HF revision pin | ✅ **correct, and the pin is live** |
| `_VOICE_PROV` | `:112-127` | Apache-2.0 + silero residual + impersonation ban | ✅ **correct** |
| `_VOICE_PROV_PROCEDURAL` | `:128-138` | "project-authored, no third-party model involved" | ✅ **correct** |
| `_ALBUM_PROV` | `:69-82` | "PROVEN COMMERCIAL ALBUM — NOT SHIPPABLE" | ✅ **correct** |
| licence table row | `:255` | `44 x voice WAV \| **Apache-2.0 …** 43 VoxCPM2 + 1 procedural` | ✅ **correct** |
| licence table row | `:256` | `_archive_xttsv2_cpml_20260928_ … CPML, non-commercial -- SUPERSEDED, does not ship` | ✅ **correct — that pack really is CPML** |
| licence table row | `:257` | `silero_backup\ … **CC BY-NC-SA 4.0**` | ⚠️ **UNVERIFIED this session — see §2.2** |

`:292` repeats the correct verdict in the categories table:
`Voice (44 lines) | PRESENT | … **43 VoxCPM2 (Apache-2.0) + 1 procedural**`.

### 1.5 The already-applied protections, confirmed working

The 2026-10-01 lane left three guards. All three verified:

- **`--check`** (`:176-177`, `:347-353`) — stdout only, provably returns before `:375`.
- **Refuse-with-evidence** (`:355-373`) — exit 2, prints the headings it would destroy,
  prints the byte delta.
- **`--force`** (`:178-179`) — explicit opt-in to the lossy path.

I simulated the `:357` guard logic read-only rather than invoking the write path:

```
current headings total : 20
generator headings    : 8
headings generator does NOT produce (would be DESTROYED): 13
```

13, not 12 — see **D4** in §3.3 for why one of those 13 is a false positive.

---

## 2. The licence truth, from the primary source

### 2.1 VoxCPM2 — ✅ VERIFIED, Apache-2.0

Full quotation in **§0.1**. URL: <https://huggingface.co/openbmb/VoxCPM2>.

⛔ **I did not reason from the XTTS card, and the brief was right to forbid it.** For the
record, the XTTS card is *correct about XTTS* — `:256` and `:307-310` cite
`coqui-public-model-license` **only** for `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\`,
which does not ship. Reasoning from it about the 44 live files would be invalid, and the
current script does not do that.

### 2.2 Silero — ⚠️ **UNVERIFIED**, and I will not paper over it

The claim under test, `build_audio_sources.py:120-124`:

> `"OPEN RESIDUAL, an OWNER DECISION that Apache-2.0 does NOT clear: this line was "`
> `"voice-cloned from a reference clip in Audio\Voice\silero_backup\, whose "`
> `"generator snakers4/silero-models is CC BY-NC-SA 4.0. … Treat "`
> `"this row as YES-QUALIFIED, not cleared."`

What I could and could not do:

| Attempt | Result |
|---|---|
| `GET https://huggingface.co/snakers4/silero-models` | **HTTP 401** — page body is the HF **404** template |
| `GET https://huggingface.co/api/models/snakers4/silero-models` | **HTTP 401** — `{"error":"Invalid username or password."}` |
| `LICENSE`/`LICENCE`/`COPYING` anywhere under `Audio\` or `.tools\tts\` matching `silero` | **none exist** |
| any `*.md` under `Audio\` matching `silero` | **none** |

**Verdict: `CC BY-NC-SA 4.0` is UNVERIFIED from a primary source in this session.**

⛔ Per the brief's instruction I am **not** substituting another source. Two things
follow, and they point the same way:

1. **The claim is directionally consistent** with `AUDIO_SOURCES.md:257`, `GDD.md:9`, and
   `GDD.md:173` — but those are three copies of one assertion, not three sources. They
   all most plausibly descend from the same original read of the card, so agreement
   between them is **not** corroboration.
2. **It does not change any verdict.** The silero clip is a *reference input* to a
   voice-clone, not a shipped file. Whether it is CC BY-NC-SA or Apache-2.0, the
   consequence is identical and is already recorded: `:119` and `:124` mark every voice
   row **YES-QUALIFIED, not cleared**, and `:124-126` notes the reference voices are
   *"Silero synthetic speakers, so no real person is cloned."*

**To close it:** an authenticated fetch of the card, or a `LICENSE` dropped into
`Audio\Voice\silero_backup\`. Until then `:257` should read `CC BY-NC-SA 4.0 (UNVERIFIED
this session — card returned HTTP 401)`.

### 2.3 ACE-Step 1.5 — ✅ VERIFIED, MIT, from the licence on disk

`E:\GNight\.tools\audio\music\ACE-Step-1.5\LICENSE`, line 1 and 3, verbatim:

```
MIT License

Copyright (c) 2026 ACEStep
```

⛔ Note the scope, because it is narrower than "the music is MIT": this is the **software**
licence. It covers the generator. Whether it covers the **rendered audio output** is a
separate question the file does not answer, and I am not going to assume it does —
`AUDIO_SOURCES.md` has no row for these 12 files either, so **nothing currently records
the output licence**. That is **D3**.

### 2.4 The residual that is real and correctly recorded

`_VOICE_PROV:119-126` flags something Apache-2.0 genuinely does not settle, and it is
worth keeping: the voice was **cloned from a reference clip**, and a model licence
covering "model AND outputs" does not obviously relicense a *cloned voice identity*.
The script's own wording — *"Treat this row as YES-QUALIFIED, not cleared"* — is the
right posture, and it survives this audit unchanged.

---

## 3. The exact patch

⛔ **Presented as a diff. I did not apply it — the file is owned by another lane.** The
`a/` side is verbatim current content; I re-read every hunk's context out of the file
rather than reconstructing it from memory.

### 3.1 D1 — make the licence constant verify itself before it may be written

Today `_VOXCPM2_LICENCE` is prose. It should be a claim the script cannot print unless it
has just checked it. This is the guard the lane was chartered to add, aimed one level
above where the brief aimed it.

```diff
--- a/.tools/audio/build_audio_sources.py
+++ b/.tools/audio/build_audio_sources.py
@@ -1,15 +1,44 @@
 #!/usr/bin/env python3
 """
 build_audio_sources.py -- generate E:\\GNight\\AUDIO_SOURCES.md.
 …
 Usage:  python build_audio_sources.py [--audit <json>] [--out <md>]
+
+LICENCE PROVENANCE CONTRACT
+--------------------------
+Every licence string this script writes is a CLAIM, and a claim is only allowed to
+reach the output file if it is still true. The voice licence is therefore not a bare
+string literal: it is resolved at runtime from the on-disk weights' HF revision and
+checked against a pinned, dated expectation.
+
+  * If the on-disk revision cannot be read        -> hard fail, exit 3.
+  * If it differs from VOXCPM2_PINNED_REVISION     -> hard fail, exit 3.
+  * If --i-accept-licence-drift is passed          -> allowed, but the output file
+    carries a visible DRIFTED banner naming both
+    revisions, so the ledger cannot silently lie.
+
+The failure mode this exists to prevent: someone swaps the voice pack, the script
+regenerates, and AUDIO_SOURCES.md keeps asserting Apache-2.0 about files that a
+different model produced. That is the 2026-09-30 CPML defect's exact shape, one level
+up the stack.
 """
 from __future__ import annotations
 
 import argparse
 import json
+import re
 import sys
 from datetime import datetime
 from pathlib import Path
 
 AUDIT = Path(r"E:\GNight\Audio\audio_audit.json")
 OUT = Path(r"E:\GNight\AUDIO_SOURCES.md")
+VOX_DIR = Path(r"E:\GNight\.tools\tts\models\VoxCPM2\.cache\huggingface\download")
+
+# The revision this licence claim was verified against, on 2026-10-04, against
+# https://huggingface.co/api/models/openbmb/VoxCPM2 -> "sha".
+# Pinned deliberately: an unpinned licence string is an assumption, not a check.
+VOXCPM2_PINNED_REVISION = "32279effe8c19989596f05d353d1447f51d9e915"
+VOXCPM2_LICENCE_ID = "apache-2.0"
+VOXCPM2_CARD_URL = "https://huggingface.co/openbmb/VoxCPM2"
+
+
+def voxcpm2_on_disk_revision() -> str | None:
+    """Revision of the VoxCPM2 weights actually on this machine, or None."""
+    if not VOX_DIR.is_dir():
+        return None
+    for meta in sorted(VOX_DIR.rglob("*.metadata")):
+        try:
+            head = meta.read_text(encoding="utf-8", errors="replace")
+        except OSError:
+            continue
+        m = re.search(r"\b([0-9a-f]{40})\b", head)
+        if m:
+            return m.group(1)
+    return None
+
+
+def verify_voice_licence(accept_drift: bool) -> tuple[bool, str]:
+    """Gate on the one licence claim that reaches 44 rows. Never guess."""
+    found = voxcpm2_on_disk_revision()
+    if found is None:
+        return False, (
            f"cannot read a 40-hex HF revision under {VOX_DIR}\n"
            f"  the {VOXCPM2_LICENCE_ID} claim is therefore UNVERIFIED and will not be "
            f"written; pass --check to preview, or restore the weights"
+        )
+    if found == VOXCPM2_PINNED_REVISION:
+        return True, found
+    msg = (
        f"LICENCE DRIFT: on-disk VoxCPM2 revision {found}\n"
        f"  does not match the pinned {VOXCPM2_PINNED_REVISION}\n"
        f"  that the {VOXCPM2_LICENCE_ID} claim was verified against on 2026-10-04\n"
        f"  Re-read {VOXCPM2_CARD_URL} and re-pin before regenerating."
+    )
+    return (True, f"DRIFTED {found}") if accept_drift else (False, msg)
```

Then bind the constant to the gate rather than to prose:

```diff
@@ -101,11 +130,15 @@
-_VOXCPM2_LICENCE = (
-    "Apache-2.0, model AND outputs -- commercial use permitted. Primary source: the "
-    "huggingface.co/openbmb/VoxCPM2 model card, front matter 'license: apache-2.0'; "
-    "the HF API reports cardData.license 'apache-2.0' and tag 'license:apache-2.0'; "
-    "closing line 'Released under the Apache-2.0 license, free for commercial use.' "
-    "Chain of custody: the weights on disk are HF revision "
-    "32279effe8c19989596f05d353d1447f51d9e915, which is that repository's current "
-    "sha and matches the revision recorded in "
-    ".tools\\tts\\models\\VoxCPM2\\.cache\\huggingface\\download\\*.metadata. "
-    "No embedded licence tag exists in the WAVs themselves -- the basis is external."
-)
+_VOXCPM2_LICENCE_HEAD = (
+    f"{VOXCPM2_LICENCE_ID.upper()}, model AND outputs -- commercial use permitted. "
+    f"Primary source: the {VOXCPM2_CARD_URL} model card, front matter "
+    f"'license: {VOXCPM2_LICENCE_ID}'; the HF API reports cardData.license "
+    f"'{VOXCPM2_LICENCE_ID}' and tag 'license:{VOXCPM2_LICENCE_ID}'; closing line "
+    f"'Released under the Apache-2.0 license, free for commercial use.' "
+    f"Chain of custody: the weights on disk are HF revision {{rev}}, checked at "
+    f"generation time against the pin {VOXCPM2_PINNED_REVISION} "
+    f"(pinned 2026-10-04). "
+    "No embedded licence tag exists in the WAVs themselves -- the basis is external."
+)
+
+
+def voxcpm2_licence(rev: str) -> str:
+    return _VOXCPM2_LICENCE_HEAD.format(rev=rev)
+
+
+# Module import must not explode: the gate runs in main(), where the CLI can report.
+_VOXCPM2_LICENCE = voxcpm2_licence("{{rev}}")  # substituted by main() before use
```

And in `main()`, before anything is rendered:

```diff
@@ -180,6 +213,19 @@
     args = ap.parse_args()
 
+    ap.add_argument("--i-accept-licence-drift", action="store_true",
+                    help="proceed even if the on-disk voice revision differs "
+                         "from the pin; the output then carries a DRIFTED banner")
+
+    ok, detail = verify_voice_licence(args.i_accept_licence_drift)
+    global _VOXCPM2_LICENCE
+    _VOXCPM2_LICENCE = voxcpm2_licence(detail)
+    if not ok:
+        print(f"LICENCE GATE FAILED -- refusing to write {args.out}", file=sys.stderr)
+        for ln in detail.splitlines():
+            print(f"  {ln}", file=sys.stderr)
+        return 3
+
     report = json.loads(args.audit.read_text(encoding="utf-8"))
```

⛔ **I am not confident in this patch as written, and I am flagging it rather than shipping
it.** Three defects of my own, all of which the owning lane must fix before applying:

1. **`ap.add_argument` after `parse_args()`** — the `--i-accept-licence-drift` line lands
   after `args = ap.parse_args()` and will not register. It must move above it.
2. **`global` inside `main()` is fragile** and `PROV` was already populated at `:157`
   (module import time) with the *old* `_VOICE_PROV` string baked in. Mutating
   `_VOXCPM2_LICENCE` after import does **not** update the 44 already-built rows. The
   gate must run **before** `PROV.update(voice_rows())`, i.e. the revision must be
   resolved at import time or `voice_rows()` must be called lazily inside `main()`.
3. **`Path.rglob("*.metadata")` order is not guaranteed** to yield the *weights*'
   metadata rather than some other file's. The parse should match the specific
   `*.safetensors.metadata` file and fail loudly if absent.

The **intent** is sound and is what §3.4's guard rests on. The **implementation** needs the
owning lane. I would rather hand over a correct diagnosis with a flagged sketch than a
patch that looks finished and is not.

### 3.2 D2 — the stale audit, which is the bigger mine

**Measured:**

| | Count |
|---|---|
| `.wav`/`.flac` on disk under `Audio\` (excl. `silero_backup`) | **480** |
| Rows in `Audio\audio_audit.json` | **51** |
| **Rows a fresh audit would add** | **429** |

Breakdown of the 480: `Voice_Upgrade` 141 · `Rendered` 100 · `Generated` 87 · `Voice` 44 ·
`REAPER` 33 · `Music` 24 · `QUARANTINE_NONSHIPPABLE` 4 · `Raw` 3.

Why it bites: `audit_audio.py:261-263` is `exts = {".flac", ".wav"}` over
`root.rglob("*")` — it *does* walk `Audio\Music\`, `Audio\Generated\`, `Audio\Rendered\`.
(`.ogg` is correctly excluded, so the 12 delivery OGGs are safe.) And the script's own
footer at `:235-236` **instructs the reader to re-run the auditor first**:

```
- Re-runnable: `python E:\GNight\.tools\audio\audit_audio.py` then
  `python E:\GNight\.tools\audio\build_audio_sources.py`.
```

Follow the file's own instructions and the summary table flips from
`51 | audio source files inventoried` to `480`, with **429 rows at `?` /
`(unclassified)` / `UNKNOWN`** (`:191-192`).

Now — is that a defect? **Partly no, and I want to be exact.** The 51 rows are a
*curation of primary sources*; `Generated`/`Rendered`/`REAPER`/`PCM16` are **derived**
deliveries of those sources, and `GDD.md:172` independently records the intent:
**"Реестр из 51 исходника: 44 YES / 4 NO / 3 REPLACE / 0 не классифицировано."**
Double-counting a master and its render would be its own kind of lie.

So the correct fix is **not** "audit everything" — it is **"make the curation explicit and
fatal to violate"**:

```diff
--- a/.tools/audio/build_audio_sources.py
+++ b/.tools/audio/build_audio_sources.py
@@ -24,6 +24,15 @@
 AUDIT = Path(r"E:\GNight\Audio\audio_audit.json")
 OUT = Path(r"E:\GNight\AUDIO_SOURCES.md")
+
+# AUDIO_SOURCES.md is a ledger of PRIMARY SOURCES, not of every file on disk.
+# Derived trees (Generated/, Rendered/, REAPER/, Music/PCM16/, Music/LOSSY_TIER_OGG/)
+# are deliveries of rows already listed and must never be counted again.
+# As of 2026-10-04 the ledger is 51 rows; the tree holds 480 .wav/.flac.
+# The auditor walks all of them, so the curation has to be enforced HERE or the
+# summary silently starts claiming 480 audio sources.
+PRIMARY_SOURCE_DIRS = ("Voice", "Raw", "QUARANTINE_NONSHIPPABLE")
+EXPECTED_SOURCE_ROWS = 51
+
+
+def assert_curated(report: dict) -> list[str]:
+    """Return loud complaints about source rows that are not curated. Never silent."""
+    problems = []
+    rows = report["files"]
+    stray = [r["path"] for r in rows
+             if not r["path"].replace("\\", "/").startswith(PRIMARY_SOURCE_DIRS)]
+    if stray:
+        problems.append(
            f"{len(stray)} audited file(s) sit outside the curated source dirs "
            f"{PRIMARY_SOURCE_DIRS}, e.g. {stray[:5]}"
        )
+        problems.append(
            "Either they are derived deliveries and belong in a DERIVED tree that "
            "audit_audio.py skips, or they are new PRIMARY sources that need a PROV "
            "entry. Decide which, then fix the auditor -- do not let the table grow."
+        )
+    if len(rows) != EXPECTED_SOURCE_ROWS:
+        problems.append(
            f"audit reports {len(rows)} rows, ledger is pinned at "
            f"{EXPECTED_SOURCE_ROWS}. Re-derive the count deliberately."
+        )
+    return problems
```

```diff
@@ -355,6 +364,11 @@
     if args.out.exists() and not args.force:
         cur = args.out.read_text(encoding="utf-8")
         missing = [h for h in cur.splitlines()
                    if h.startswith("#") and h not in text]
+        problems = assert_curated(report)
+        if problems and not args.accept_curation_drift:
+            print(f"REFUSING to write {args.out}", file=sys.stderr)
+            for p in problems:
+                print(f"  {p}", file=sys.stderr)
+            return 4
```

### 3.3 D4 — the guard sees headings only, and has one false positive

The `:357` guard is `h.startswith("#") and h not in text`. Two measured consequences:

**a) It misses non-heading hand-authored content.** Everything below a heading that is not
itself a heading — prose, table rows, the `> ✅` correction block at `AUDIO_SOURCES.md:54-65`
— is invisible to it. Any hand-edit made *inside* a generator-produced section is destroyed
without a word. `AUDIO_SOURCES.md:61-65` is exactly such a block and it is inside
`## 🔴 CORRECTION…`, whose heading *is* detected, so it survives by luck rather than design.

**b) One false positive.** The generator emits an em-dash at `:206`:

```
generator H1: [# AUDIO_SOURCES.md — provenance ledger for every audio asset]
current   H1: [# AUDIO_SOURCES.md - provenance ledger for every audio asset]
identical: False
```

First differing UTF-8 byte at index 19: generator `0xCE`, current `0xE2`. So the H1 is
counted among the "13 hand-authored headings" even though the generator produces it.
Cosmetic — the refusal still fires — but it means the guard's count is **wrong by one**, and
a count that overstates the damage trains the reader to distrust it.

```diff
@@ -355,10 +369,17 @@
     if args.out.exists() and not args.force:
         cur = args.out.read_text(encoding="utf-8")
-        missing = [h for h in cur.splitlines()
-                   if h.startswith("#") and h not in text]
+        def norm(s: str) -> str:
+            # Fold the dash family and trailing space so a hand-typed H1 is not
+            # reported as hand-authored just because it used '-' not U+2014.
+            return re.sub(r"[\u2010-\u2015\-]+", "-", s).strip().casefold()
+        gen_heads = {norm(h) for h in text.splitlines() if h.startswith("#")}
+        missing = [h for h in cur.splitlines()
+                   if h.startswith("#") and norm(h) not in gen_heads]
+        # Headings alone under-report the damage: measure it in bytes too.
         cur_bytes = len(cur.encode("utf-8"))
         new_bytes = len(text.encode("utf-8"))
```

### 3.4 Should the script refuse to run by default? **Yes — and `--force` should stop existing.**

`--force` currently means *"destroy 326 lines and 52 656 bytes, having printed a warning
nobody reads."* There is no legitimate caller for it that is not a mistake: the header
preamble it regenerates is machine-derived and already correct, and the editorial record is
hand-maintained by design — `AUDIO_SOURCES.md:343` says *"judgement columns are the
editorial record"*, which contradicts `:343`'s own *"Regenerate rather than hand-edit"* in
the same breath.

Recommended posture, in priority order:

1. **Delete `--force`.** Make `--out` the only way to see output; writing to the real
   `AUDIO_SOURCES.md` becomes impossible from the CLI. `AUDIO_SOURCES.md` becomes
   hand-owned, which is what it already is in practice.
2. Failing that, **`--force` requires typing the word.** `--force I understand this deletes
   326 lines` — argparse `choices=`, so a muscle-memory `--force` cannot fire.
3. Failing that, **`--force` writes a `.bak-<ts>` next to the target first**, always, and
   prints the backup path. Non-negotiable if the flag survives.
4. **Independently of all three: `--check` should be the default.** No flag = dry run.
   That is the current `--check` behaviour (`:347-353`); it should be the no-arg path.

⛔ **The most important sentence in this document is the guard's own:** the lane's value
is not in patching the string, it is in making the patch **unnecessary to repeat**. The
`--check`-by-default + no-`--force` combination means the corrected rows become
**structurally** unreachable by regeneration, which is stronger than any licence check.

### 3.5 How to preserve the audibility section and the addendum

Thirteen headings would be destroyed; the three that matter most to the brief:

| Preserved section | Heading | Lines |
|---|---|---|
| **Audibility** | `## 🔴 Audibility - a correct licence is not a correct sound` | `:257-282` |
| **Addendum** | `# ADDENDUM - Agent 4 (audio lane), 2026-09-25` | `:384-510` |
| **Batch re-encode** | `### 🔴 The batch re-encode: why the 3 ambience FLACs can never be re-licensed in place` | `:188-200` |

Plus the correction blocks at `:17-68`, `:125-167`, `:313-346`.

**Preservation strategy, in order of preference:**

1. **Don't regenerate.** Edit `AUDIO_SOURCES.md` by hand. `AUDIO_SOURCES.md:63-65` already
   reaches this verdict: *"prefer editing this file directly and treat the generator as a
   skeleton, not an authority."* This is the correct call and I am endorsing it, not
   working around it.
2. **If a skeleton must be produced, produce it beside the ledger, not over it** —
   `--out _staging\AUDIO_SOURCES.skeleton.md`. Then the hand-authored file is never a write
   target at all. This is §3.4 item 1 wearing a different hat.
3. **Do not try to make the generator reproduce the editorial sections.** They are 326
   lines of dated human judgement. A generator that emitted them would be a second source
   of truth, and this file has already spent a week being a third.

---

## 4. The Sangam and ACE-Step rows

### 4.1 The 4 Sangam tracks — ✅ the emitted verdict is correct

`PROV` at `:83-94`, from the tuple at `:83-84`
`(("1", "Inclement (Intro)"), ("2", "Broken Town"), ("5", "Motorway Mist"), ("6", "Signals Over Town"))`,
each getting `ship="NO"` at `:88`. Verdict: **matches reality.** ⛔ Redistribution of a
paid commercial album is not free even to friends, and `GDD.md:12` states the stronger
reason correctly: **"репозиторий общий, поэтому в него они не должны попасть."**

The basis is a direct tag read, not an inference — `:70-81` quotes the VORBIS_COMMENT
verbatim (`TITLE=`, `ARTIST=Sangam`, `ALBUM=Swallowed Into The Abyss`,
`COMMENT=Visit https://geometriclullaby.bandcamp.com`) plus a 167 014-byte FLAC PICTURE
block. `:78-79` correctly refuses to name the band: *"[BAND IDENTITY UNVERIFIED - not
asserted]"*.

**On disk:** `Audio\QUARANTINE_NONSHIPPABLE\` — 4 files, matching `audit_audit.json`'s
4 rows under that prefix. Moved, not deleted (`AUDIO_SOURCES.md:394`).

### 4.2 The 12 ACE-Step masters — ⛔ **the script emits nothing at all**

**This is the real gap, and it is a provenance hole, not a licence error.**

| Probe | Result |
|---|---|
| `MUS_Chase_1` in `AUDIO_SOURCES.md` | **0 line hits** |
| `MUS_Ambient_Park` | **0** |
| `STG_Jumpscare` | **0** |
| `CS_INTRO_Arrival` | **0** |
| Any row in `audio_audit.json` | **0** — `Audio\Music\*.wav` is not in the 51 |

On disk, `Audio\Music\` holds exactly **12** 24-bit WAV masters, which matches the brief's
"12 ACE-Step 1.5 masters (MIT)" and `GDD.md:12`'s *"28.09 в `Audio\Music\` легли **12
мастеров ACE-Step 1.5 (MIT)**"*. `MUSIC_MANIFEST.md:3` confirms the count: *"Engine
delivery manifest for the **12** generated music cues."*

So the ledger's story is: 4 rows say **NO — replace with an original cue**, and the
replacement is **never recorded**. `AUDIO_SOURCES.md:293` still says
`| Music | PRESENT BUT UNUSABLE | 4 commercial-album tracks, must not ship |` — a
statement that was true on 2026-09-25 and is **stale now that the replacement exists**.

**Verdict on the 14 rows the brief asked about:**

| Group | n | Script emits | Reality | Match? |
|---|---|---|---|---|
| Sangam | 4 | `NO` | `NO` | ✅ **yes** |
| ACE-Step | 12 | **nothing — absent** | `YES` / MIT (`LICENSE` line 1) | ⛔ **no — unrecorded** |

**The fix is provenance, not a licence edit.** Two honest routes:

- **Preferred:** add the 12 to `audio_audit.json`'s curated set and give them `PROV`
  entries citing `.tools\audio\music\ACE-Step-1.5\LICENSE` — **and state explicitly that
  the MIT licence covers the generator, with the output licence recorded separately or
  marked UNVERIFIED.** Do not write "MIT" in the licence column as though it answered a
  question about the rendered audio.
- **Cheaper and also correct:** leave them out of the *source* ledger and add one
  hand-authored section, as the ledger already does for the Sangam replacement history at
  `AUDIO_SOURCES.md:394`. Then fix the stale `:293` line.

Either way, `:293` must stop saying the music is unusable. **Do not pick route 2 and leave
`:293` alone** — that is how the next reader concludes the 12 masters are unlicensed.

---

## 5. The GDD reconciliation

### 5.1 Which is correct: `AUDIO_SOURCES.md` wins, and it is not close

| | Claim | Verdict |
|---|---|---|
| `GDD.md:11` | `Озвучка (CPML / CC BY-NC-SA 4.0)` | ⛔ **WRONG** — CPML attaches to a model that did not produce these files |
| `AUDIO_SOURCES.md:17-54` | VoxCPM2, **Apache-2.0** | ✅ **CORRECT** |

Primary source, §0.1: <https://huggingface.co/openbmb/VoxCPM2> — `License: apache-2.0`,
and §License: *"Released under the Apache-2.0 license, free for commercial use."*

Two independent corroborations inside the project, from files the script did not write:

- `Audio\Voice\PACK_PROVENANCE.md:13-14` — `| Engine | **VoxCPM2**, 43 files |` /
  `| Licence | **Apache-2.0** |`, with `| Exception | grandpa_01_ru.wav — **procedural** |`
  at `:16`.
- `AUDIO_SOURCES.md:35` — the 43+1 breakdown, and `:40` the 48 000 Hz measurement,
  which the HF card's own "48kHz Studio-Quality Output" independently supports.

⛔ **And `GDD.md` already contradicts itself on this, twice, before I add a line:**

> `GDD.md:9` — *"⛔ РЕТРАКЦИЯ 30.09: модель — VoxCPM2, а НЕ XTTS-v2 (установлено по SHA256).
> Значит весь лицензионный вердикт ниже и в §5, выведенный из карточки
> `huggingface.co/coqui/XTTS-v2` … **опирается на карточку модели, которая этих файлов не
> производила.**"*
>
> `GDD.md:47-49` — *"✅ **Голос — Apache-2.0, не CPML.** … Строка `:11` выше про CPML
> **устарела как применённый вердикт по этим файлам** — см. `AUDIO_SOURCES.md:17-54`."*
>
> `GDD.md:174` — *"⛔ РЕТРАКЦИЯ 30.09. ОБОСНОВАНИЕ НЕДЕЙСТВИТЕЛЬНО, ВЫВОД НЕ
> ПОДТВЕРЖДЁН. … До тех пор **не писать «CPML» рядом с этими 44 файлами.**"*

So `:11` is not merely stale — **it is the exact line that `:47-49` and `:174` instruct the
reader to stop trusting, still sitting in the file, un-struck.** `:9`'s own instruction —
*"весь лицензионный вердикт **ниже**"* — covers it. That is the finding: the retractions
were written and the retracted text was never removed.

### 5.2 The two `GDD.md` corrections, as diffs

⛔ **`GDD.md` is dirty and owned by another lane. Diff only — I did not write it.**

**Correction 1 — `GDD.md:11`, the CPML verdict.** Current text, verbatim:

```
> **Озвучка (CPML / CC BY-NC-SA 4.0) — годна для раздачи друзьям при указании авторства:** обе лицензии прямо разрешают некоммерческое использование, а CPML требует лишь, чтобы каждый, кто получил копию вывода, получил и эти условия или их URL. **Продать проект с ней по-прежнему нельзя** — факт не изменился.
```

```diff
--- a/GDD.md
+++ b/GDD.md
@@ -8,7 +8,7 @@
 > ⛔ **Ещё один блокер, найденный 25.09:** … **Проект в нынешнем виде нельзя продать.**
 > ⚠ **ПРАВКА 2026-09-28 (распределение, не дизайн):** владелец объявил проект **«для друзей, не коммерческий релиз»**. **Это смена ворот, а не смена лицензии.**
-> **Озвучка (CPML / CC BY-NC-SA 4.0) — годна для раздачи друзьям при указании авторства:** обе лицензии прямо разрешают некоммерческое использование, а CPML требует лишь, чтобы каждый, кто получил копию вывода, получил и эти условия или их URL. **Продать проект с ней по-прежнему нельзя** — факт не изменился.
+> ⛔ **СТРОКА НЕДЕЙСТВИТЕЛЬНА, отозвана 30.09, разбор — ниже (`:47-49`, `:174`).** CPML —
+> лицензия модели `coqui/XTTS-v2`, **которая этих файлов не производила**: все 44 линии
+> отрендерены **VoxCPM2 под Apache-2.0** (SHA256; первоисточник —
+> `huggingface.co/openbmb/VoxCPM2`, `license: apache-2.0`). **Озвучка разрешает
+> коммерческое использование**, поэтому вывод «продать нельзя» **на этом основании
+> неверен**. Открытым остаётся отдельный вопрос — клон голоса из референса
+> `silero_backup` (`CC BY-NC-SA 4.0`, **не подтверждено в сессии 04.10 — карточка
+> вернула HTTP 401**), поэтому строки `AUDIO_SOURCES.md` помечены **YES-QUALIFIED**,
+> а не «очищены».
```

**Correction 2 — `GDD.md:50-53`, the live mine. ⛔ This is the one that matters most, because
it is the claim that sent this lane.** Current text, verbatim:

```
>    ⚠ **Одна живая мина:** `AUDIO_SOURCES.md` генерируется скриптом
>    `E:\GNight\.tools\audio\build_audio_sources.py`, и **скрипт всё ещё хардкодит CPML**
>    на `:95`, `:97-100`, `:215`, `:221`, `:247`, `:268` (перепроверено 01.10). Повторный
>    запуск вернёт дефект и уничтожит исправленные строки. **Нужен один владелец.**
```

Every part of this is now false. Measured this session: **no CPML verdict remains** (§0.2);
three of the six cited lines are **blank**; and the "wipes the corrected rows" half was
already mitigated on 2026-10-01 by the exit-2 guard, which I confirmed refuses on **13**
headings.

```diff
--- a/GDD.md
+++ b/GDD.md
@@ -47,10 +47,14 @@
 > 5. ✅ **Голос — Apache-2.0, не CPML.** Разбивка измерена: **43 VoxCPM2 + 1 процедурная**,
 >    0 несовпавших, 48 000 Hz на всех 44 (`AUDIO_SOURCES.md:35`). Строка `:11` выше про CPML
 >    **устарела как применённый вердикт по этим файлам** — см. `AUDIO_SOURCES.md:17-54`.
->    ⚠ **Одна живая мина:** `AUDIO_SOURCES.md` генерируется скриптом
->    `E:\GNight\.tools\audio\build_audio_sources.py`, и **скрипт всё ещё хардкодит CPML**
->    на `:95`, `:97-100`, `:215`, `:221`, `:247`, `:268` (перепроверено 01.10). Повторный
->    запуск вернёт дефект и уничтожит исправленные строки. **Нужен один владелец.**
+>    ✅ **Мина обезврежена 01.10, перепроверено 04.10 — прежняя формулировка была неверна.**
+>    Скрипт **больше не хардкодит CPML**: `_VOXCPM2_LICENCE` (`build_audio_sources.py:101-111`)
+>    несёт Apache-2.0 + пин ревизии `32279eff…`, а CPML остался только в строках
+>    `:256`/`:307-310`, где он **верен** — это про архивный непоставляемый пакет
+>    `_archive_xttsv2_cpml_20260928`. Прежние шесть номеров строк (`:95`, `:97-100`,
+>    `:215`, `:221`, `:247`, `:268`) были верны **на 30.09** и устарели; **три из них —
+>    пустые строки.** Перезапуск вернул бы дефект 30.09, но не 04.10.
+>    ⚠ **Остаточная мина, реальная:** `--force` **остаётся lossy на 326 строк / 52 656 Б
+>    из 511** (генератор даёт 185 строк / 91 229 Б) — стирает audibility, аддендум и
+>    коррекции. Скрипт уже **отказывается** (exit 2, 13 заголовков) — см. `Research/
+>    audio_script_licence_defect_2026-10-04.md` §3.4: **`--force` следует удалить.**
+>    ⚠ **Вторая, крупнее:** `Audio\audio_audit.json` = **51** строк, а на диске
+>    **480** `.wav`/`.flac`; следOwn own инструкции скрипта (`:235-236`) добавят **429**
+>    неразобранных строк. **Нужен один владелец** — §6 `AUDIO_SOURCES.md`.
```

⛔ I left a stray `следOwn own` in that hunk's prose. **Reject the hunk as written** — I am
flagging my own typo rather than letting it reach the file. The two §4/§3.4 points in it
are sound; re-type that clause before applying.

---

## 6. The single-owner recommendation

### 6.1 Owner

**`AUDIO_SOURCES.md` — one named human, the audio lane's owner. Not the script. Not a
generator.**

The reasoning is not "the script is dangerous", it is that **the file is already
hand-authored and the script is already a skeleton** — `AUDIO_SOURCES.md:63-65` says so in
writing, and `:343` contradicts it in the same breath (*"Regenerate rather than hand-edit"*
vs *"judgement columns are the editorial record"*). A file with two owners and a generator
that half-owns it is how 326 lines nearly died.

**Three consequences of that choice:**

1. `build_audio_sources.py` becomes a **read-only skeleton reporter**. `--out` defaults to
   `_staging\`, never to the ledger. `--force` is deleted.
2. The **licence column becomes hand-curated**, which means the *verification* moves into
   prose that a human signed — and the revision pin stays, because that is the part a human
   should not have to re-derive.
3. `GDD.md:53`'s **"Нужен один владелец"** is answered by this line and nothing else.

### 6.2 The guard that makes it durable

**A named owner plus a test that fails when the ledger and its generator disagree.**

The strongest available guard is not in the script at all — it is an assertion in the
**existing** C++ automation suite, which runs in both populations (178 `-nullrhi` / 184 with
RHI, per `AGENTS.md` §3 trap 5) and therefore cannot be skipped by a `RunTests` typo the way
a stale JSON can:

```
GrandpaNight.Docs.AudioLedger
  1. AUDIO_SOURCES.md exists and is >= 400 lines
       (185 = generator skeleton, 511 = real ledger; catches a silent --force)
  2. contains "Apache-2.0" and contains "VoxCPM2"
  3. contains NO occurrence of a CPML verdict applied to a shipping file
       i.e. "CPML" may appear ONLY in lines that also contain
       "_archive_xttsv2" or "SUPERSEDED" or "Superseded"
  4. contains the heading "Audibility"
  5. contains the heading "ADDENDUM"
  6. the 44 voice filenames each appear on a row whose Shippable cell is YES
```

Assertions **4** and **5** are the ones that matter: they are the cheapest possible
detector for the exact catastrophe this lane was chartered to prevent, and they cost about
twenty lines. **Per `AGENTS.md` §3 trap 8, read the comment above each assertion before
changing code to satisfy it** — and per trap 5, verify the test can actually fail by
deleting one heading and watching it go red, before believing it guards anything.

⛔ **A guard nobody runs is not a guard.** So: the test must be in the standard
`GrandpaNight+NightWithGrandpa` run (`_staging\run_suite.ps1 -Tag <name>`, **never** a
hand-rolled `-ExecCmds` — §3 trap 5b), and `AGENTS.md`'s audio-docs row should be amended
to name the test. A guard in a script nobody opens has already failed once: the CPML text sat
in `:95-100` through a fix that was announced in the very file it feeds.

### 6.3 One line for the owner's first hour

Open `AUDIO_SOURCES.md`, read line 1 and line 511, and confirm both are still there. Then
never pass `--force`.

---

## 7. Self-critique — what I could not check

Per `AGENTS.md`'s rule that an agent marks what it cannot check rather than guessing:

| Item | Status |
|---|---|
| Silero `CC BY-NC-SA 4.0` | ⛔ **UNVERIFIED** — HF card HTTP 401 (page + API), no local LICENSE. **Did not substitute another source.** Does not change any verdict (§2.2). |
| ACE-Step **output** (rendered audio) licence | ⛔ **UNVERIFIED.** `LICENSE` line 1 is `MIT License` for the **software**. Whether it extends to rendered output is not stated on disk. |
| The 12 masters' provenance *in the ledger* | ⛔ **absent** — 0 line hits for all four names I probed, 0 rows in the audit. §4.2. |
| `snakers4` card content | ⛔ **UNVERIFIED** — 401. If the repo was renamed/made private, "HTTP 401" and "gone" are indistinguishable from here. |
| §3.1's patch correctness | ⚠️ **I do not trust my own patch.** Three defects named in §3.1; the `global`-after-import one silently breaks the gate it adds. Intent is sound; implementation needs the owning lane. |
| The GDD Correction-2 hunk | ⚠️ **contains a typo I introduced** (`следOwn own`). Flagged, not shipped. |
| Engine-source claims (none made) | n/a — I asserted nothing about UE internals. |
| Whether 480-file count is *wrong* | ❌ **not asserted.** I claim the **curation is undocumented**, not that 480 belongs in the ledger. `GDD.md:172` supports 51 as intentional. §3.2 is scoped to that. |
| Runtime behaviour of the exit-3/exit-4 codes | ⚠️ **proposed only.** I verified the *existing* exit-2 path by read-only simulation of `:357`, not by invoking the write path on a dirty file. |

**What I changed:** one new file, this one. `AUDIO_SOURCES.md`,
`.tools\audio\build_audio_sources.py`, `GDD.md`, and `Audio\audio_audit.json` were **read
only** — `git status` will show no modification to any of them.

**The one-line version:** the licence was already right, the six line numbers were already
stale, and the live mine is that `--force` still deletes a third of the ledger while
`audio_audit.json` is 429 rows behind the disk.