# LTO object count — 1,161 vs 1,162 settled; the last Shipping link takes **1,254** objects

Lane: **read-only** (`E:\GNight`). No build, no editor, no commits. Only write: this file.
Date: **2026-12-07**. Snapshot measured: the last Shipping build, **2026-12-06 19:20–19:26**
(`_staging/w99_build_shipping_1.log`).

## Verdict

- **The link response file was never missing.** It persists at
  `E:\GNight\Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`
  and is **regenerated and overwritten by every link** (and gitignored — `.gitignore:15` `Intermediate/`).
- **1,161 and 1,162 are not two measurements of one corpus.** They are two snapshots of the
  **same file on 2026-10-04**, before and after a rebuild. `BUILD_REPORT.md:1699-1714` records
  the pair explicitly: **1,377 lines / 1,161 `.obj` → 1,378 lines / 1,162 `.obj`**, with project
  objects **11 → 12**. A third same-day snapshot is **1,381 lines / 1,165 `.obj`**, mtime
  **04.10.2026 16:03:48** (`BUILD_REPORT.md:2681`).
- **Measured now, from the Dec 6 file: 1,475 lines, 1,254 unique `.obj`, 129 `.lib` tokens
  (105 unique paths), `/LTCG` once at `:15`.**
- Therefore the roadmap premise — *"genuinely unresolved; needs a link response file"*
  (`docs/ROADMAP.md:252`) — is **false in the missing-artifact sense**. The artifact exists; what
  was missing was re-reading it. The count is a **per-build property** and moves with the target
  graph. 1,161 / 1,162 / 1,165 are history, not candidates for "today's number".

## 1. The artifact

| field | value |
|---|---|
| path | `E:\GNight\Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp` |
| mtime | **Dec 6 19:20** |
| size | **150,427 B** |
| sha256 | `659f7709284d655d690ec784cc7d7e9970a73be2277e871627fed865ac79818b` |
| lines | **1,475** |
| `/LTCG` | **line 15** |
| `/OUT:` | line **1474** `E:/GNight/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` |
| `/PDB:` | line **1475** `E:/GNight/Binaries/Win64/GrandpaNight-Win64-Shipping.pdb` |

It belongs to the last Shipping link, proven by the build log and the binary:

- `_staging\w99_build_shipping_1.log:133` `[82/83] Link [x64] GrandpaNight-Win64-Shipping.exe`
- `:134` `Generating code` · `:135` `Finished generating code` (LTCG codegen)
- `:139` `Output binary: E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe`
- `:141` `Result: Succeeded`
- `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` — **190,835,712 B, Dec 6 19:26** (same mtime as
  the log). Note this is **not** the 180,968,960 B / 2026-11-22 figure in `AGENTS.md` §4; the
  5.9-era build is a different binary.

No other Shipping link rsp exists: `find E:/GNight/Intermediate -name '*Shipping*.exe.rsp'` →
exactly this one, and a repo-wide find for `*GrandpaNight-Win64-Shipping*.rsp*` outside
`Intermediate/` → no output. No backup of an older snapshot survives.

## 2. The count — exact commands and output

Working directory: `E:\GNight\Intermediate\Build\Win64\x64\GrandpaNight\Shipping`

```
$ wc -l GrandpaNight-Win64-Shipping.exe.rsp
1475

$ grep -cE '\.obj"?$' GrandpaNight-Win64-Shipping.exe.rsp
1254

$ grep -oE '[^" ]+\.obj' GrandpaNight-Win64-Shipping.exe.rsp | sort -u | wc -l
1254          # unique — no object is passed twice

$ grep -cE '\.lib"$' GrandpaNight-Win64-Shipping.exe.rsp
129           # lib tokens (24 are duplicates of system/DirectX libs)

$ grep -oE '[^" ]+\.lib' GrandpaNight-Win64-Shipping.exe.rsp | sort -u | wc -l
105           # unique lib paths
```

Composition check: 1,475 − 1,254 obj lines − 129 lib lines = **92 option-only lines**.

**Every referenced object exists on disk.** `../` paths resolve from
`E:\fortnite\UE_5.9\Engine\Binaries` (verified against
`E:\fortnite\UE_5.9\Engine\Intermediate\Build\Win64\x64\UnrealGame\Shipping\Core\Module.Core.1.cpp.obj`,
1,331,018 B, Nov 26):

