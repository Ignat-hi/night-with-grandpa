# w17 cloth fix lane — receipt

Date: 2026-12-08. Lane: source-fix, NO BUILD, NO EDITOR, no git ops.
Closes the findings in `_staging/roadmap/cloth_review_four_questions_2026-12-08.md` (Q1 caveat,
Q2 defect, Q3 finding, Q4 comment).
Files written (only these two): `Source/GrandpaNight/Tests/GNClothAssetTests.cpp`,
`Source/GrandpaNight/GNClothCollectionAuthor.cpp`.
Final diffstat (`git diff --stat`, this session): tests `246 insertions(+), 40 deletions(-)`;
author `3 +-` (one comment line replaced by two). `git diff -U0 | grep '^@@'` lists hunks only
in the five intended regions (counts block, tripwire, presence checks, generator path, Q1
comment) plus the author comment; no other region of either file differs.

> Every quoted "was" line below was re-read in this session before editing; every "now" pointer
> is a line number re-measured after the edit. The C++ was NOT compiled in this lane — see
> UNVERIFIED at the bottom. The algorithm check below is a Python mirror, not an execution of
> the compiled test.

---

## 1. Q2 DEFECT — the layout tripwire was file-global

Was (`GNClothAssetTests.cpp:1301-1329`, pre-edit):

```cpp
			{
				const TCHAR* const TripwireAxis[3] = { TEXT("x"), TEXT("y"), TEXT("z") };
				TArray<FString> Lines;
				Raw.ParseIntoArrayLines(Lines, /*bCullEmpty*/ false);
				for (const TCHAR* Axis : TripwireAxis)
				{
					const FString Head = FString::Printf(TEXT("\"%s\": ["), Axis);
					for (const FString& Line : Lines)
					{
						const FString Trimmed = Line.TrimStartAndEnd();
						if (!Trimmed.StartsWith(Head))
						{
							continue;
						}
						const FString Tail = Trimmed.Mid(Head.Len()).TrimStartAndEnd();
						if (!Tail.IsEmpty() && Tail[0] != TEXT(']'))
						{
							AddError(...);
						}
					}
				}
			}
```

The loop scanned the WHOLE FILE. The sidecar carries two objects with the key shape
`"x": [` — `bounds_m` (sidecar `:40-53`) and `bounds_cm_predicted` (`:54-67`) — so a compact
reformat of `bounds_m`, an object the numeric gate never reads, turned the test red with a
message that called the change harmless.

Now (`GNClothAssetTests.cpp:1389-`): the scan is anchored to the `bounds_cm_predicted` object.
The raw text is searched for the key (`:1402` `KeyAt`), the first `{` after it is brace-matched
to its closing `}`, skipping string literals so a brace in a `note` cannot close it early, and
the per-axis scan runs only inside `Raw.Mid(ObjectBegin, ObjectEnd - ObjectBegin)`. The
per-axis check keeps the original semantics (content after `[` on the same line, other than
`]`, means the generator re-minified). If the object cannot be located the test fails loudly
(`:1443`) instead of passing blind, because the JSON above parsed.

## 2. Q2 DEFECT — `Raw.Contains` layout-exact strings

Was (`GNClothAssetTests.cpp:1338-1355`, pre-edit):

```cpp
	if (!Raw.Contains(TEXT("\"fully_pinned\"")))
	{ ... }
	if (!Raw.Contains(TEXT("AUTHORED IN-PROJECT")))
	{ ... }
	if (!Raw.Contains(TEXT("\"nonmanifold_edges\": 0")))
	{
		AddError(TEXT("the sheet reports non-manifold edges. ..."));
	}
```

`"nonmanifold_edges": 0` is satisfied only by today's exact spacing; `"nonmanifold_edges":0`
or `0.0` named a SHEET defect for a formatting change. `fully_pinned` and the licence phrase
were whole-file substring presence checks with the same reformat and false-green exposure.

Now (`GNClothAssetTests.cpp:1496-1560`): all three are read through the parsed JSON, inside
`if (Root.IsValid())` (a parse failure has already failed the test above, so these do not
cascade):

- `:1510` `fully_pinned` is read numerically (`TryGetNumberField`) and REPORTED (`AddInfo`,
  `:1518`), not asserted against the asset: the sidecar counts exact zeros while the asset's
  `kinematic=` counter admits pin-ramp vertices — different quantities (review cross-cutting
  note), so asserting equality would invent a defect.
- `:1528` `licence` is read as a string field; `:1534` its `AUTHORED IN-PROJECT` phrase is
  checked inside THAT field, not anywhere in the file.
