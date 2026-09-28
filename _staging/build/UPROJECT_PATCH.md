# UPROJECT_PATCH — consolidated plugin patch for `NightWithGrandpa.uproject`

**Status:** READY TO APPLY — but **read §1 first. Two of the three stated blockers are not
blockers at all, and one of them is a bug in the diagnostic, not in the project.**

- Target file: `E:\GNight\NightWithGrandpa.uproject` (81 lines, tab-indented, `FileVersion: 3`)
- Author: this wave. **NOT APPLIED BY ME** — another agent holds the live editor.
- Engine: UE **5.8.3**, CL 58210709, `C:\Users\Ignat\UE5.8\UE_5.8`
- Evidence base: the live boot log `E:\GNight\Saved\Logs\NightWithGrandpa.log`,
  modified **2026-09-27 16:15:44** (today's session, editor currently up).
  **308 plugins mounted.** Every claim below is a grep of that log or a read of a `.uplugin`.
- No `Content/`, `Config/`, or `Source/` file was touched. This document is the only file created.

---

## 1. ⚠ THREE PREMISES CORRECTED — READ THIS BEFORE APPLYING

The brief asserts three missing plugins. Two are already live. Applying the brief at face value
would add entries whose stated justification is false, and would have hidden a real bug in the
PIE harness. The patch is still worth applying — but for **different reasons than the brief gives**,
and the underlying blocker for outcome #1 is a **bug in `verify_loop.ps1`**, not a missing plugin.

### 1.1 `PythonScriptPlugin` is ALREADY MOUNTED AND LOADED

The brief and `verify_loop.py:24-28` both say it is absent and that "until it is, this file never
runs." **That is false.** Proof from today's boot log:

```
log:203  LogPluginManager: Mounting Engine plugin PythonScriptPlugin
log:424  LogModuleManager: InternalLoadLibrary: 'PythonScriptPluginPreload' (.../UnrealEditor-PythonScriptPluginPreload.dll)
log:1802 LogModuleManager: InternalLoadLibrary: 'PythonScriptPlugin'     (.../UnrealEditor-PythonScriptPlugin.dll)
```

**Why it is enabled without being listed** — a non-optional transitive dependency chain, all three
links verified on disk:

```
ModelContextProtocol   (listed in .uproject:18-20)
  └─ ToolsetRegistry   Enabled=true, NO "Optional" key
       ToolsetRegistry.uplugin
  └─ PythonScriptPlugin Enabled=true, NO "Optional" key   ← this is why it mounts
       ToolsetRegistry.uplugin
```

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\ToolsetRegistry\ToolsetRegistry.uplugin`
declares `"Name": "PythonScriptPlugin", "Enabled": true` with no `Optional` flag, so UE enables it
automatically. `ContentBrowserFileDataSource` (the plugin's other dep) and `PythonFoundationPackages`
are also already mounted.

**So what is the REAL blocker for the PIE harness?** It is a false-negative text check, here:

```
E:\GNight\_staging\build\verify_loop.ps1:78
    if ($uprojectText -notmatch '"PythonScriptPlugin"\s*:\s*true') {
        ...
        exit 3
    }
```

`verify_loop.ps1` greps the **.uproject file text** for the literal string
`"PythonScriptPlugin": true`. It does not ask the engine. Since the plugin is enabled only
*transitively*, the string is absent, the check fails, and the wrapper exits 3 **before it ever
launches the editor** — which is exactly the reported "exits 3 before touching the editor."
Both other `exit 3` sites (`:88`, `:89`) are `Test-Path` guards that never get reached.

**Consequence for this patch:** adding the entry is still the right fix, because it makes the
declaration explicit and durable instead of resting on a chain through an *Experimental* MCP
plugin, and it satisfies the harness gate. But **the patch does not enable a plugin that was
off — it makes an already-on plugin visible, and it repairs a diagnostic.** Expect the harness to
progress past V-0 after this edit; do **not** expect the plugin to newly appear in the boot log,
because it is already at `log:203`.

> **Recommended follow-up (separate, not part of this patch):** `verify_loop.ps1:78` is a
> proxy check that will produce false negatives for any transitively-enabled plugin. It should be
> replaced with something that asks the engine. `verify_loop.py`'s own `S00_PRECOND` (line 665) is
> the correct design — it asserts against real `unreal.*` symbols and explicitly says
> *"If this file is running, the plugin IS enabled."* The `.ps1` wrapper contradicts it.

### 1.2 `ChaosClothAsset` is ALSO ALREADY MOUNTED

The brief says it "is absent." It is not:

```
MOUNTED  ChaosClothAsset
```

`ChaosClothAsset.uplugin` declares `"EnabledByDefault": false`, so it is *not* on by default — it
is enabled transitively through **Movie Render Pipeline**, which the project needs anyway and which
is mounted:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\MovieScene\MovieRenderPipeline\MovieRenderPipeline.uplugin
    "Plugins": [ ... { "Name": "ChaosClothAsset", "Enabled": true } ]   ← no Optional, no platform deny
```

Its own declared deps — `ChaosCloth`, `GeometryCache`, `Dataflow` — are all mounted too.

**The `Two Entries, Not One` trap the brief warns about is REAL, but only half of it.** The
description string is verbatim correct:

```
ChaosClothAssetDataflowNodes.uplugin → "Description": "Dataflow node plugin required to edit a Cloth Asset."
```

…but `ChaosClothAssetDataflowNodes` is **genuinely the only one of the two that is missing**:

```
MOUNTED      ChaosClothAsset
NOT-MOUNTED  ChaosClothAssetDataflowNodes     ← the real gap
```

### 1.3 `verify_loop.py`'s own docstring is now false

`verify_loop.py:23-28` states the plugin "must be enabled... Until it is, this file never runs."
It was true when written, and it is now stale. Not fixed here (out of scope, and I may only create
this one file) — **flagged so the next agent updates it** so this myth does not get re-derived.

---

## 2. CURRENT PLUGIN INVENTORY (`.uproject:16-77`, read in full)

**11 entries. All 11 are `"Enabled": true`.** There is **no `EnabledByDefault` key anywhere in the
file** — the only place plugin state lives is the `Plugins` array. (The word "EnabledByDefault" in
this document always refers to a field *inside a `.uplugin`*, not to this file.)

| # | `"Name"` | `"Enabled"` | Under | Extra keys |
|---|---|---|---|---|
| 1 | `ModelContextProtocol` | `true` | `Plugins` | — |
| 2 | `AllToolsets` | `true` | `Plugins` | — |
| 3 | `NVDECElectra` | `true` | `Plugins` | — |
| 4 | `NVCodecs` | `true` | `Plugins` | `SupportedTargetPlatforms: [Win64, Linux]` |
| 5 | `RivermaxMedia` | `true` | `Plugins` | `SupportedTargetPlatforms: [Win64, Linux]` |
| 6 | `OptiXDenoise` | `true` | `Plugins` | — |
| 7 | `RivermaxSync` | `true` | `Plugins` | `SupportedTargetPlatforms: [Win64, Linux]` |
| 8 | `DLSS` | `true` | `Plugins` | — |
| 9 | `Streamline` | `true` | `Plugins` | — |
| 10 | `DLSSMoviePipelineSupport` | `true` | `Plugins` | — |
| 11 | `ExternalGPUStatistics` | `true` | `Plugins` | `SupportedTargetPlatforms: [Win64, Linux]` |

**Absent from `Plugins` but confirmed MOUNTED in the live log** (so already live — see §5 for the
full audit and the "deliberately not added" reasoning): `PythonScriptPlugin`, `ChaosCloth`,
`ChaosClothAsset`, `Dataflow`, `GeometryCache`, `GeometryProcessing`, `HairStrands`,
`GeometryCollectionPlugin`, `EnhancedInput`, `Niagara`, `ModelingToolsEditorMode`,
`InterchangeEditor`, `LevelSequenceEditor`, `MovieRenderPipeline`, `AudioInsights`, `ResonanceAudio`,
`Metasound`, `Synthesis`, `SoundFields`, `AudioCapture`, `ToolsetRegistry`, `EditorToolset`,
`ContentBrowserFileDataSource`, `PythonFoundationPackages`, `EditorScriptingUtilities`, `FileSandbox`.

---

## 3. `.uplugin` METADATA FOR EVERY PLUGIN IN THE PATCH

All paths verified to exist with the exact casing used in the patch. `.uplugin` `Name`/`FriendlyName`
matching is case-sensitive in module resolution, so the casing below is authoritative.

### 3.1 `PythonScriptPlugin` — ADD

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\PythonScriptPlugin.uplugin
```
| Field | Value |
|---|---|
| `FriendlyName` | Python Editor Script Plugin |
| `Version` / `VersionName` | `1` / `1.0` |
| `EnabledByDefault` | **`false`** ← the brief is right about this field |
| `Installed` | `false` |
| `CanContainContent` | `true` |
| `SupportedTargetPlatforms` | *(none declared)* |
| `Plugins` (deps) | `ContentBrowserFileDataSource` `Enabled=true`, no `Optional` |
| `Modules` | `PythonScriptPluginPreload` **Runtime / EarliestPossible**<br>`PythonScriptPlugin` **UncookedOnly / PreDefault** |

### 3.2 `ChaosClothAsset` — ADD (behaviour-neutral today; see §1.2)

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin
```
| Field | Value |
|---|---|
| `FriendlyName` | Chaos Cloth Asset |
| `Description` | Pattern based cloth asset using the Chaos Cloth simulation. |
| `Version` / `VersionName` | `1` / `0.1` |
| `EnabledByDefault` | **`false`** |
| `Installed` | `false` |
| `CanContainContent` | `true` |
| `SupportedTargetPlatforms` | *(none declared)* |
| `Plugins` (deps) | `ChaosCloth` `true` · `GeometryCache` `true` · `Dataflow` `true` — **none Optional** |
| `Modules` | `ChaosClothAsset` **Runtime/Default**<br>`ChaosClothAssetEngine` **Runtime/Default**<br>`ChaosClothAssetTools` **Editor/Default**, `PlatformAllowList: [Win64, Mac, Linux]` |

### 3.3 `ChaosClothAssetDataflowNodes` — ADD (the only genuinely new plugin)

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAssetDataflowNodes\ChaosClothAssetDataflowNodes.uplugin
```
| Field | Value |
|---|---|
| `FriendlyName` | Chaos Cloth Asset Dataflow Nodes |
| `Description` | **Dataflow node plugin required to edit a Cloth Asset.** |
| `Version` / `VersionName` | `1` / `0.1` |
| `EnabledByDefault` | *(absent → defaults false)* |
| `Installed` | `false` |
| `CanContainContent` | `true` |
| `SupportedTargetPlatforms` | *(none declared)* |
| `Plugins` (deps) | `ChaosCloth` `true` · `ChaosClothAsset` `true` · `Dataflow` `true` · `GeometryProcessing` `true` · **`MeshResizing` `true`** — **none Optional** |
| `Modules` | `ChaosClothAssetDataflowNodes` **Editor / Default**, `PlatformAllowList: [Win64, Mac, Linux]` |

**This is the single most important risk fact in the whole patch: its only module is `Editor` type
with a Win64/Mac/Linux allow-list. It cannot enter a cooked or shipping build. Zero client impact.**

---

## 4. THE PATCH

**Three entries appended to the end of the existing `Plugins` array.** Nothing else changes: no key
added, removed, renamed or reordered; `FileVersion`, `EngineAssociation`, `Category`, `Description`,
`Modules` and `TargetPlatforms` are untouched; tab indentation preserved exactly as the file uses.

### 4.1 Unified diff

```diff
--- a/NightWithGrandpa.uproject
+++ b/NightWithGrandpa.uproject
@@ -73,7 +73,19 @@
 				"Win64",
 				"Linux"
 			]