```
$ # for each .obj: ../X -> E:/fortnite/UE_5.9/Engine/Binaries/X ; E:/... as-is
present=1254 missing=0
```

## 3. Composition of the 1,254

| origin | count | example |
|---|---:|---|
| `../Intermediate/...` engine modules | **657** | `Module.Core.1.cpp.obj` |
| `../Plugins/...` engine plugins | **523** | engine-plugin module objects |
| `E:/GNight/Plugins/...` project plugins | **57** | `StreamlineCore`, `StreamlineShaders`, `DLSS`, `NIS*`, … |
| `E:/GNight/Intermediate/...` project tree | **17** | 10 `Module.GrandpaNight.N.cpp.obj` + 4 test objs + 3 SharedPCH |
| **total** | **1,254** | |

Largest modules by object count (path segment after `UnrealGame/Shipping/`):
Chaos **159** · Engine **104** · Renderer **40** · PCG **20** · CoreUObject **20** · Core **18** ·
ChaosCloth **17** · GrandpaNight **14** · SignalProcessing **13** · GeometryCollectionEngine **12** ·
Voronoi 9 · Slate 8 · StreamlineCore 7 · Landscape 7 · IrisCore 7 · DLSS 7 …

Project objects are genuinely in the link: all four test objects
(`GNFearToolsTests`, `GNLoadingScreenTests`, `GNModuleBoundaryTests`, `GNNThreatCollisionTests`)
and all ten `Module.GrandpaNight.N.cpp.obj` are present, one each.

## 4. Reconciliation of every number in circulation

| value | rsp lines | project objects | snapshot | source |
|---|---:|---:|---|---|
| **1,161** | 1,377 | 11 | 2026-10-04 (initial) | `BUILD_REPORT.md:1710-1714`, `:1721-1724` |
| **1,162** | 1,378 | 12 | 2026-10-04 (late re-measure, after 54 commits of rebuilds) | `BUILD_REPORT.md:1699-1714` |
| **1,165** | 1,381 | 15 | **04.10.2026 16:03:48** | `BUILD_REPORT.md:2681` |
| **1,254** | 1,475 | 14 + 3 + 57 project-owned | **06.12.2026 19:20** (last Shipping link) | this receipt |

All four are **Shipping `.obj` counts** — none is a library count and none is the Editor link.
The `+1` from 1,161 → 1,162 is accounted for by the same table: **one more line, one more object,
project objects 11 → 12**. The subsequent growth is the 5.9 migration and the project-plugin
build-out between 2026-10-04 and 2026-12-06 (the Dec 6 log compiles the DLSS / NIS / Streamline
modules: `_staging\w99_build_shipping_1.log:25-132`); +89 objects over 1,165.

The other population sometimes confused with this one is the **Editor** link,
`Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\UnrealEditor-GrandpaNight.dll.rsp`.
Its current snapshot (regenerated **2026-12-07 13:28** by an active build lane — a moving target)
measures: **137 lines, 31 `.obj`, 59 unique libs of which 34 are `UnrealEditor-*.lib`, `/LTCG`
at `:14`.** This is where the "22 prebuilt engine import libraries" figure lives
(`docs\topic\build-and-toolchain.md:121-125`); today it is **34**, so even the 22 has drifted.
Never pair an Editor number with a Shipping number.

## 5. Per-object LTCG split — what this artifact can and cannot settle

- The link rsp carries **`/LTCG` once**, at `:15`, as the link flag. It carries **no per-object
  marker**. This confirms the standing `UNVERIFIED` marking at `BUILD_REPORT.md:207-210`,
  `:693-696`, `:1003-1005`, `:1728-1741`.
- **74 of the 1,254 linked objects still have a surviving per-object compile rsp.** All **74**
  resolve to **`/GL`** — directly or through an `@`-included shared rsp
  (`E:\GNight\Intermediate\Build\Win64\x64\UnrealGame\Shipping\GrandpaNight\GrandpaNight.Shared.rsp:25`
  `/GL`; e.g. `E:\GNight\Plugins\StreamlineCore\Intermediate\Build\Win64\x64\UnrealGame\Shipping\StreamlineShaders\StreamlineShaders.Shared.rsp:25`
  `/GL`). Composition: **57 project-plugin + 14 project-module + 3 SharedPCH**.
- **1,180 objects (657 engine modules + 523 engine plugins) have no surviving compile rsp.** Their
  `/GL` status is not recorded in any artifact on disk. **Absence of the compile rsp is not
  evidence that an object is non-LTCG.**