- `:1539` `nonmanifold_edges` is read numerically; non-zero fails with the count printed, and
  a MISSING field is a separate message (`:1542`) because "absent" and "non-zero" are
  different facts.
- The `is_chaos_cloth_asset` check stays a raw substring deliberately: it asserts ABSENCE of a
  key name, which a reformat cannot fake.

## 3. Q3 FINDING — sidecar `counts.*` were comments, never asserted

Was: `counts.verts_used` / `counts.tris` appeared only in comments
(`GNClothAssetTests.cpp:1890-1893`, `:1937-1940`, `:2418`, `:2430`, pre-edit pointers).

Now (`GNClothAssetTests.cpp:1097-`): after a successful parse, the sidecar's `counts` object is
read (`TryGetObjectField`) and `verts_used` / `tris` (`:1124`) are compared against the LIVE
asset's `GetNumSimVertices2D()` / `GetNumSimFaces()` summed over `ConstColls` (`:1147-1151`,
same facade pattern the render test uses at `:2044-2045`). Reported at `:1154`; mismatches fail
with which side disagrees (`:1165` verts, `:1176` tris). Zero asset topology is an explicit
error (`:1158`), so the comparison cannot pass over nothing. This closes the "source, sidecar
and import all agree" claim from the other end: the author already cross-checks the sidecar
against the FBX's declared counts (`GNClothCollectionAuthor.cpp:5226-5247`).

Also fixed, same finding's close-out list: the generator path at
`GNClothAssetTests.cpp:1936` was `_staging/gen_cloak_cloth_sim_from_cape.py`; the file is
`_staging/geo/gen_cloak_cloth_sim_from_cape.py` (`ls` this session: exists, 34 171 B; the
`_staging/` one does not). Corrected at `:2135` (post-edit line).

## 4. Q4 FINDING — mislabeled `#endif`

Was (`GNClothCollectionAuthor.cpp:7233`):

```cpp
#endif // WITH_EDITOR
```

It actually closes the INNER `#if !WITH_EDITOR` opened at `:6703` (whose `#else` at `:6713`
opens the editor body); the function's closing brace is the next line. The file-level
`#if WITH_EDITOR` from `:6070` is closed at `:7497`.

Now (`GNClothCollectionAuthor.cpp:7233-7234`):

```cpp
#endif // !WITH_EDITOR -- closes the INNER guard (opened at the top of this function); the
       // outer #if WITH_EDITOR is the file-level one, closed after the SHIPPING stub section.
```

Comment-only; no preprocessor change, so with either value of `WITH_EDITOR` the compiled set
is byte-identical.

## 5. Q1 CAVEAT — the "tracked=0 means broken mapping" prose

Was (`GNClothAssetTests.cpp:3134-3140`, pre-edit): the kinematic-follow comment claimed that
if NONE of the particles track the walk, "even the bone-follow is broken
(mapping/reference-frame fault)", and that ~256 particles should "track the body 1:1".

The measured truth contradicts it: the instance read is pre-transform /
reference-bone-local, so actor translation (0 .. +149 cm at the walk peak) never moves a
sampled position, and a healthy sheet reads `follow: tracked=0 frozen=5198 of 5198`
(`_staging/testrun_w9_final2_nullrhi.log.copy:3960`, verified this session). The counters are
`AddInfo` only (`:3423-3425` pre-edit).

Now (`GNClothAssetTests.cpp:3333-3345`): the comment states the frame, the live reading, why 0
is EXPECTED, and what the counters actually measure (sim-frame motion between T=0 and T=450;
>100 cm = flung, <10 cm = at rest; nothing gated). No code change.

---

## Sabotage recipes (for the build lane; one-line change, revert after)

The sidecar is data, not code: run each against the live file or a copy of the test tree, then
revert the one line. Expected reds name the message the new assertion emits.

| # | Sabotage | Expected |
|---|---|---|
| S1 | `_staging/geo/GN_CloakCloth_sim.pin.json:27` `"verts_used": 5198` -> `5197` | `GrandpaNight.Cloth.SimSheetProvenance` FAIL, `counts.verts_used=5197 ... has 5198 vertices` |
| S2 | sidecar `:28` `"tris": 9258` -> `9257` | FAIL, `counts.tris=9257 ... has 9258 faces` |
| S3 | sidecar `:32` `"nonmanifold_edges": 0` -> `1` | FAIL, `the sheet reports 1 non-manifold edge(s)` |
| S4 | sidecar `:33` delete `"fully_pinned": 1419,` | FAIL, `no numeric fully_pinned count` |
| S5 | sidecar `:73` `AUTHORED IN-PROJECT` -> `AUTHORED ELSEWHERE` | FAIL, `licence no longer records AUTHORED IN-PROJECT` |
| S6 (intent preserved) | sidecar `:55-58` reformat `"x": [` + newline values to `"x": [-54.713100000000004, 53.799],` on ONE line | FAIL, compact form inside `bounds_cm_predicted` (tripwire must still fire on its own object) |
| S7 (defect closed — must stay GREEN) | sidecar `:41-44` (`bounds_m.x`) compacted the same way | PASS; under the pre-fix file-global scanner this was a FALSE RED (mirror-measured below) |