-		}
+		},
+		{
+			"Name": "PythonScriptPlugin",
+			"Enabled": true
+		},
+		{
+			"Name": "ChaosClothAsset",
+			"Enabled": true
+		},
+		{
+			"Name": "ChaosClothAssetDataflowNodes",
+			"Enabled": true
+		}
 	],
 	"TargetPlatforms": [
 		"Windows"
```

Context check: the hunk anchors on `.uproject:73-79` (7 old lines: 73–79). Line 76 `}` becomes `},`,
and **13 lines** are inserted (the modified `},` plus three 4-line objects). Net **+12 lines,
81 → 93.** No `\` No newline at end of file` marker — the original file ends with a newline at line 81.

### 4.2 Plain "after" JSON fragment (for a non-diff applier)

Insert this immediately after the `ExternalGPUStatistics` object, i.e. as the last three elements
of the `Plugins` array:

```json
		{
			"Name": "PythonScriptPlugin",
			"Enabled": true
		},
		{
			"Name": "ChaosClothAsset",
			"Enabled": true
		},
		{
			"Name": "ChaosClothAssetDataflowNodes",
			"Enabled": true
		}
```

### 4.3 Post-edit validation (run before restarting anything)

```powershell
$j = Get-Content 'E:\GNight\NightWithGrandpa.uproject' -Raw | ConvertFrom-Json
"entries: $($j.Plugins.Count)"                      # expect 14
$j.Plugins | Where-Object Name -in 'PythonScriptPlugin','ChaosClothAsset','ChaosClothAssetDataflowNodes' |
    Format-Table Name, Enabled -AutoSize             # expect 3 rows, all Enabled=True
"dupes: " + (($j.Plugins.Name | Group-Object | Where-Object Count -gt 1).Count)   # expect 0
```

