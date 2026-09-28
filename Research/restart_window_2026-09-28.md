# Editor restart window — consolidated checklist — 2026-09-28

**Owner:** restart-window lane. **Files I own:** `Config\DefaultEngine.ini`
(ONLY the compression-quality comment — **applied**) and this file.
**Not touched:** `NightWithGrandpa.uproject` (**diff only, UNAPPLIED**), any C++,
any `.uasset`, any level.
**Editor:** never opened by me. **Build:** never run. **PIE:** never run.
**Rule honoured:** AGENTS.md §2.1 item 3 — the editor is a single shared
resource and the editor lane owns the restart this wave, not me.

> **Source of truth for the mount state in this document is a NEWER log than the
> one the cloth lane used.** `cloth_physics_plan_2026-09-28.md` §3.1 measured the
> 09:37 boot. I measured the **12:09:29** boot
> (`Saved\Logs\NightWithGrandpa.log`, 3271 lines, `LastWriteTime 12:13:53`).
> Every mount verdict below is re-derived from the `LogPluginManager: Mounting
> Engine plugin` lines of *that* file. Where I disagree with the cloth lane, I say
> so; where I agree, I say what independently confirms it.

---

## 0. TL;DR

1. **Add `ChaosClothAssetEditorCore`** to `.uproject`. Verified against the
   engine's own `.uplugin` files and a fresher boot log than the cloth lane's.
   It carries the `ChaosClothAssetEditor` module — the editor shell — and
   transitively mounts the two genuinely missing plugins. **Diff in §2, UNAPPLIED.**
2. **`ChaosClothAssetDataflowNodes` is the wrong entry.** Not "insufficient but
   harmless" — it is the wrong tool, and enabling it is *redundant* under the
   recommended diff. Full reasoning and evidence in §1.3.
3. **The navmesh agent fix has ALREADY LANDED.** `DefaultEngine.ini:760-762`
   authors `AgentRadius=44 / AgentHeight=192` in the correct
   `NavigationSystemV1 > SupportedAgents` section, and today's boot log proves it
   took. **`AGENTS.md` §4's "Navmesh — not yet authored in the correct config"
   is STALE.** This is the single most important correction in this document.
4. **`Saved\Autosaves\PackageRestoreData.json` currently has `RestoreEnabled = true`.**
   That is the documented MCP-death condition and it is **armed right now**. The
   next restart MUST re-arm it or the editor binds `:8000` and never services
   HTTP. `_staging\rebuild_and_launch.ps1:24-32` does it; nothing else does.
5. **The exposure decision is the only genuine open question in this window, and
   it is the owner's call, not a technical one.** The *settings* already landed
   (§3.2). The *pending decision* — `r.DefaultFeature.AutoExposure=False` — is
   **not authored** and is queued for exactly this window. See §3.2 for the
   tradeoff, because it is not free.

---

## 1. The cloth plugin — verified from `.uplugin` on disk

### 1.1 What I read, verbatim

All five files under `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\`.

**`ChaosClothAssetEditorCore.uplugin`** (69 lines) — the candidate:

```
:5   "FriendlyName": "Chaos Cloth Asset Editor Core",
:6   "Description": "Core required functionalities for editing and creating
                     Dataflow based Cloth Assets.",
