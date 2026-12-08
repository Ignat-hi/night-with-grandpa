# Cloth review — the four open questions (read-only lane)

Date: 2026-12-08. Lane: read-only source review. No build, no editor, no UBT, no writes outside this file.
Tree reviewed: working tree at HEAD `b0cb55e` plus the uncommitted diffs that touch these files —
`git diff --stat` for the two sources is `GNClothCollectionAuthor.cpp` 11 lines (+8/−3, an include and
an `-Wloop-analysis` loop-shape fix) and `Tests/GNClothAssetTests.cpp` 1 line (+1 include);
`Content/GN_Character/CA_GN_Cloak.uasset` is the E1 constraint repair (1 406 888 B, mtime 2026-12-07 11:52).
Every `file:line` below was re-read in this session. Live receipts quoted are the two 2026-12-07 suite runs:
`_staging/testrun_w9_final2_nullrhi.log.copy` (12:40, DEFEND final tree) and
`_staging/testrun_w99e1_nullrhi.log.copy` (06:55, post-E1). All four cloth tests are `Result={Success}`
in both runs (`w9_final2:3857` RenderMesh, `:3875` SimConstraints, `:3897` SimSheetProvenance, `:3925`
SimStaysFiniteAndSeated; same four at `w99e1:3846/3864/3914`).

---

## 1. Bounds computation — VERDICT: CORRECT

Test: `FGNClothSimStaysFiniteAndSeatedTest::RunTest`, path `GrandpaNight.Cloth.SimStaysFiniteAndSeated`
(`Source/GrandpaNight/Tests/GNClothAssetTests.cpp:2613-2615`, function opens `:2617`).

Where the span is computed (canonical 600-tick loop, sample every 10th tick):

- `GNClothAssetTests.cpp:3213` `FBox Box(ForceInit);`
- `:3214-3216` iterates **every entry** of the `TMap<int32, FClothSimulData>` returned by
  `AppendSimulationData`, and every `FVector3f` in each entry's `Positions` — so the vertex set is
  every simulated particle of every LOD the instance wrote back, not a subset.
- `:3219-3223` non-finite positions are skipped and counted (`BadFinite`), never added to the box.
- `:3225` `Box += FVector(P);`
- `:3315` the span is only computed `if (FiniteN > 0)`; `:3317` `const float Span = Box.GetSize().Size();`
  (AABB diagonal, UE units = cm).
- `:3324-3341` still-half (`T<300`) and walk-half (`T>=300`) worsts tracked separately.
- `:3352-3355` `if (Span > 400.f) { ++BadBounds; }`.

The "default extent / empty array silently matching nothing" class **does not occur here**:

- `FBox(ForceInit)` is *invalid with zero extent*, not a zero box that a point is merged into:
  `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Public\Math\Box.h:80-86` (`IsValid(0)`), and
  `Box.h:717-736` shows `operator+=` on an invalid box **seats** `Min = Max = Other` before setting
  `IsValid = 1`. The origin is never implicitly included.
- An empty read is caught, not counted as a sample: `N == 0` -> `EmptySamples` (`:3228-3232`) and the
  gate `Samples == 60 && EmptySamples == 0` (`:3853-3857`) fails the test.
- An all-non-finite read skips the span but is caught by `BadFinite == 0` (`:3863-3867`). A green run
  therefore cannot be a run over nothing.

The demoted "non-gating diagnostic" prints what it claims, and it is genuinely not gated:
`GNClothAssetTests.cpp:3899-3901` —
`"span diagnostic (NOT a gate, see comment): BadBounds=%d/%d worst_span=%.1fcm still=%.1fcm walk=%.1fcm bar=400cm"`.
No `TestTrue` references `WorstSpanCm`/`BadBounds`; the five gates are `:3853-3877`. Live receipt is
self-consistent: `w9_final2:3961` `sim samples=60/60 worst_span=200.5cm still=196.2cm walk=200.5cm
moved=8.1cm nonfinite=0 overbounds=0 empty=0 ...` and `:3992` `span diagnostic (NOT a gate, see comment):
BadBounds=0/60 worst_span=200.5cm ...` (same pair at `w99e1:3950/3981`). The 400 cm `BadBounds` counter on
`:3352` matches the `bar=400cm` the line prints.

