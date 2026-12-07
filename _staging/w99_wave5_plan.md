# w99 wave 5 — settings fix plan (from V1's audit; launch after B7 reports + wave-4 gate)

**Why gated on B7:** V1's five "config-owned branch" test constructors include
`Tests/GNMenuWidgetTests.cpp:4049`, which B7 owns this wave. Wave 5 must not start until B7
has reported and its file is free.

## S1 — settings lane (single owner)

**Owns:** `Source/GrandpaNight/GNGameUserSettings.cpp`, `GNGameUserSettings.h`,
`Tests/GNReflexRowTests.cpp`, `Tests/GNAudioVolumeTests.cpp` (the two test files in the
config-owned-constructor set that are NOT menu tests), and may add tests to
`GNReflexRowTests.cpp`. **B7's handoff (measured): `GNMenuWidgetTests.cpp:4049` needs no S1
change** — that branch calls `GetDefault<UGNGameUserSettings>()->GetSelectableAAModes()`,
which is gated only by live cvar-registration probes (`IsDLSSAvailable`
`GNGameUserSettings.cpp:982-996`, `IsFSRAvailable` `:998-1001`), never by
`bGNDLSSSurfaceOwned` or any persisted value; S1's changes do not touch registration. The
file is free anyway if a surprise edit turns out to be needed.

**BUG-1 (must fix, orchestrator-verified chain):** a pre-fix `GameUserSettings.ini` (no
`bGNDLSSSurfaceOwned` key) loads **true**, the opposite of the header's `.h:2024-2029` claim
("load as false (config-owned)"). Chain: `UnrealEngine.cpp:17350-17356` SetToDefaults before
LoadSettings; `GameUserSettings.cpp:628` LoadSettings = LoadConfig only; `Obj.cpp:3187-3194`
absent keys keep the current value; `GNGameUserSettings.cpp:3050` SetToDefaults writes true.
Consequence: owner branch `:1546` applies the old stored AA row; unverified
`SetGNCVarInt(Enable=0)` `:1322` over shipped `Enable=1` (`DefaultEngine.ini:480`); RR coerced
off; `SaveConfig` `:1961` persists — the RV02-01 class alive for every existing profile.
**Design requirement:** make absent-key load match the stated design (or re-state the design
in the same change and say why). Decide and DOCUMENT the fresh-profile case separately — the
"Restore Defaults" rationale in the `SetToDefaults` comment block (`:3032-3050`) must not
regress. Preferred test mechanism: replay the engine boot exactly — construct an instance,
call the real `SetToDefaults()`, then `@code LoadConfig(GetClass(), *TempIniPath)`@endcode on a
temp ini WITHOUT the key (and a control WITH both values), asserting the flag and the applied
state. The new test must be able to fail: state which assertion reddens on the current code.

**R2 (fix):** `SetRayReconstruction` latches ownership at `:2189` BEFORE the refusal arms
`:2201/:2209` — move the latch after the refusals so a refused call cannot hand the surface
over (and cannot persist via Config).

**R1 (fix, small):** store the `OnFEngineLoopInitComplete` handle (`:841-845`), guard the
handler (`:848-857`) against `this != GetGameUserSettings()`, and unbind in
`BeginDestroy`/destructor if the class has one. Keep the "not called for commandlets" caveat
in the comment.

**Dead code (clean, per the owner's review protocol — no underscore/comments masking):**
D3 remove the duplicate `r.Lumen.HardwareRayTracing=1` write at `:1810` (reconciliation
guarantees the GI arm already wrote it; keep a comment naming the invariant), D4 drop the
redundant `IsRayReconstructionAvailable()` probe `:1665`, D5 make `AAMethod` computed only
where used. **Do not** touch R3's `bVerify=false` OFF writes — documented deliberate
(`:1313-1317`, `:1666-1669`).

**N1 (small):** add `default:` refusal/log arms to the three enum switches (`:1725-1753`,
`:1785-1812`, `:1863-1884`) so an out-of-range persisted value is a recorded no-write, not
silence.

**Do not:** edit Config/**, Build.cs, or any file outside the owned list. No build/editor/
suite in-lane (static + tests as text). No new files beyond the owned test files.

## E1 — editor lane (cloth), launches ONLY after the S1 build gate is green

**Owns:** UnrealEditor + MCP `:8000`, `Content/GN_Character/CA_GN_Cloak.uasset`, and (only if
the invocation lives there) `Source/GrandpaNight/GNClothCollectionAuthor.*`.

**Target:** the v4 cloak import (`b7f214f`/`fabf85f`/`432b579`/`5a6f09a` lineage) appears to
have replaced the asset w98 authored constraints into, so
`GrandpaNight.Cloth.SimConstraintsAreAuthored` is red again in w99h. Re-run the
`ApplySimulationConstraints` authoring path on the CURRENT asset (the w98 receipt:
`Research/w98_grandpa_artifacts_2026-11-08.md`; pre-fix backup expectation:
`tethers=512 untethered=4074 bad_anchor=256`), save, re-read the asset in the same lane to
prove byte-idempotence on a second run, then STOP.

**Sequence:** editor closed → (build already green from S1's gate; do NOT rebuild while the
editor is open) → launch editor → author + save → verify by re-running the author read-only →
close editor → orchestrator runs the suite (the redis the test must flip). If the authoring
path cannot run headlessly, say what blocks it and stop — do not hand-author
constraints by eye.

**Not E1's:** the `EscapeAndLoseGatesResolveAgainstRealLevels` red — by design, stays.

## Gate order after waves 4+5

1. Wave-4 lanes report (B7 remaining) → orchestrator verification → build gate
   (`_staging/w99_wave4_build.log`) → suite (`run_suite.ps1`).
2. Wave 5: S1 edits → build gate (`w99_wave5_build.log`) → suite → E1 → suite again.
3. Final: ledger closeout; the two by-design reds reduce to ONE
   (`EscapeAndLoseGates…`) once E1 lands; docs updated per evidence.