If `ConvertFrom-Json` throws, the edit broke JSON — do not launch the editor. Note the file is
read as UTF-8 by `ConvertFrom-Json`; that is correct, it is not UTF-16.

**DRY-RUN PROOF (already performed, 2026-09-27).** I copied the `.uproject` to
`%LOCALAPPDATA%\Temp\opencode\uproject_dryrun.json`, applied this exact edit, and parsed the result.
**`NightWithGrandpa.uproject` itself was never written to — SHA256 identical before and after:**

```
JSON VALID    : yes
Plugins count : 14        (was 11)
Modules count : 1         (unchanged)
TargetPlatforms: Windows  (unchanged)
key order     : FileVersion, EngineAssociation, Category, Description, Modules, Plugins, TargetPlatforms
last 3 plugins: PythonScriptPlugin, ChaosClothAsset, ChaosClothAssetDataflowNodes
all Enabled?  : True
dupes         : 0
lines         : 93        (was 81)
REAL FILE UNTOUCHED: YES (SHA256 identical)
```

Worth recording: the first two dry-run attempts **failed** — one because a naive
`String.Replace` on `\t\t}\r\n\t],` also matched the `Modules` array close and injected plugin objects
into `Modules`, and the next because it dropped the `],` that terminates the `Plugins` array. Both
were caught by parsing the dry-run copy. **That is the whole argument for §4.3: anchor on the
`ExternalGPUStatistics` object, not on a bare brace pattern, and always parse the result.**

---

## 5. FULL "IS ANYTHING ELSE MISSING" AUDIT (item 3 of the brief)