:15  "Modules": [
:17     { "Name": "ChaosClothAssetEditor",     "Type": "Editor", "LoadingPhase": "Default",
                                                 "PlatformAllowList": [ "Win64", "Mac", "Linux" ] },
:23     { "Name": "ChaosClothAssetEditorTools","Type": "Editor", "LoadingPhase": "Default",
                                                 "PlatformAllowList": [ "Win64", "Mac", "Linux" ] }
:29  "Plugins": [
       GeometryProcessing, ChaosCaching, ChaosClothAsset,
       ChaosClothAssetDataflowNodes, ChaosCloth,
       MeshModelingToolsetExp  (TargetAllowList ["Editor"]),
       BaseCharacterFXEditor   (TargetAllowList ["Editor"]),
       Dataflow, MeshResizing                          -- 9 entries
:68  ]
```

**No `EnabledByDefault` key anywhere in the file.** That is the
`EPluginEnabledByDefault::Unspecified` case, which is **not** "on".

**`ChaosClothAssetDataflowNodes.uplugin`** (45 lines):

```
:5   "FriendlyName": "Chaos Cloth Asset Dataflow Nodes",
:6   "Description": "Dataflow node plugin required to edit a Cloth Asset.",
:17  "Modules": [ { "Name": "ChaosClothAssetDataflowNodes", "Type": "Editor", … } ]
:23  "Plugins": [ ChaosCloth, ChaosClothAsset, Dataflow,
                  GeometryProcessing, MeshResizing ]          -- 5 entries
:45 }
```

Two facts from this file, both load-bearing:

* **It names `MeshResizing` at `:41-44`** ⇒ the node plugin *does* pull MeshResizing
  transitively. Confirmed, the cloth lane's correction #1 holds.
* **It contains no reference to `ChaosClothAssetEditorCore` anywhere.** I read
  all 45 lines. The dependency is one-directional and it points the *other* way
  from what the brief assumed. Confirmed, the cloth lane's correction #2 holds.

**`ChaosClothAsset.uplugin`:13** — `"EnabledByDefault": false`.
So `ChaosClothAsset` being "mounted" is purely transitive, and its `.uplugin`
never asks for the editor core. Nothing in the current chain will ever surface
the editor shell. That is the root of the whole problem.

**`MeshResizing.uplugin`** — the one that should make a reader pause:

```
:13  "EnabledByDefault" : false,
:15  "IsExperimentalVersion" : true,
:19  { "Name": "MeshResizingCore",          "Type": "Runtime" },
:24  { "Name": "MeshResizingDataflowNodes", "Type": "Runtime" },
:29  { "Name": "MeshResizingEditorTools",  "Type": "Editor"  },
:34  "Plugins": [ Dataflow, GeometryCollectionPlugin, GeometryProcessing, HairStrands ]
```

### 1.2 Current mount state — 299 mounted plugins, today

`LogPluginManager: Mounting Engine plugin` lines of
`Saved\Logs\NightWithGrandpa.log` (opened 12:09:29 today) → **299** entries.

The 9 direct dependencies of `ChaosClothAssetEditorCore`:

| dependency | declared at | mounted now |
|---|---|---|
| `GeometryProcessing` | `EditorCore:30-33` | **YES** |
| `ChaosCaching` | `:34-37` | **YES** |
| `ChaosClothAsset` | `:38-41` | **YES** |
| **`ChaosClothAssetDataflowNodes`** | `:42-45` | **NO** |
| `ChaosCloth` | `:46-49` | **YES** |
| `MeshModelingToolsetExp` | `:50-54` | **YES** |
| `BaseCharacterFXEditor` | `:55-59` | **YES** |
| `Dataflow` | `:60-63` | **YES** |
| **`MeshResizing`** | `:64-67` | **NO** |

**7 of 9 mounted; the 2 that are missing are exactly the 2 the recommended diff
adds.** This reproduces the cloth lane's table on a 2.5-hour-newer log, which is
the corroboration I was asked for.

Second-order deps of `MeshResizing` — all 4 already mounted, so enabling it
costs nothing new: `Dataflow` YES · `GeometryCollectionPlugin` YES ·
`GeometryProcessing` YES · `HairStrands` YES.

Nearby plugins, for completeness — none is a viable substitute:

| plugin | mounted | why not |
|---|---|---|
| `ChaosClothAssetEditor` | NO | `FriendlyName` is literally **"Chaos Cloth Asset Editor (Deprecated)"**; `:6` says *"Deprecated plugin, please use the Chaos Cloth Asset Editor Core and Chaos Cloth Asset Usd Dataflow Nodes plugins instead."* Its `Modules` array is **empty** (`:15`) and it depends on `EditorCore` **plus** `ChaosClothAssetUsdDataflowNodes`, which would drag in `USDImporter` (also unmounted). Do not enable this. |
| `ChaosClothAssetUsdDataflowNodes` | NO | needs `USDImporter`; pulls the USD path for no benefit here |
| `ChaosClothAssetToolset` | NO | `EnabledByDefault: false`; I confirmed `AllToolsets.uplugin` does **not** name it, so enabling `AllToolsets` cannot reach it. Note it is a *downstream consumer* of `EditorCore` (it depends on it), so the recommended diff is a **prerequisite** for it, not a rival. |

### 1.3 Recommendation: `ChaosClothAssetEditorCore`, and the alternative is wrong

**Add `ChaosClothAssetEditorCore`.**

The decisive fact is structural, not a matter of taste: **the Dataflow node
library and the editor shell are not two halves of one thing.** The
`ChaosClothAssetDataflowNodes` plugin's *entire* reason to exist, per its own
`Description` at `:6`, is *"Dataflow node plugin required to edit a Cloth
Asset."* It is a **library of node types that the editor's Dataflow graph
consumes.** It contains no editor, no asset type, and no window. The shell that
owns the `ChaosClothAssetEditor` module and actually opens the Cloth Asset lives
in `ChaosClothAssetEditorCore` and is not reachable from the node plugin by any
path in the graph.

So the `ChaosClothAssetDataflowNodes` option has a second, sharper cost the
brief's framing does not mention: **under the recommended diff it is entirely
redundant.** `EditorCore:42-45` already lists it as a dependency. Adding both
entries to `.uproject` buys nothing and leaves two sources of truth for one
plugin — which is precisely the class of drift documented at
`Research\reaper_halo_resolution_2026-09-28.md` §5b, where REAPER's app-level
render settings silently overrode the project's. The lesson there generalises:
**a global override beats a local setting with no diagnostic.** One entry is
better than two.

**What you give up by not choosing it:** nothing. `EditorCore` is a strict
superset — it contains the node library's 5 dependencies plus itself. The
literal alternative is the smaller *edit*, not the smaller *surface*, and that
distinction is the whole argument.

**One honest cost of the recommendation**, which no document so far states:
`EditorCore:64-67` hard-requires `MeshResizing`, and `MeshResizing.uplugin:15`
carries `"IsExperimentalVersion": true`. **You are adding an experimental
plugin to the project to get the cloth editor.** Its 4 own dependencies are all
already mounted, so it will not pull anything else new, and it cannot affect a
build target because its modules are `Runtime`-typed but reached only through an
`Editor`-typed parent. But it is worth a conscious nod rather than a shrug, and
`MeshResizingCore` / `MeshResizingDataflowNodes` are `Runtime` modules — if this
ever reaches a cook, they will be compiled. It should not, because
`ChaosClothAssetEditorCore`'s modules are both `Type: "Editor"`, but that is the
kind of claim that deserves a real cook to confirm. **Flagged `UNVERIFIED` for
the cook, not for the editor.**

### 1.4 The diff — UNAPPLIED

Generated by patching a **copy** in `%TEMP%` and running real `diff -u`, not
hand-written. The result was parsed with `ConvertFrom-Json` to prove validity.

```diff
--- a/NightWithGrandpa.uproject
+++ b/NightWithGrandpa.uproject
@@ -73,6 +73,10 @@
 				"Win64",
 				"Linux"
 			]