Reference frame: the instance read is **pre-transform / reference-bone-local** (the test's own comment,
`:3126-3131`), and the span is an intra-frame particle extent, not an actor/world distance. That is safe
here because the fixture never rotates the actor or drives an animation (actor is translated ±1 cm/tick
only, `:3179-3180`), so the frame is constant across samples and the span is comparable across time.

One stale claim adjacent to this path, **not** in the span computation: `:3134-3140` says `tracked=0` would
mean "even the bone-follow is broken", but the live run prints `follow: tracked=0 frozen=5198 of 5198`
(`w9_final2:3960`) because a reference-bone-local read cannot move when the actor only translates. The
counters are `AddInfo` only (`:3423-3425`), so nothing is gated on that claim; the phrase is stale, the
data is not.

What would close it: nothing for the span path — it is measured, guarded, and green. Optional cleanup:
rewrite `:3134-3140` to state the measured fact (pre-transform frame makes `tracked=0` expected), or drop
the follow counters.

---

## 2. Sidecar line-scanner false-positive risk — VERDICT: DEFECT (low; currently no wrong result on the shipped pair)

The result-bearing reads are **not** line-based. The sidecar is loaded whole (`GNClothAssetTests.cpp:1053-1055`),
a missing file is a loud failure (`:1057-1063`), and it is parsed with `FJsonSerializer` (`:1086-1094`);
bounds are then compared as numbers at 0.5 cm tolerance (`:1190-1224`). The only line scanner is the
layout tripwire (`:1301-1329`):

```cpp
:1303    TArray<FString> Lines;
:1304    Raw.ParseIntoArrayLines(Lines, /*bCullEmpty*/ false);
:1307    const FString Head = FString::Printf(TEXT("\"%s\": ["), Axis);
:1311    if (!Trimmed.StartsWith(Head)) { continue; }
:1315    const FString Tail = Trimmed.Mid(Head.Len()).TrimStartAndEnd();
:1316    if (!Tail.IsEmpty() && Tail[0] != TEXT(']')) { AddError(...); }
```

Concrete false-positive paths, measured against the live sidecar
`_staging/geo/GN_CloakCloth_sim.pin.json` (744 696 B, mtime 2026-11-22 17:05):

1. **The tripwire is file-global, and the sidecar has two matching objects.** `"x": [` occurs at
   sidecar `:41` (`bounds_m`, object `:40-53`) and `:55` (`bounds_cm_predicted`, object `:54-67`). The
   loop has no object scoping, so a compact reformat of **`bounds_m`** — the object the numeric gate never
   reads — adds an error at `:1318-1325` and fails the test, while its own message says the change is
   "harmless". A test can be turned red by a formatting change in an unrelated field.
2. **Two of the `Raw.Contains` checks are layout-exact strings, not parsed values.**
   `:1351` `if (!Raw.Contains(TEXT("\"nonmanifold_edges\": 0")))` is present today only because the
   generator emits `"nonmanifold_edges": 0,` (sidecar `:32`). A reformat to `"nonmanifold_edges":0` or
   `0.0` would fail with the message "the sheet reports non-manifold edges" (`:1353-1354`) — the wrong
   cause, since the sheet would be fine. `:1342` `Raw.Contains(TEXT("AUTHORED IN-PROJECT"))` is satisfied
   by the `licence` string (sidecar `:73`); `:1338` requires only the literal `"fully_pinned"`, which is a
   key at sidecar `:33` (`1419`). These are **presence** checks on a 745 KB whole-file substring, so a
   phrase in an unrelated `note` field would also satisfy them (the file already carries prose `note`
   fields, e.g. `:21`/`:29`) — a hypothetical future false-green, not a current one.
