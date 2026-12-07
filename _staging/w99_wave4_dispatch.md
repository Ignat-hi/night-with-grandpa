# w99 wave 4 — dispatch (2026-12-07, after the w99h gate)

**Gate status on launch:** wave 3 closed — build `Result: Succeeded` (`w99_wave3_build3.log`),
suite `w99h` 269 found / 267 Success / 2 Fail (both by design:
`Cloth.SimConstraintsAreAuthored`, `EscapeAndLoseGatesResolveAgainstRealLevels`), MISSING 0.

**Roster (file-exclusive; no editor lane in this phase — E1 runs after the wave-4 build gate):**

| Lane | Scope | Files (exclusive) | Source of truth |
|---|---|---|---|
| B7 | The 41 UI/render/loading TEST findings + B13-06 product+test pair together | `Tests/GNMenuWidgetTests.cpp`, `Tests/GNMenuButtonAnimTests.cpp`, `Tests/GNMenuWidgetRenderTests.cpp`, `Tests/GNLoadingScreenTests.cpp`, `Tests/GNMainMenuGateTests.cpp`, `GNMenuSystem.cpp` (NightResult/CloseMenu region only) | `w99_review_RV17.md` H1-H6/M1-M6/L1-L8, `RV25`, `RV21` 1/2/3/10-13, `RV28` 2/3, RV03-F9 test-side strings; B13 finding 06 |
| P1 | Remove the dead DILATE_MOTION_VECTORS shader permutation (B11's deferral) | `Plugins/DLSS/**` | `w99_review_RV29.md` |
| A1 | Audio citation/doc truth: GNSpatialDownmix 5.8 tags + angle label + GetMaxChannels doc; GNAudioDirector "zero PhysicalMaterial assets" | `GNSpatialDownmix.cpp/.h`, `GNAudioDirector.cpp` (comments only) | B15's RV13-20 PARTIAL; AGENTS §2.4 citation rules |
| C1 | RV32 L-18's remaining bullet(s) (Config comment scope only) | `Config/DefaultEngine.ini`, `Config/DefaultDeviceProfiles.ini` | `w99_review_REGISTRY.md` §5 L-18 row |
| W1 | Web verification (mandatory 1/wave) of the wave-3 engine claims | read-only | proxy 127.0.0.1:4444 |
| V1 | Read-only audit of B12's `GNGameUserSettings.cpp/.h` full diff (939 lines): dead code, unreachable branches, SetToDefaults completeness | read-only | the file's own rules |
| V2 | Read-only audit of B10's 20 plugin files against its 28-finding report | read-only | `w99_review_RV29/30/31.md` |

**Rules in force:** static verification only (no build/editor/suite/commit in-lane); denylist
`Config/**` (C1 exception: comment scope), `Plugins/**` (P1 exception), `*.uplugin`,
`NightWithGrandpa.uproject`, `.buildfix/**`, `_staging/*.ps1`; engine citations re-read against
`E:\fortnite\UE_5.9` before use; a citation inherited from a brief is not evidence; report
`file:line` per claim; UNVERIFIED for anything not checked. One build gate + suite gate at the
orchestrator after the lanes report; E1 (editor, cloth re-author) launches only after that gate.

**Sequencing note:** the cloth test `Cloth.SimConstraintsAreAuthored` is one of the two
by-design reds; E1's `CA_GN_Cloak` re-author is the fix, and it must run with the editor closed
build — i.e. after the wave-4 gate, never concurrently with UBT.