+		},
+		{
+			"Name": "ChaosClothAssetEditorCore",
+			"Enabled": true
 		}
 	],
 	"TargetPlatforms": [
```

Tabs are literal tabs, CRLF line endings, matching the file.

**Validation of the patched result:** `ConvertFrom-Json` → **parses OK**;
`Plugins` count 11 → **12**; `Modules` count **1, unchanged**; the new entry
sorts last, which is fine because `Plugins` is not alphabetical today
(`ModelContextProtocol`, `AllToolsets`, `NVDECElectra`, …). The plugin browser
normalises the list on its next edit.

> **Apply order matters.** `rebuild_and_launch.ps1:9` kills the editor *first*.
> `cloth_physics_plan_2026-09-28.md` §3.4 is right that editing `.uproject`
> while the editor is open races the editor's own save. So: **kill → apply diff →
> build → relaunch.** Not apply-then-kill.
>
> No `SupportedTargetPlatforms` is needed: both `EditorCore` modules are
> `Type: "Editor"` with `PlatformAllowList: [Win64, Mac, Linux]`.

---

## 2. The `DefaultEngine.ini` fix — APPLIED

`Config\DefaultEngine.ini`, the `CompressionQuality` comment only. **Applied.**

### 2.1 The engine's actual words

`Engine\Source\Runtime\Engine\Classes\Sound\SoundWave.h`, line **427**, verbatim:

```cpp
/** Platform agnostic compression quality. 1..100 with 1 being best compression
 *  and 100 being best quality. ADPCM and PCM sound asset compression types
 *  ignore this parameter. */
UPROPERTY(Config, EditAnywhere, Category = "Info|Quality", meta = (DisplayName = "Compression",
          ClampMin = "1", ClampMax = "100",
          EditCondition = "SoundAssetCompressionType != ESoundAssetCompressionType::PCM && \
                           SoundAssetCompressionType != ESoundAssetCompressionType::ADPCM"),
          AssetRegistrySearchable)
int32 CompressionQuality;                                                    // :429
```

The old comment said **`1 = BEST QUALITY`**. The engine says **1 = best
*compression***. The old comment was **inverted**, and inverted in the dangerous
direction: an author reading it would set `1` on a lossy tier and ship the
**worst** file the encoder can produce, believing they had asked for the best.

### 2.2 Independent corroboration, not just a doc comment

`Engine\Source\Developer\AudioFormatOgg\Private\AudioFormatOgg.cpp`:

```
:20   #define VORBIS_QUALITY_MODIFIER   0.85
:79   float CompressionQuality = ( float )( QualityInfo.Quality * VORBIS_QUALITY_MODIFIER ) / 100.0f;
:80   CompressionQuality = FMath::Clamp( CompressionQuality, -0.1f, 1.0f );
:84   if( vorbis_encode_init_vbr( &vi, QualityInfo.NumChannels, QualityInfo.SampleRate, CompressionQuality ) )
```

`vorbis_encode_init_vbr`'s quality parameter runs **-0.1 (worst) → 1.0 (best)**.
The int is divided by 100 and passed straight through, monotonically. So a
**higher** `CompressionQuality` is unambiguously **better** quality. Two
independent sources — the header's prose and the encoder's arithmetic — agree,
and they agree against the file.

`EditCondition` at `:428` is the second half of "ignored": the field is not merely
unused for PCM/ADPCM, it is **greyed out** in the editor.

### 2.3 Proof the change touched no settings

```
$ git -C E:\GNight diff -U0 -- Config/DefaultEngine.ini | <assert every +/- line starts with ';'>
PASS: every changed line is an ini comment (';'). Zero setting values touched.

$ grep -n '^DefaultAudioCompressionType' Config/DefaultEngine.ini
649:DefaultAudioCompressionType=PCM          # unchanged
608:VoiPSampleRate=Normal24000Hz             # unchanged
653:AudioMixerSampleRate=48000               # unchanged
```

`19 insertions(+), 2 deletions(-)` — both deletions are comment lines inside the
block being corrected. Net `763 → 780` lines. **No value was touched, as
instructed.**

The replacement cites `SoundWave.h:427` (the authoritative doc comment) and
`:429` (the declaration) and `:428` (the `EditCondition`), states the corrected
direction explicitly, and says plainly that authoring `1` for a lossy tier ships
the worst file and `100` ships the best.

---

## 3. The restart-window checklist, in dependency order

Items marked **⚠ ACTION** must be done by the orchestrator. Everything else is
already on disk.

### Step 0 — Before anything: two hard gates

| # | gate | why | current state |
|---|---|---|---|
| 0.1 | **Editor must be CLOSED before the `.uproject` edit.** | the editor rewrites `.uproject` on save; the two race | `rebuild_and_launch.ps1:9` kills it first — **use the script, do not hand-roll** |
| 0.2 | **`PackageRestoreData.json` must be re-armed to `RestoreEnabled: false` before launch.** | with `true` the editor restores autosaves on the game thread, never enters `FEngineLoop::Tick`, binds `:8000` but never services HTTP ⇒ **every MCP call times out** (`rebuild_and_launch.ps1:1-5`) | **⚠ ACTION — currently `"RestoreEnabled": true`**, `LastWriteTime 10:53:38`. The trap is **armed right now.** Only `:24-32` clears it. |

### Step 1 — ⚠ ACTION: apply the `.uproject` diff

The diff in §1.4. One entry, `ChaosClothAssetEditorCore`. Nothing else in
`.uproject` changes.

*Why it needs the restart:* a plugin enabled mid-session is not mounted. Module
loading for a newly-enabled plugin happens during engine init; there is no
supported path to mount an Editor-type plugin at runtime. The graph resolver
that pulls transitive dependencies (`EditorCore:42-45` → the node plugin,
`:64-67` → `MeshResizing`) runs at the same point.

### Step 2 — ⚠ ACTION: run `_staging\rebuild_and_launch.ps1`, not a hand-rolled UBT

Per AGENTS.md §2.3, a live editor holds the Live Coding mutex and any UBT run
after it fails in <1 s with `Unable to build while Live Coding is active` and
**zero compile errors**. The script does kill (`:9-10`) → 6 s wait → build
(`:14`) → re-arm (`:24-32`) → relaunch (`:35-37`) → poll for a real HTTP 200
(`:41-50`).

### Step 3 — Nothing to do: the navmesh agent fix is already live

**Not staged-but-inert. Already landed and proved.** This is a correction to
`AGENTS.md` §4, which still lists *"Navmesh — Agent values not yet authored in
the correct config"* under "does not work".

On disk, `Config\DefaultEngine.ini` **:760-762** — the correct section, exactly
where AGENTS.md §2.4 says it belongs:

```ini
[/Script/NavigationSystem.NavigationSystemV1]
!SupportedAgents=ClearArray
+SupportedAgents=(Name="Default",…,NavDataClass="/Script/NavigationSystem.RecastNavMesh",
                  AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…)
```

`:753-759` documents exactly why the `!ClearArray` is mandatory (a bare `+`
appends, leaving the engine's `35/144` fallback at index 0). That reasoning is
correct and the line is there.

**Proof it took** — today's boot log, line 2995:

```
[2026.09.28-07.10.19:901][  0]LogNavigationDataBuild: Display:    RebuildAll building NavData:
  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
```

**`agent radius 44.0`**, not the `35.0` the fallback would produce. The 44/192
correction is live. Do not re-apply it, and do not cite it as pending. (The ini's
own `:720-722` records the earlier `144/35` measurement as the thing this fixed.)

### Step 4 — Nothing to do: the exposure *settings* already landed either

`DefaultEngine.ini:256-261` (in `[SystemSettings]`, so applied last and winning
at boot) and today's log both confirm them live:

| line | ini | log line | result |
|---|---|---|---|
| 256 | `r.DefaultFeature.AutoExposure=True` | 745 | took |
| 257 | `r.DefaultFeature.AutoExposure.Method=0` | 746 | took |
| 258 | `r.DefaultFeature.AutoExposure.Bias=1.000000` | 747 | took |
| 259 | `…ExtendDefaultLuminanceRange=False` | 748 | took |
| 260 | `r.DefaultFeature.LocalExposure.HighlightContrastScale=1.000000` | 749 | took |
| 261 | `…ShadowContrastScale=1.000000` | 750 | took |

Six `Set CVar` lines, no `did not take`, no `ignored`. **The exposure knobs are
live and require no restart.**

### Step 5 — ⚠ DECISION (owner's call): disable auto-exposure?

The one open item in this window, and it is **not** mine or the orchestrator's to
decide.

`Research\CAPTURE_EXPOSURE_ARTIFACT.md:58-65` queues it verbatim:

> *"For a night-survival horror game, auto-exposure is arguably the wrong
> default anyway: the player's view brightening as they walk into a dark corner
> is both a horror-genre and a gameplay defect. Disabling it project-wide
> (`r.DefaultFeature.AutoExposure=False` in `DefaultEngine.ini`, applied at
> startup, so it needs a restart window) would make every future capture
> deterministic and linear. Queued for the next build/restart window."*

It is **staged (decided-in-principle, not authored) and inert.** If it is to
happen in this window, it is a one-line change to `DefaultEngine.ini:256`.

**State the tradeoff, do not hide it.** Setting it `False` buys deterministic
capture and stops the "walk into a dark corner → screen brightens" read. It costs
a real art obligation: **every level's lighting must then be authored to a fixed
exposure**, and the current values were tuned while auto-exposure was masking
them. The doc's own A/B (`:23-26`) shows authored 7 lux and boosted 15 lux are
"visually indistinguishable" *only because the eye adapted*. Freeze the eye and
that equivalence disappears — the park may well need a genuine relight pass. It
also makes the game harsher to look at in bright rooms, which is a design
consequence, not a technical one.

**My read:** do it, but treat the relight as a known follow-up rather than a
surprise, and put it in the same window so the two cvars never disagree on disk.
**The owner's call.**

### Step 6 — Nothing to do now, but it is queued into *this* window: the physics applier

`cloth_physics_plan_2026-09-28.md` §3.4 already sequences it with the plugin
diff, and the script exists on disk (`_staging\blender\apply_physics_table_ue.py`,
4644 B, 10:09:38). It can only run *inside* the editor, so it lands after Step 2.

It needs **two** editor sessions, not one — `PHYSICS_REBUILD.md:382` records that
`UPhysicsAsset::PostLoad` rebuilds `BodySetupIndexMap`, so the level must be
closed and reopened before the 24 bodies are queryable:

```
kill → apply .uproject diff → build → launch          (Step 2)
      → run apply_physics_table_ue.py
      → close and relaunch the editor
      → only then judge in PIE
```

This is the main reason the window must not be squandered on a partial restart.

---

## 4. Verification after the restart — specific reads, not "looks right"

### 4.1 Immediately after the relaunch, from the log

1. **The two new plugins are mounted.** In the *new*
   `Saved\Logs\NightWithGrandpa.log`:

   ```powershell
   Select-String -Path 'E:\GNight\Saved\Logs\NightWithGrandpa.log' `
     -Pattern 'LogPluginManager: Mounting Engine plugin (ChaosClothAssetEditorCore|ChaosClothAssetDataflowNodes|MeshResizing)$'
   ```
   **Expect exactly 3 hits, one per name.** Zero or fewer ⇒ the diff did not
   land or the editor was not restarted. This is the single most important read
   in this document.

2. **The editor shell module actually loaded.** Plugin mounted ≠ module loaded:

   ```powershell
   Select-String -Path '…log' -Pattern "InternalLoadLibrary: 'ChaosClothAssetEditor('"
   ```
   **Expect 1 hit.** The DLL path must be
   `…/Engine/Plugins/ChaosClothAssetEditorCore/Binaries/Win64/UnrealEditor-ChaosClothAssetEditor.dll`
   — if it points anywhere else, the wrong plugin got enabled.

3. **No mount errors.** `Select-String -Path '…log' -Pattern 'Failed to load.*ChaosCloth|Missing.*ChaosCloth'`
   ⇒ **expect 0 hits.** A dependency that fails to load is the failure mode a
   mounted-plugins check cannot see.

4. **MCP is actually serving, not just bound.** The `PackageRestoreData` trap
   binds `:8000` and *still* fails. `rebuild_and_launch.ps1:48` only prints
   `MCP serving (HTTP 200)` on a real 200, so the script's own last line is the
   check. If it printed `MCP NOT serving`, the re-arm at `:24-32` did not hold.

5. **Regression guard on the mount count.** 299 mounted before. Expect
   **302** after (299 + `ChaosClothAssetEditorCore` + `ChaosClothAssetDataflowNodes`
   + `MeshResizing`). Any other delta means something else changed:

   ```powershell
   (Select-String -Path '…log' -Pattern 'LogPluginManager: Mounting Engine plugin').Count
   ```

### 4.2 In the editor, via MCP (after 4.1 passes)

6. **The Cloth Asset editor shell is reachable.** `ChaosClothAssetEditor`
   registered its asset editor. Open a skeletal mesh that carries a cloth
   section and confirm the Cloth Asset editor opens rather than falling back to
   the generic one. If it does not, §6 item 8 of the cloth plan applies —
   the dependency graph is proven from disk, the *UI* is a runtime question.
7. **The Dataflow node library is present**, which is the downstream proof that
   `MeshResizing` resolved. A graph node from that library visible in the cloth
   graph ⇒ `ChaosClothAssetDataflowNodes` **and** `MeshResizing` both loaded.
8. **Navmesh agent is still 44/192** after the restart — the restart is a
   `SetConfig` path and could in principle disturb it. Re-read the boot log
   for `LogNavigationDataBuild` and confirm `agent radius 44.0` still appears.
9. **Body count is 24** if Step 6 ran: `PhysicsAsset` body count via MCP, plus
   the applier's own logged warning list (the cloth plan §6 item 4 flags that
   UE's generator may skip a borderline bone; the applier warns on any
   `QueryAndPhysics` row it cannot find).