3. `.Matches` / regex class of bug: **absent**. No regex is used anywhere in this test; `FString::Contains`
   is a literal substring and `ParseIntoArrayLines` returns real line strings. The project's
   `Select-String -AllMatches` failure mode has no counterpart here.
4. Stale file: the path is fixed and unhashed, but the asset-vs-sidecar bounds comparison is a real
   cross-check and it passes to the last printed digit today — live readback
   `asset sim bounds from 5198 vertices: x -54.7131..53.7990 y -35.3557..28.3854 z 12.7282..144.0021 cm`
   (`w9_final2:3899`) against sidecar `:55-66` `-54.713100000000004 … 144.0021`. A stale sidecar from a
   different sheet would fail. **What no test checks** are the sidecar `counts.verts_used`/`counts.tris`
   (grep over `Source/GrandpaNight/Tests` finds them only in comments `:1890-1893`, `:1937-1940`,
   `:2418`, `:2430`) — see question 3.

The author's scanner, `GNClothCollectionAuthor.cpp:4786-4844` `SheetReadFbxNode`, is also line-based and is
guarded more tightly: the header must **start** with `"<Key>: *"` after trim (`:4788-4795`), the next
physical line must contain `a:` (`:4814`), every token is `IsNumeric`-gated and malformed tokens are
counted and fatal (`:4828-4840`, reported at `:5042-5051`), and the declared count is cross-checked against
the sidecar's independent count (`:5206-5247`). A comment line containing `a:` could be taken as a payload,
but then the parsed-count and malformed gates refuse loudly; no path was found that yields a wrong value
silently.

What would close it: scope the tripwire to `bounds_cm_predicted` (or demote it to `AddInfo`); replace
`Raw.Contains("\"nonmanifold_edges\": 0")` with a numeric read of the field; read `licence` and
`fully_pinned` through the JSON objects (`SheetJsonStr`/`SheetJsonInt` already exist in the author) instead
of whole-file substrings. Then a reformat cannot flip a verdict in either direction.

---

## 3. Re-pinned `kExpectedRenderVerts/Faces` 5153/9199 -> 5198/9258 — VERDICT: CORRECT

Constants: `GNClothAssetTests.cpp:1947-1948` `kExpectedRenderVerts = 5198; kExpectedRenderFaces = 9258;`
(in `RenderMeshIsPopulatedAndSkinned`, `:1916-1918`).

What they count: the **cloth asset's own sim/render topology**, not the body mesh.
- Sidecar `_staging/geo/GN_CloakCloth_sim.pin.json:27` `"verts_used": 5198`, `:28` `"tris": 9258`
  (and `:25-26` `seg`/`verts_authored` also 5198).
- The derivation table says why render == sim2D here: `GNClothAssetTests.cpp:1883-1895` — `GetNumSimVertices2D`
  feeds `SetNumRenderVertices` with `bSingleRenderPattern=true`, and the collection has zero seams, so
  render vertex *i* is sim vertex *i*.
- The probe numbers in `_staging/unitsfix_probe_before.json` are **a different mesh**: `:310-312` (census
  s0/s1/s2) note `[0 mat=0 tris=3640 verts=1982] [1 mat=1 tris=15376 verts=9439] [2 mat=2 tris=32449
  verts=18186 BOUND]` — the three sections of `GN_Grandpa_v43`, the body. Section 2 is the one bound to
  `CA_GN_Cloak`; its mapping reads `verts=18186 mapping_len=18186 … max_sim_index=5197` (`:312`). A 0-based
  maximum index of 5197 = 5198 sim vertices, which independently corroborates 5198 and exactly matches the
  sidecar and the asset. 9258 is not derivable from the probe; it comes from the sidecar `counts.tris` and
  the live asset's own `GetNumSimFaces()`.