- The inherited **"35 LTCG / 1,126 non-LTCG"** split sums to **1,161**, the retired snapshot. It is
  not re-derivable from the link `.rsp` and must **not** be repaired by arithmetic
  (`BUILD_REPORT.md:1735-1741`). The measured replacement is a **lower bound**: **74 objects
  provably compiled `/GL`; 1,180 unknown**. Do not restate 35 or 1,126 as current.

## 6. Library census and the "zero engine modules" claim

- **129 `.lib` tokens, 105 unique paths**, 24 duplicate occurrences (mfuuid ×5, mfplat ×5,
  `ThirdParty/Windows/DirectX/Lib/x64/dxguid.lib` ×5, mfreadwrite ×3, xapobase ×3, dxerr ×3, …).
- **Zero engine import libraries:**
  `grep -oE '[^" ]+\.lib' … | sort -u | grep -iE 'unreal|engine|grandpa'` → **no output**.
  Engine code still arrives as those 1,180 engine-tree `.obj`, not as libraries — the measured
  boundary stands (`docs\topic\build-and-toolchain.md:106-112`).
- The "123 libs" figure is likewise a 2026-10-04 snapshot. Today's file has 129 tokens / 105
  unique paths; quote the counting basis with the number.

## 7. Documentation that must be corrected (this lane did not edit them)

| file:line | current text | correction |
|---|---|---|
| `docs\ROADMAP.md:252` | "1 161 vs 1 162 — genuinely unresolved; needs a link response file" | Artifact exists; 1,161/1,162 are 2026-10-04 snapshots of the same file before/after a rebuild; measured at the last Shipping link (2026-12-06) = **1,254** unique `.obj`; per-object split lower bound 74 `/GL`, 1,180 unknown. |
| `docs\topic\build-and-toolchain.md:106-112` | "UNRESOLVED — 1 161 and 1 162 are both inherited … no committed log or response file states it" | Response file exists (path above). Same correction; keep "engine code arrives as `.obj`, not libraries". |
| `AGENTS.md` Build / LTO row (~`:726`) | "of the **1161** objects … **1126 are NON-LTCG and only 35 are**" and "**123 libs**" | Superseded snapshots. Current measured: 1,254 objects; 74 provably `/GL`; 129 lib tokens / 105 unique; zero engine import libs. |
| `README.md:323` | "из **1161** объекта … LTCG-скомпилированы **35**" | Same correction. |
| `BUILD_REPORT.md:2409`, `:2681` | 1,162 / 1,165 rows | Keep as history (they are labelled snapshots), but cross-reference this receipt. `:1728-1741`'s "do not repair by arithmetic" warning is correct and should stay. |

## 8. UNVERIFIED / limits

- **The 2026-10-04 rsp contents cannot be re-read.** The file is overwritten on every link,
  gitignored (`.gitignore:15`), and no backup survives outside `Intermediate/` (repo-wide
  `find`). The 1,161 / 1,162 / 1,165 values are **inherited from `BUILD_REPORT.md`**; they are
  internally consistent as snapshots but are not re-measurable today.
- **1,180 of 1,254 per-object `/GL` states are unknown.** Only the 74 project-owned objects have
  surviving compile evidence.
- **This count dies at the next Shipping link.** The current rsp is untracked build state; a
  rebuild overwrites it. This receipt is the persistence — commit it (and the doc corrections)
  or the number is lost with the file.
- The Editor rsp numbers are a moving target: it was regenerated **2026-12-07 13:28** by an
  active build lane while this lane ran. Only the Shipping rsp was frozen at Dec 6 19:20.

## 9. Reproduce

```powershell
$rsp = "E:\GNight\Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp"
(Get-Content $rsp).Count                                            # 1475
(Select-String -Path $rsp -Pattern '\.obj"?$').Count                # 1254
(Select-String -Path $rsp -Pattern '\.lib"$').Count                 # 129
Get-FileHash $rsp -Algorithm SHA256                                 # 659f7709…9818b
Select-String -Path $rsp -Pattern '^/LTCG$'                         # line 15
```

**One-line answer: the number is 1,254, from the Dec 6 19:20 Shipping response file; 1,161 and
1,162 were the same file on 2026-10-04 on either side of a rebuild, and the roadmap's "needs a
link response file" is a search that was never run.**