### 4.3 Do not measure brightness this window

`CAPTURE_EXPOSURE_ARTIFACT.md:39-42` retracts three specific findings — the
"86.7-89% pure black" sky, the "0.17-0.19 luminance" park centre, and the
"~95% black" factory interior. All are unadapted-exposure artifacts. If a
capture-based verdict is wanted in this window, the doc's rule (`:46-56`)
applies: hold the camera still, sleep ≥10 s or take 3+ captures, **use the last
one**, and the cheap programmatic settle check is that 3 captures of one pose
differ in byte size only if exposure is still moving.

---

## 5. Summary table — what is restart-gated, and what is not

| item | restart-gated? | state | who |
|---|---|---|---|
| `ChaosClothAssetEditorCore` in `.uproject` | **YES** | diff ready, **UNAPPLIED** | orchestrator |
| `ChaosClothAssetDataflowNodes` (transitive) | **YES** | pulled by the above | — |
| `MeshResizing` (transitive) | **YES** | pulled by the above; **experimental** | — |
| `PackageRestoreData.json` re-arm | **YES** | **`RestoreEnabled: true` — armed now** | orchestrator / script |
| `r.DefaultFeature.AutoExposure=False` | **YES** | **not authored — owner's decision** | owner |
| `apply_physics_table_ue.py` | **YES** (needs a *second* launch) | script on disk, never run | orchestrator |
| Navmesh `SupportedAgents` 44/192 | was YES | **ALREADY LANDED** — log:2995 `agent radius 44.0` | nobody |
| Exposure cvars `Method`/`Bias`/etc. | was YES | **ALREADY LANDED** — log:745-750 | nobody |
| `CompressionQuality` comment | no | **APPLIED**, comments only | done |
| DLSS/NGX cvars | was YES | **ALREADY LANDED** — log:650-654, no `did not take` | nobody |