Are they derived-and-checked at test time, or hardcoded with no cross-check? **Checked against the live
asset, yes.** The test reads `F.GetNumRenderVertices()`, `GetNumRenderFaces()`, `GetNumSimVertices2D()`,
`GetNumSimFaces()` from the asset (`:2041-2045`), asserts the contract render==sim2D and
renderFaces==simFaces (`:2400-2413`), and then asserts the constants against the asset's live counts
(`:2415-2426` verts, `:2427-2432` faces). Live receipts agree in both 2026-12-07 runs:
`w9_final2:3859` `render patterns=1 render verts=5198 render faces=9258 (sim2D=5198 simFaces=9258)` and
`w99e1:3848` the same line; `w9_final2:3930` `authored sim bbox ... tris=9258`; the test itself is
`Result={Success}` (`:3857`). The old 5153/9199 pair was the previous, narrower garment; the re-pin is
documented as a change detector at `:1933-1940`, which is the right maintenance for a pair whose job is
"a change to either mesh has to be justified here".

The one thing the test does **not** derive or check: the sidecar's `counts.*` themselves. They appear only
in comments (`:1890-1893`, `:1937-1940`, `:2418`, `:2430`), so the claim "source, sidecar and import all
agree" is prose — the test proves "import agrees with the constants", not "sidecar agrees". The sidecar
counts *are* cross-checked at authoring time against the FBX declared counts
(`GNClothCollectionAuthor.cpp:5226-5247`), which is why the chain holds in practice.

Minor comment defect: `:1936` cites `_staging/gen_cloak_cloth_sim_from_cape.py`; the file is actually
`_staging/geo/gen_cloak_cloth_sim_from_cape.py` (the same test cites it correctly at `:1230`).

What would close it: add one assertion comparing the sidecar `counts.verts_used`/`counts.tris` against
`GetNumSimVertices2D()`/`GetNumSimFaces()` — that makes the "three-way agreement" measured rather than
narrated; fix the `:1936` path.

---

## 4. Does `RebindClothSectionMapping`'s refusal stub compile under `WITH_EDITOR=0`? — VERDICT: CORRECT (source analysis definitive; empirical build evidence pending the w-build receipt)

There are two refusal stubs; only one is compiled in Shipping.

**(a) The dead inner stub**, inside the editor-region function that opens at `GNClothCollectionAuthor.cpp:6695`:

```cpp
:6703  #if !WITH_EDITOR
:6704      // The mapping lives on FSkeletalMeshLODModel / FSkelMeshSection, both WITH_EDITORONLY_DATA.
...
:6707      Empty(R, TEXT("editor_only"),
:6708          TEXT("RebindClothSectionMapping is an AUTHORING operation: ClothMappingDataLODs lives on "
:6709               "FSkelMeshSection (WITH_EDITORONLY_DATA). Run it in the editor; the mapping it writes "
:6710               "is saved INTO the mesh and needs no editor at runtime."));
:6711      R.bPassed = false;
:6712      return R;
:6713  #else
```

This block is **nested inside** the file-level `#if WITH_EDITOR` at `:6070`, so it is never compiled in
either configuration: in an editor build `#if !WITH_EDITOR` is false (the `#else` editor body at `:6713-7232`
is used), and in Shipping the whole outer block is excluded. It is dead code and harmless.

**(b) The operative Shipping stub**, in the `#else // !WITH_EDITOR -- the SHIPPING stub` at `:7422`
(closing `#endif // WITH_EDITOR` at `:7497`):

```cpp
:7469  FGNClothAuthorResult UGNClothAuthorLibrary::RebindClothSectionMapping(
:7470      const FString& SkeletalMeshPath, const int32 MeshLodIndex, const int32 SectionIndex,
:7471      const bool bSave)
:7472  {
:7473      using namespace GNClothAuthorPrivate;
:7474      FGNClothAuthorResult R;
:7475      R.AssetPath = SkeletalMeshPath;
...
:7486      Fail(R, FString::Printf(
:7487          TEXT("RebindClothSectionMapping is an AUTHORING operation and is compiled out of a "
:7488               "non-editor build: %s LOD %d section %d (save=%d). ClothMappingDataLODs lives on "
:7489               "FSkelMeshSection, which is WITH_EDITORONLY_DATA, so a packaged build cannot "
:7490               "regenerate it. The mapping it writes is saved INTO the mesh and needs no editor at "
:7491               "runtime -- run it in the editor."),
:7492          *SkeletalMeshPath, MeshLodIndex, SectionIndex, bSave ? 1 : 0));
:7493      R.bPassed = false;
:7494      return R;
:7495  }
```