Every candidate was checked two ways: (a) does a `.uplugin` with that name exist in the engine tree,
and (b) is it `MOUNTED` in today's boot log. **Mounted = enabled, regardless of whether it is listed
in the `.uproject`.** This is the check the brief's own item 3 is asking for, and it is why the
prior audit's "already live without appearing in the .uproject" pattern is confirmed.

### 5.1 CANNOT be added — these are not plugins at all

| Requested | Reality |
|---|---|
| `AIModule` | **Not a plugin.** Engine runtime module: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AIModule`. No `AIModule.uplugin` exists anywhere in the engine tree. |
| `UMG` | **Not a plugin.** `Engine\Source\Runtime\UMG` (+ `Engine\Source\Editor\UMGEditor`). No `UMG.uplugin`. |
| `MovieScene` | **Not a plugin.** `Engine\Source\Runtime\MovieScene`. No `MovieScene.uplugin`. |
| `LevelSequence` | **Not a plugin.** `Engine\Source\Runtime\LevelSequence`. No `LevelSequence.uplugin`. |

Verified: `Get-ChildItem 'C:\Users\Ignat\UE5.8\UE_5.8' -Recurse -Include AIModule.uplugin,UMG.uplugin,MovieScene.uplugin,LevelSequence.uplugin`
returns **nothing**. These four are compiled into the engine's own modules and are linked by the
project's `Modules` entry automatically. **Adding them to `Plugins` would be a hard error** — UE
warns on an unknown plugin name and, for some paths, refuses to start. Do not add them.

### 5.2 Present, and already MOUNTED — deliberately NOT added

All of these are **already enabled in the running editor**, verified in today's log. Per the brief's
own rule ("if it is `EnabledByDefault: true`, say so and DO NOT add it"), they are left out. Adding
them would be pure noise and would grow the diff for no functional gain.

| Plugin | `.uplugin` path (all under `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\`) | Status |
|---|---|---|
| `EnhancedInput` | `EnhancedInput\EnhancedInput.uplugin` | MOUNTED (enabled by default) |
| `Niagara` | `FX\Niagara\Niagara.uplugin` | MOUNTED |
| `ModelingToolsEditorMode` | `Editor\ModelingToolsEditorMode\ModelingToolsEditorMode.uplugin` | MOUNTED |
| `InterchangeEditor` | `Interchange\Editor\InterchangeEditor.uplugin` | MOUNTED |
| `MovieRenderPipeline` | `MovieScene\MovieRenderPipeline\MovieRenderPipeline.uplugin` | MOUNTED |
| `AudioInsights` | `AudioInsights\AudioInsights.uplugin` | MOUNTED |
| `ResonanceAudio` | `Runtime\ResonanceAudio\ResonanceAudio.uplugin` | MOUNTED — confirms the prior audit |
| `Metasound` | `Runtime\Metasound\Metasound.uplugin` | MOUNTED — confirms the prior audit |
| `Synthesis` | `Runtime\Synthesis\Synthesis.uplugin` | MOUNTED — confirms the prior audit |
| `SoundFields` | `Runtime\SoundFields\SoundFields.uplugin` | MOUNTED — confirms the prior audit |
| `AudioCapture` | `Runtime\AudioCapture\AudioCapture.uplugin` | MOUNTED — confirms the prior audit |
| `ChaosCloth` | `ChaosCloth\ChaosCloth.uplugin` | MOUNTED, `EnabledByDefault: true` (verified §3 chain) |
| `Dataflow` | `Experimental\Dataflow\Dataflow.uplugin` | MOUNTED |
| `GeometryCache` | *(engine plugin)* | MOUNTED |
| `ToolsetRegistry` | `Experimental\ToolsetRegistry\ToolsetRegistry.uplugin` | MOUNTED, already pulled by `ModelContextProtocol` |
| `EditorToolset` | `Experimental\Toolsets\EditorToolset\EditorToolset.uplugin` | MOUNTED, already pulled by `AllToolsets` |
| `ContentBrowserFileDataSource` | *(engine plugin)* | MOUNTED — dep of `PythonScriptPlugin` |
| `PythonFoundationPackages` | *(engine plugin)* | MOUNTED |
| `LevelSequenceEditor` | `MovieScene\LevelSequenceEditor\LevelSequenceEditor.uplugin` | MOUNTED |

`ToolsetRegistry` and `EditorToolset` are specifically named in the brief as "verify these" because
the MCP allowed-roots list shows them with content roots. **Both are MOUNTED and both are pulled in
automatically** by `ModelContextProtocol` (→ `ToolsetRegistry`) and `AllToolsets` (→ `EditorToolset`),
which are already listed at `.uproject:18-24`. Nothing to do. (That their content roots appear in the
MCP allowed-roots list is itself proof they are registered in the live session.)

### 5.3 The one transitive dependency that must NOT be written by hand

`ChaosClothAssetDataflowNodes` declares a **non-optional** dep on `MeshResizing`:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\MeshResizing\MeshResizing.uplugin
    FriendlyName = Mesh Resizing | VersionName = 0.1
    EnabledByDefault = false   Installed = false
    Modules: MeshResizingCore, MeshResizingDataflowNodes, MeshResizingEditorTools
    Deps: Dataflow, GeometryCollectionPlugin, GeometryProcessing, HairStrands  (all Enabled=true)
```