---

## 6. Corrections to the project's own records, for the orchestrator

I do not own these files; reporting only.

1. **`AGENTS.md` §4 "Does not work" table, Navmesh row** — reads *"Agent values
   not yet authored in the correct config; 4 further navmesh defects open."*
   The first clause is **false** as of today's 12:09 boot. `DefaultEngine.ini`
   `:760-762` authors it and log:2995 proves `agent radius 44.0`. §2.4 of the
   same file describes the correct mechanism accurately — the §4 row just was
   not updated. The "4 further navmesh defects" clause is **not** something I
   checked and stays as-is.
2. **`AGENTS.md` §2.4** is correct and needs no change; this document's §3
   Step 3 is the evidence that it has been *acted on*.
3. **`Research\CAPTURE_EXPOSURE_ARTIFACT.md:58-65`** — its queue entry is still
   accurate. Not stale. It is the only item in this window that is a genuine
   decision rather than a mechanical step.
4. **The cloth lane's hunk header `@@ -74,6 +74,12 @@` is off.** The real
   generated hunk is `@@ -73,6 +77,10 @@` — different line, and `+10` not
   `+12` because the closing `}` of the last entry is reused as context rather
   than deleted. Cosmetic, but anyone applying that header by hand will produce a
   wrong file. Use the `diff -u` output in §1.4.