Every symbol the stub uses exists unconditionally:

- `FGNClothAuthorResult` — header `GNClothCollectionAuthor.h:223-234`, outside any guard (the header's
  first `WITH_EDITOR` does not exist; the declarations including `:522-528` are unconditional, which is
  exactly why UHT's thunk needs a definition in every configuration — the stub's own comment `:7476-7485`
  records the LNK2001 that motivated it).
- `GNClothAuthorPrivate` — `.cpp:153`, before the first guard at `:6070`.
- `Fail` — `.cpp:200-205`, unconditional; uses only the result struct, `FString`, and
  `LogGNClothAuthor`, which is defined unconditionally at `.cpp:141`
  (`DEFINE_LOG_CATEGORY_STATIC(LogGNClothAuthor, Log, All);`).
- `FString::Printf` / `TEXT` — Core.

No editor-only type (`FSkeletalMeshModel`, `FSkeletalMeshLODModel`, `FSkelMeshSection`, `SoftVertices`,
`GetImportedModel`) appears in the stub; all of those live only in the `#else` body `:6714-7232`, which
Shipping excludes. The three rendering headers the TU includes unconditionally are internally guarded in
the engine tree, so they are legal in a Shipping TU:
`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Public\Rendering\SkeletalMeshModel.h:5`/`:67`,
`SkeletalMeshLODModel.h:5`/`:643`, `SkeletalMeshRenderData.h:53`/`:67` (all `#if WITH_EDITOR` /
`#if WITH_EDITORONLY_DATA` blocks).

Two maintenance hazards found while tracing the guards, neither affecting the Shipping TU:

- `.cpp:7233` is commented `#endif // WITH_EDITOR` but actually closes the **inner** `#if !WITH_EDITOR`
  opened at `:6703` (the function's closing brace is the next line, `:7234`). The comment is wrong and
  invites a future editor to add a second `#endif` and unbalance the file.
- The dead inner stub `:6703-6712` duplicates the operative stub `:7469-7495`; if the outer guard were ever
  removed it would take over correctly, but as written it is unreachable.

What would close it: the w-build Shipping receipt (link success) is the empirical half; the source-level
answer is already definitive that the stub is inside the `!WITH_EDITOR` branch and references no
`WITH_EDITOR`-only symbol. Also fix the `:7233` comment and either delete the dead inner stub or keep it
with a note that the outer guard makes it unreachable.

---

## Cross-cutting observations (not one of the four verdicts)

- The sidecar's `counts` are the only numbers in play that no test asserts (see Q2/Q3). Nothing else found
  that stores a count in a text file without a cross-check: the author's importer validates FBX declared
  counts against the sidecar, and the test validates the asset against the constants.
- The `fully_pinned` sidecar count (1419, `:33`) is not the same quantity the asset test prints as
  `kinematic=1482` (`_staging/roadmap/e1_cloth_receipt.md:9`, `:77`): the test counts *resolved*
  `MaxDistance < 0.1 cm` (`GNClothAssetTests.cpp:4265-4276`), which admits vertices on the pin ramp, while
  the sidecar counts exact zeros. They are different definitions, not necessarily a drift; no test compares
  them. Marked as an observation, not a defect — settling it needs a read of the sidecar's generator
  semantics, not another run.
- Line-pointer hygiene in these comments is mixed: several `pin.json` pointers are current (`:27`, `:28`,
  `:41-44`, `:55-66`), while `:1936`'s generator path is wrong (see Q3). The sidecar and the asset agree
  today to the last printed digit, so the stale-pointer class here is documentation, not data.