`MeshResizing` is **NOT-MOUNTED today** and `EnabledByDefault: false` — so it is a real new module
in the build graph. But because the dependency is non-optional, **UE enables it automatically when
`ChaosClothAssetDataflowNodes` is enabled. It must NOT be added to the `.uproject`** — writing it
manually would be redundant. Its own four deps (`Dataflow`, `GeometryCollectionPlugin`,
`GeometryProcessing`, `HairStrands`) are **already mounted**, so they come free.

Verification after restart (§6, step 5) confirms `MeshResizing` appeared.

### 5.4 `ChaosClothAsset` — why add it even though it is already live

It is `EnabledByDefault: false`, so the brief's "do not add if it is enabled by default" rule does
**not** forbid adding it. It is currently live only as a side effect of `MovieRenderPipeline`
declaring it. Adding it explicitly (a) makes the cloth dependency self-documenting for the next
reader, (b) removes a hidden coupling to a rendering plugin that nobody asked to be a cloth
dependency, and (c) is behaviour-neutral *today* — the plugin is already mounted, so **this entry
cannot break anything**. If you want the strictest possible diff, drop this one entry; the other
two are the ones that matter.

---

## 6. RESTART PROCEDURE

> **⚠ THE EDITOR IS CURRENTLY HELD BY ANOTHER AGENT. Do not restart it until that agent has
> released it and the current session's work is saved.** This section is for whoever performs the
> restart, not for me.

### Step 1 — apply the patch (§4), then validate the JSON (§4.3). Editor still running is fine.

### Step 2 — the `PackageRestoreData.json` guard. **DO THIS FIRST, BEFORE LAUNCHING.**

This is the failure that cost hours before, and it is **completely silent** — no crash, no dialog,
no log line. If `RestoreEnabled` is `true`, UE tries to restore **54 autosaved packages on the game
thread at startup**, never reaches `FEngineLoop::Tick()`, and therefore **never binds or serves the
MCP HTTP port.** The editor looks alive; the MCP server does not exist. A previous
`E:\GNight\_staging\build\build_attempt.log` records exactly this: `=== pre-arm RestoreEnabled=false ===`
/ `armed` / `=== launch ===` / **`MCP NOT serving`**.

**Check (exact):**
```powershell
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
$b = [System.IO.File]::ReadAllBytes($p)
"first 4 bytes: " + (($b[0..3] | ForEach-Object { $_.ToString('X2') }) -join ' ')   # expect 7B 00 0D 00
$t = [System.Text.Encoding]::Unicode.GetString($b)
$t
```

**Current state — verified good, 2026-09-27, 96 bytes:**
```
first 4 bytes: 7B 00 0D 00        ← '{' CR in UTF-16LE
encoding: UTF-16LE, NO BOM        ← 7B is '{', not FF FE
{
	"RestoreEnabled": false,
	"Packages": []
}
```

**The exact one-line fix, IF it ever reads `true`.** ⚠ **The file is UTF-16LE *without* BOM.**
`Set-Content -Encoding Unicode` in PowerShell 7 **adds a BOM** and rewrites the whole file — do not
use it. Use the .NET call, which pins the encoding and preserves the no-BOM form byte-for-byte:

```powershell
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
[System.IO.File]::WriteAllText($p,
  ([System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p))).Replace('"RestoreEnabled": true','"RestoreEnabled": false'),
  (New-Object System.Text.UnicodeEncoding($false)))
```

`New-Object System.Text.UnicodeEncoding($false)` **is** UTF-16LE-no-BOM. Re-run the check above and
confirm the first 4 bytes are still `7B 00 0D 00` afterwards. (No fix is needed right now — the
value is already `false`. This is insurance for the restart, because a long editor session can
rewrite this file with `true` on shutdown.)

### Step 3 — close the editor cleanly, then restart it

1. Save all dirty packages in the editor.
2. **File → Exit** (do not kill the process — a hard kill can leave `RestoreEnabled: true` behind).
3. Confirm the process is gone:
   ```powershell
   (Get-Process UnrealEditor -ErrorAction SilentlyContinue | Measure-Object).Count   # expect 0
   ```
4. Relaunch with the MCP flags (as in `log:33`):
   ```
   E:\GNight\NightWithGrandpa.uproject -ModelContextProtocolStartServer -ModelContextProtocolPort=8000
   ```
5. Re-run the Step 2 check **immediately after launch begins**, because a long shutdown is exactly
   when this file flips.

### Step 4 — the live-code module mutex: the editor must be CLOSED before any UBT run

This is not theoretical. `E:\GNight\_staging\build\ubt_full.log` (27.09 14:23) is a **failed** build
whose only content is:

```
Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11 if iterating on code in the editor or game
Result: Failed (OtherCompilationError)
Total execution time: 0.95 seconds
```

That is a **non-zero exit caused by the editor being open** — not a code error. The current known-good
state is `E:\GNight\_staging\build\ubt_direct.log` (27.09 14:33), which ends:

```
Result: Succeeded
Total execution time: 11.17 seconds
```

So "the build is currently exit 0" means *`ubt_direct.log`*, and it was obtained **after** the editor
was closed. **Order matters: edit → close editor → build → relaunch editor.** Building with the
editor open reproduces `ubt_full.log` and reads as a build break.

```powershell
& "E:\GNight\.buildfix\build-msvc.ps1"     # editor MUST be closed; capture $LASTEXITCODE
```

---

## 7. POST-RESTART VERIFICATION

Run all seven. Each is a command with an explicit expected result.

### 7.1 MCP is serving on 127.0.0.1:8000
```powershell
Test-NetConnection 127.0.0.1 -Port 8000 -InformationLevel Detailed | Select-Object TcpTestSucceeded  # expect True
Invoke-WebRequest -Uri 'http://127.0.0.1:8000/mcp' -Method Get -UseBasicParsing -TimeoutSec 5 |
    Select-Object StatusCode, @{n='Session';e={$_.Headers['Mcp-Session-Id']}}                        # expect 200 + non-empty Mcp-Session-Id
```
`TcpTestSucceeded=True` but a timeout on the HTTP GET, or no `Mcp-Session-Id` header, means the
editor is back in the package-restore stall — go to Step 2.

### 7.2 The three patched plugins are live
```powershell
Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' -Pattern 'Mounting Engine plugin (PythonScriptPlugin|ChaosClothAsset|ChaosClothAssetDataflowNodes|MeshResizing)' |
    ForEach-Object { "{0,6}: {1}" -f $_.LineNumber, $_.Matches[0].Value }
```
Expect **4** lines. `PythonScriptPlugin` and `ChaosClothAsset` were already there before the patch
(`log:203`) and must still be. The two that are **new information** are:
- `Mounting Engine plugin ChaosClothAssetDataflowNodes`
- `Mounting Engine plugin MeshResizing` ← proves the transitive dep resolved

Also confirm the module DLL loaded, not just the mount:
```powershell
Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' -Pattern "InternalLoadLibrary: 'ChaosClothAssetDataflowNodes'" | Select-Object -First 1
```

### 7.3 The nine NVIDIA plugin folders are all still present
```powershell
(Get-ChildItem 'E:\GNight\Plugins' -Directory).Count                # expect 9
Get-ChildItem 'E:\GNight\Plugins' -Directory | Select-Object -ExpandProperty Name | Sort-Object
```
Expected 9: `DLSS`, `DLSSMoviePipelineSupport`, `NIS`, `Streamline`, `StreamlineCore`,
`StreamlineDeepDVC`, `StreamlineDLSSG`, `StreamlineNGXCommon`, `StreamlineReflex`.

### 7.4 DLSS and Reflex still work
```powershell
Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' `
  -Pattern 'PluginBaseDir E:/GNight/Plugins/DLSS|NVIDIA NGX DLSS supported|lowLatencyAvailable' |
    ForEach-Object { "{0,6}: {1}" -f $_.LineNumber, $_.Line.Trim() }
```
Expected, three lines (baseline line numbers from today's log, all of which will shift):

| Expect | Baseline | Meaning |
|---|---|---|
| `LogDLSS: PluginBaseDir E:/GNight/Plugins/DLSS` | `log:2750` | project-local DLSS plugin found |
| `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` | `log:2813` | **SR and RR both live** |
| `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` | `log:2842` | **Reflex live** |

If `DLSS-SR=0` or `lowLatencyAvailable=0` appears, the patch broke the NVIDIA stack — see §8.

### 7.5 The DLSS/Reflex cvars are unchanged
```powershell
Select-String -Path 'E:\GNight\Config\DefaultEngine.ini' -Pattern '^\s*(t\.Streamline\.Reflex\.(Enable|Mode)|r\.NGX\.DLSS\.[A-Za-z]+|r\.NGX\.DLSSRR\.[A-Za-z]+|r\.AntiAliasingMethod)\s*=' |
    ForEach-Object { "{0,4}: {1}" -f $_.LineNumber, $_.Line.Trim() }
```
Expected (file is **not** modified by this patch, so these must be byte-identical):

| Line | Setting |
|---|---|
| `204`, `324` | `r.AntiAliasingMethod=4` (TSR as the **base** method) |
| `418` | `r.NGX.DLSS.Enable=1` |
| `428` | `r.NGX.DLSS.Preset=12` |
| `433` | `r.NGX.DLSSRR.Preset=6` |
| `435` | `r.NGX.DLSS.DenoiserMode=1` |
| `436` | `r.NGX.DLSS.BuiltInDenoiserOverride=0` |
| `510` | `t.Streamline.Reflex.Enable=1` |
| `511` | `t.Streamline.Reflex.Mode=1` |

**⚠ The prefix is `t.`, not `r.`** (`DefaultEngine.ini:510-511`, with the reasoning documented in
the file's own comments at `:494-504`). `r.Streamline.Reflex.*` does not exist in this install.
`r.AntiAliasingMethod=4` is correct and must stay 4: `r.TemporalAA.Upscaler=1` (comment at `:345`)
is what lets the DLSS plugin take the upscaler slot — flipping it to a bare DLSS mode would break DLSS.

**Do not try to verify these from the boot log.** `Set CVar` is written **only on change**
(`ConfigUtilities.cpp:388`), so a cvar already holding its target value produces no line at all.
`r.NGX.DLSS.Enable:1` etc. appear at `log:650-654` only because the engine process starts from
defaults. `t.Streamline.Reflex.*` does **not** appear as a `Set CVar` line in the current log *at
all* and still works — `lowLatencyAvailable=1` at `log:2842` is the real proof. This is the
"deferred - dummy variable created is not a dead cvar" rule from `AGENTS.md` §2.6; §7.4, not this
section, is the correct Reflex check.

### 7.6 Both existing levels still load
```powershell
Get-ChildItem 'E:\GNight\Content' -Recurse -Include *.umap -File |
    Select-Object FullName, Length, LastWriteTime | Format-Table -AutoSize