5. **`cloth_physics_plan_2026-09-28.md` §3.1 measured a 09:37 log.** Mine is
   the 12:09 boot. Every mount verdict agreed, which is the useful result: the
   recommendation does not depend on which log you read.

## 7. What I could NOT verify without the editor

Stated plainly, so none of it is cited as done.

| # | item | why it needs the editor |
|---|---|---|
| 1 | That `ChaosClothAssetEditor` opens a working Cloth Asset editor on 5.8.3 | the `.uplugin` graph is proven from disk; the UI is a runtime question (cloth plan §6 item 8) |
| 2 | That `MeshResizing` compiles in a **cook** | its `MeshResizingCore` and `MeshResizingDataflowNodes` are `Runtime` modules reached only via an `Editor` parent. Should not cook; **not proven** |
| 3 | That the navmesh agent survives the restart | it is live now; the restart re-runs `SetConfig`. Cheap to re-read (§4.2 #8) |
| 4 | Anything about the physics table's 24 bodies | the applier has never been executed |
| 5 | Any lighting or exposure verdict | see §4.3 — unadapted captures are unmeasurable |
| 6 | Whether PIE has ever run | I did not touch PIE, and it is not in this window |

## 8. Files

| file | what I did |
|---|---|
| `Config\DefaultEngine.ini` | **edited** — compression-quality comment only, lines 622-640. 19+/2-, every line a comment, verified by assertion and by `git diff` |
| `Research\restart_window_2026-09-28.md` | **written** — this file |
| `NightWithGrandpa.uproject` | **read only.** Diff generated against a `%TEMP%` copy and left unapplied |
| everything else | read only |

Untracked, outside the workspace, and left in place as evidence:
`%LOCALAPPDATA%\Temp\opencode\uproj_diff\{a,b}.uproject` — the pre- and
post-patch copies the §1.4 diff was generated from.