S1-S3 cover the new assertions; S4/S5 cover the converted presence checks; S6/S7 are the
control pair for the Q2 scope fix. Q1 and Q4 are comment-only — nothing to sabotage; their
check is compile + the existing suite staying at the same counts.

## Verification evidence gathered in this lane (no build)

Algorithm mirror (Python, exact port of the old and new C++ scan logic, run on the live sidecar
and its mutations; this validates the DATA shape and the algorithm, NOT the compiled C++):

```
live        old=[] new=[]
bounds_m    old=['x'] new=[]            <- Q2 false positive: old red, new green (S7)
bounds_cm   old=['x'] new=['x']         <- tripwire intent preserved (S6)
minified    old=[] new=['x','y','z']    <- old missed full minification; new catches it
counts verts_used=5198 tris=9258 nonmanifold=0 fully_pinned=1419 licence_ok=True
reformat-nonmanifold numeric still: 0   <- Q2 false positive closed for the numeric read
```

Live receipts quoted (all re-read this session, not inherited):

- `_staging/testrun_w9_final2_nullrhi.log.copy:3859`
  `render patterns=1  render verts=5198  render faces=9258  (sim2D=5198  simFaces=9258)` —
  the asset-side values the new counts assertion will compare against the sidecar's 5198/9258.
- `_staging/testrun_w9_final2_nullrhi.log.copy:3960`
  `follow: tracked=0 frozen=5198 of 5198 (T=0 -> T=450, actor +149cm at the walk peak)` — the
  Q1 measured truth.
- `_staging/testrun_w99e1_nullrhi.log.copy:3848` and `:3950` — same pair one build earlier.
- Sidecar `_staging/geo/GN_CloakCloth_sim.pin.json` `:26-33`, `:40-67`, `:73` — the values
  and both `"x": [` objects, verified by numbered read.
- `Source/GrandpaNight/GNClothCollectionAuthor.cpp:5226-5247` — the author's sidecar-vs-FBX
  declared-counts cross-check referenced by the new comment.

Compile-risk precedents checked in-tree (inspection, not a build): the 4-argument
`FString::Find(SubStr, ESearchCase, ESearchDir, StartPosition)` shape is already used at
`Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp:313` and declared at
`Engine/Source/Runtime/Core/Public/Containers/UnrealString.h.inl:1116`; `TryGetObjectField` /
`TryGetNumberField` / `TryGetStringField` are declared at
`Engine/Source/Runtime/Json/Public/Dom/JsonObject.h:507/:417/:450` and the first two already
have call sites in this test; the `FCollectionClothConstFacade` count reads mirror
`:2044-2045`; `FString::Mid(int32, int32)` is `UnrealString.h.inl:1025`; `FString::operator[]`
and `INDEX_NONE` are Core and already used in the pre-edit tripwire itself. Two inspection
catches made IN this lane, both now correct: `FJsonObject` has NO `IsValid()` (the guard is
`CountsObj->IsValid()`, i.e. `TSharedPtr::IsValid`, mirroring the existing `Predicted->IsValid()`
at `:1186`), and `FMath::RoundToInt(double)` returns **int64** in UE 5.9
(`GenericPlatformMath.h:325`), so the four calls use `FMath::RoundToInt32(double)`
(`GenericPlatformMath.h:311`, returns int32) — the first draft would not have compiled cleanly.

## UNVERIFIED

- The C++ is NOT compiled: this lane is NO BUILD. Compile and suite execution belong to the
  build lane; expected suite outcome is unchanged counts (all edits are test-side or comments).
- The Python mirror executes the algorithm on the sidecar text, not the compiled test. If the
  compiled behaviour differs from the mirror, the mirror is the thing to distrust first.
- S1-S7 are RECIPES, not executed here (they need a build to red/green). The S7 false-red was
  reproduced with the mirror on the real file, which is the same data the test reads.