```
Expect exactly **2**:
```
E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap    153645    2026-09-27 09:03:34
E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap       148247    2026-09-27 09:00:16
```
(These sizes are current; they will grow when the art pass lands — that is expected, not a
regression. `L_TowerNight` and `L_HomeDawn` still do not exist as `.umap` at all and are out of
scope for this patch.) Then load each in the editor and watch for `LogLoad: (Engine Initialization)`
with no `LogLinker`/`Error` on the same map name.

### 7.7 The build is still clean
Editor **closed**:
```powershell
& "E:\GNight\.buildfix\build-msvc.ps1"; $LASTEXITCODE     # expect 0, and "Result: Succeeded"
```
Watch for `UnrealEditor-ChaosClothAssetDataflowNodes.dll` and `UnrealEditor-MeshResizing*.dll` being
compiled for the first time. Then reopen the editor and re-run 7.1–7.4, because a build between the
edit and the verification invalidates the log-line numbers.

---

## 8. RISK REGISTER — what each addition could break, and the tripwire for each

| Addition | Build-graph change | Risk | Tripwire → what it means |
|---|---|---|---|
| `ChaosClothAssetDataflowNodes` | +`ChaosClothAssetDataflowNodes` (**Editor** module, Win64/Mac/Linux allow-list)<br>+`MeshResizing` **transitively** → `MeshResizingCore`, `MeshResizingDataflowNodes`, `MeshResizingEditorTools` | **LOWEST risk in the patch.** The only module is `Editor`-type, so it is **excluded from cooked/shipping builds** — a client build is bit-identical. In the editor it is pure new DLLs with no existing host to corrupt. | A `MeshResizing` build failure, or an `UnrealEditor-MeshResizing*.dll` missing from `Binaries\Win64` while the log still says `Mounting Engine plugin MeshResizing` — that is a **partial load**, the one real failure mode. Fix: close the editor and rebuild. |
| `ChaosClothAsset` | **NONE.** Already mounted via `MovieRenderPipeline`. | **NIL.** The plugin and all three of its modules are already in the build. This entry only changes *where the declaration lives*. | Nothing to watch. If `Mounting Engine plugin ChaosClothAsset` goes **missing** after the patch, something went wrong beyond the patch. |
| `PythonScriptPlugin` | +`PythonScriptPlugin` (**UncookedOnly**) and +`PythonScriptPluginPreload` (**Runtime / EarliestPossible**) | **HIGHEST risk in the patch**, but not for the reason usually assumed. It is **not** that a scripting engine corrupts 200+ C++ files — see the four specific tripwires below. | See below. |

### 8.1 `PythonScriptPlugin` — the four things to actually watch

The project has 200+ C++ files and this adds a managed runtime alongside them. The realistic failure
modes, in order of likelihood:

1. **`PythonScriptPluginPreload` is `Runtime`, not `UncookedOnly`.** This is the one module of the
   pair that can reach a non-editor target. Watch the **cooker/packaging** stage, not the editor
   build: if you later package a client, check that `PythonScriptPluginPreload` does not end up in
   the staged output, and that no Python DLLs are staged. If they are, the fix is
   `AdditionalDependencies`/deny-list work, not a rollback of this patch. *(UNVERIFIED whether UE
   5.8 auto-excludes this module from shipping by default — the `.uplugin` declares no
   `WhitelistPlatforms`/`BlacklistPlatforms` for it. Settle it with: build a `Shipping` target and
   `Get-ChildItem -Recurse -Filter '*Python*' <StagedDir>`.)*
2. **Module name collision.** `PythonScriptPlugin` is a generic name. If the project ever grows its
   own module or class called `PythonScriptPlugin`, UBT fails with a duplicate-module error. Today
   the project has exactly one module, `GrandpaNight` (`.uproject:6-15`), so there is no collision —
   but this is the failure a future agent would hit. Tripwire: `Unable to build while…` is *not* it;
   a real `error: Duplicate module name` in the log is.
3. **Boot-time cost / first-run behaviour.** The plugin mounts at `EarliestPossible`/`PreDefault`
   and pulls `ContentBrowserFileDataSource` + `PythonFoundationPackages`. Watch editor startup
   time and any `LogPython` warning at boot. Tripwire: a `LogPython: Error` or a
   `PythonScriptPlugin: could not find Python` warning. Note `PythonFoundationPackages` is already
   mounted, so the interpreter itself is present.
4. **The build must be run with the editor CLOSED** (§6 step 4) or it fails spuriously with
   `Unable to build while Live Coding is active` — exit non-zero, no code problem. This is the
   single most likely false alarm after this patch, and `ubt_full.log` is the already-captured proof.

### 8.2 Cross-cutting risk: this is the first `.uproject` change in a while

Every one of these 308 mounts came from a `.uproject` with 11 entries. Editing it invalidates
`Saved/` caches, and the first launch after an `.uproject` edit is slower and noisier. Expected and
harmless: shader recompiles, `LogPluginManager` re-ordering, asset-registry rebuild chatter, and a
**new** log file (the old one gets rotated — so capture §7.2/§7.4 line numbers from the *new* boot
log, not the 27.09 one cited above as baseline). If UE prompts to "rebuild modules" on first launch,
accept; if the editor offers to **disable** any of the three added plugins, cancel and investigate.

---

## 9. `UNVERIFIED` REGISTER

1. **`PythonScriptPluginPreload` in a Shipping build** — `UNVERIFIED`. §8.1 item 1. Settle by
   packaging a client target and searching the staged dir for `*Python*`.
2. **`ChaosClothAssetDataflowNodes` module actually loading** — `UNVERIFIED` until first restart. The
   plugin is not in today's log at all, so no load line exists yet. §7.2 is the check.
3. **`MeshResizing` resolving from the non-optional dep** — `UNVERIFIED` until first restart, for the
   same reason. §7.2.
4. **Whether the outcome-#9 cloth work will actually succeed once the plugin is on** — `UNVERIFIED`.
   This patch only supplies the missing editor plugin. Whether `setup_cloth.py`
   (`E:\GNight\_staging\build\setup_cloth.py`, return codes: `0` clean / `1` required settings
   unreachable / `2` refused on precondition / `3` **crash** — see its `__main__` at line 843) then
   completes is a separate question, and its current `_rc = 3` is a **crash**, not the
   `PreconditionFailed` path. That crash is worth a look once the plugin is live; it may itself have
   been caused by the missing plugin.
5. **Whether `verify_loop.py` passes after this patch** — `UNVERIFIED`, and **not guaranteed**. The
   patch clears the V-0 text gate at `verify_loop.ps1:78`, but the harness has 52 further stages whose
   status is unknown, and `S00_PRECOND` asserts `unreal.GNCharacter`, `unreal.GNThreat` and
   `unreal.GNUIStatics` are exposed to Python — **the last of which may not exist yet.** Clearing the
   gate is necessary, not sufficient.

---

## 10. ONE-PARAGRAPH SUMMARY FOR THE NEXT AGENT

The `.uproject` has 11 plugin entries, all `"Enabled": true`, all in the `Plugins` array; there is no
`EnabledByDefault` key in the file at all. **The two headline "missing plugins" are already live**:
`PythonScriptPlugin` mounts at `log:203` and loads at `log:424`/`log:1802`, pulled in transitively by
the non-optional `ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin` chain; and
`ChaosClothAsset` mounts via `MovieRenderPipeline`'s non-optional dependency on it. The real blocker
behind "verify_loop.py exits 3" is a **false-negative text check at `verify_loop.ps1:78`** that greps
the `.uproject` for the string `"PythonScriptPlugin": true` and therefore cannot see a
transitively-enabled plugin. Only **`ChaosClothAssetDataflowNodes` is genuinely absent**, and it
drags in **`MeshResizing`** transitively — which is why the patch has three entries, not two and not
one. The patch is 12 net added lines (13 insertions, 1 deletion) appended to the end of the
`Plugins` array, shown as both a diff and
a JSON fragment in §4. Before restarting, confirm
`Saved\Autosaves\PackageRestoreData.json` reads `"RestoreEnabled": false` **in UTF-16LE without a
BOM** (first bytes `7B 00 0D 00`) — a `true` there makes UE stall restoring 54 autosaved packages
before `FEngineLoop::Tick()` and the MCP port never serves — and **close the editor before any UBT
run**, or the build fails with the Live Coding mutex rather than a real error. After restart, verify
MCP on `:8000`, four new `Mounting` lines including `MeshResizing`, the nine NVIDIA folders plus
`DLSS-SR=1 DLSS-RR=1` and `lowLatencyAvailable=1`, the `t.`-prefixed Reflex cvars and `r.NGX.DLSS.*`
block, both existing `.umap` files loading, and a `Result: Succeeded` build. Lowest risk is
`ChaosClothAssetDataflowNodes` (Editor-type module, never reaches a cooked build); `ChaosClothAsset`
is behaviour-neutral today; highest risk is `PythonScriptPlugin`, and the specific thing to watch is
its **`PythonScriptPluginPreload` module, which is `Runtime` rather than `UncookedOnly`** and is the
only piece of this patch that could ever reach a packaged client.
