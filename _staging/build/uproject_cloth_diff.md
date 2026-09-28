# `.uproject` diff — enabling Chaos Cloth (outcome #9)

**Target file:** `E:\GNight\NightWithGrandpa.uproject`
**Engine:** UE 5.8.3 · CL 58210709 · `C:\Users\Ignat\UE5.8\UE_5.8`
**Written:** 2026-09-27
**Hand-off step for the main thread.** This file was NOT modified by the cloth agent
(the task forbade touching it). Apply the edit below, then restart the editor.

---

## 1. Current plugin list — read from disk, `NightWithGrandpa.uproject:16-77`

Eleven entries, in file order:

| # | Name | Enabled | Lines |
|---|---|---|---|
| 1 | `ModelContextProtocol` | true | 17-20 |
| 2 | `AllToolsets` | true | 21-24 |
| 3 | `NVDECElectra` | true | 25-28 |
| 4 | `NVCodecs` | true (+`Win64`,`Linux`) | 29-36 |
| 5 | `RivermaxMedia` | true (+`Win64`,`Linux`) | 37-44 |
| 6 | `OptiXDenoise` | true | 45-48 |
| 7 | `RivermaxSync` | true (+`Win64`,`Linux`) | 49-56 |
| 8 | `DLSS` | true | 57-60 |
| 9 | `Streamline` | true | 61-64 |
| 10 | `DLSSMoviePipelineSupport` | true | 65-68 |
| 11 | `ExternalGPUStatistics` | true (+`Win64`,`Linux`) | 69-76 |

**`ChaosClothAsset` is absent. So are `ChaosClothAssetDataflowNodes`, `ChaosCloth`,
`Dataflow` and `GeometryCache`.** Without `ChaosClothAsset` there is no cloth asset
class at all; `UChaosClothAsset` lives in the plugin, not in `Engine\Source` —
`chaos_cloth_setup_spec_2026-09-27.md` §2.1 documents that
`Engine\Source\Runtime\Engine\Classes\PhysicsEngine\ChaosClothAsset.h` does not
exist in this install.

---

## 2. ⚠ The spec says one entry. It takes two. Here is the proof.

`chaos_cloth_setup_spec_2026-09-27.md` §2.2 concludes *"Enabling the parent pulls the
children, so one entry suffices"* and gives a single JSON object. **That is wrong in
this install.**

`Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin` declares exactly four
plugin dependencies:

```json
"Plugins": [
    { "Name": "ChaosCloth",      "Enabled": true },
    { "Name": "GeometryCache",   "Enabled": true },
    { "Name": "Dataflow",        "Enabled": true }
]
```

`ChaosClothAssetDataflowNodes` **is not among them.** It is a separate plugin at
`Engine\Plugins\ChaosClothAssetDataflowNodes\`, and its own `.uplugin` `Description`
field reads:

> "Dataflow node plugin required to edit a Cloth Asset."

It is the sole provider of the module `ChaosClothAssetDataflowNodes`, which contains
every node struct the Cloth Editor graph is made of —
`FChaosClothAssetSkeletalMeshImportNode_v2` (`SkeletalMeshImportNode.h:15`),
`FChaosClothAssetSetPhysicsAssetNode` (`SetPhysicsAssetNode.h:15`),
`FChaosClothAssetSimulationMaxDistanceConfigNode`
(`SimulationMaxDistanceConfigNode.h:11`), `FChaosClothAssetSelectionToWeightMapNode`
(`SelectionToWeightMapNode.h:13`), and ~70 more.

This is not academic. The engine ships `DF_SkeletalMeshClothTemplate.uasset`, and its
name table is built entirely out of those node types — a FName-table scan of that
file returns `FChaosClothAssetSkeletalMeshImportNode_v2`,
`FChaosClothAssetSimulationDampingConfigNode`,
`FChaosClothAssetSimulationMaxDistanceConfigNode`,
`FChaosClothAssetSimulationSelfCollisionSpheresConfigNode`,
`FChaosClothAssetSetPhysicsAssetNode` and no others from that family. Cloning that
template with the node module unloaded yields a graph whose nodes cannot be
instantiated. The Cloth Editor would open empty or refuse to evaluate.

**Order in the array does not matter** to the plugin manager; the two entries are
independent leaves.

---

## 3. The exact edit

### BEFORE — `NightWithGrandpa.uproject:69-81` (verbatim from disk)

```json
		{
			"Name": "ExternalGPUStatistics",
			"Enabled": true,
			"SupportedTargetPlatforms": [
				"Win64",
				"Linux"
			]
		}
	],
	"TargetPlatforms": [
		"Windows"
	]
}
```

### AFTER

```json
		{
			"Name": "ExternalGPUStatistics",
			"Enabled": true,
			"SupportedTargetPlatforms": [
				"Win64",
				"Linux"
			]
		},
		{
			"Name": "ChaosClothAsset",
			"Enabled": true
		},
		{
			"Name": "ChaosClothAssetDataflowNodes",
			"Enabled": true
		}
	],
	"TargetPlatforms": [
		"Windows"
	]
}
```

That is the entire change: **two objects appended to the `Plugins` array, plus one
comma** after the `ExternalGPUStatistics` object. No other key is touched.
`FileVersion`, `EngineAssociation`, `Category`, `Description`, `Modules` and
`TargetPlatforms` are all left exactly as they are.

### Why no `SupportedTargetPlatforms` on the new entries

Both plugins are `Type: Runtime` / `Type: Editor` with no platform allow-list on
`ChaosClothAsset`'s runtime modules, and the project already restricts itself to
`"TargetPlatforms": ["Windows"]` (line 78-80). Adding an allow-list would be
speculative. **UNVERIFIED:** whether a Win64-only build of the shipping target would
strip the Dataflow-nodes module — that module is `Type: Editor`, so it is not cooked
at all. Settle it with:

```powershell
Select-String -Path E:\GNight\NightWithGrandpa.uproject -Pattern 'ChaosClothAsset'
```

---

## 4. Editor restart is mandatory

Enabling a plugin writes the `.uproject`, and the module list is resolved at startup.
A running editor will **not** pick up a new plugin: there is no hot-load path for a
module that was not in the dependency graph at boot, and `unreal.ChaosClothAsset`
simply will not exist in the Python namespace of the live session.

Sequence:

1. Apply the edit above.
2. **Fully quit the editor** (not just close the level; the process must exit).
3. Start the editor normally.
4. Re-verify with gate V0 below.

### Gate V0 — proof the plugins actually loaded

A `Set CVar` line reading `deferred - dummy variable created` proves **nothing** about
whether a plugin loaded; `AGENTS.md` §2.6 documents that distinction and it applies
here verbatim. Use these instead:

```powershell
# (a) declared — must return 2 hits
Select-String -Path E:\GNight\NightWithGrandpa.uproject -Pattern 'ChaosClothAsset'

# (b) loaded — look for the module load lines, not dummy cvars
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'ChaosClothAssetDataflowNodes|ChaosClothAssetEngine|Dataflow'

# (c) the decisive test — run this in the UE Python console
py "import unreal; print(hasattr(unreal,'ChaosClothAsset'), hasattr(unreal,'ChaosClothAssetFactory'), hasattr(unreal,'DataflowBlueprintLibrary'))"
```

**Pass condition for (c): `True True True`.** This is the same check
`setup_cloth.py` runs as precondition P0, and it is the only one of the three that
cannot lie: Python reflects a class only after UHT generated it and the owning module
loaded.

---

## 5. ⚠ Re-verify everything after the restart

Adding two plugins shifts module load order and therefore DDC keys, shader
compilation and the plugin-derived config pass. The following were green before and
**must be re-checked after**, not assumed:

| # | Item | How |
|---|---|---|
| 1 | `ModelContextProtocol` on `:8000` still answers | `Test-NetConnection 127.0.0.1 -Port 8000`. If the editor starts but the port is dead, check `Saved\Autosaves\PackageRestoreData.json` for `"RestoreEnabled": true` **first** — that is the documented cause in `Research/MCP_EDITOR_8000_DIAGNOSIS.md`, and it is independent of this diff. |
| 2 | DLSS SR + RR still live | `Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'DLSS supported\|lowLatencyAvailable\|NGX DLSS Feature'` — expect `DLSS-SR=1 DLSS-RR=1` and `DenoiseMode=DLSSRR` |
| 3 | Reflex still on | `Select-String … -Pattern 't\.Streamline\.Reflex'` — prefix is `t.`, not `r.` (`AGENTS.md` §2.6) |
| 4 | Both levels still load | `L_ParkNight.umap` (103,678 B) and `L_FactoryNight.umap` (75,180 B) under `Content\GrandpaNight\Maps\`. `GameDefaultMap` points at `L_ParkNight`. |
| 5 | The menu still works | The main menu is UMG, and UMG loads after plugin modules. Open it once in PIE. |
| 6 | `GN_Grandpa` still 24 bones and 4 AnimSequences | `LORE.md:249`, `CAP_HOOD_RULING.md:93-96` |
| 7 | `GN_Grandpa.uasset` **not** re-imported | Cloth paint binds to the current import; a re-import destroys it (spec R7, `ARCHITECTURE.md:567-589`) |

Items 1-3 are the ones that actually regress on plugin edits. Do not skip them because
the diff looks cloth-local.

---

## 6. Rollback

Delete the two objects and the trailing comma. No `.uasset`, no `Config/`, no
`Source/` change is coupled to this edit, so rollback is complete on its own — but
any `CL_GN_HoodCloak` asset created while the plugins were on becomes unloadable, so
delete it too:

```
Content\GN_Character\Cloth\CL_GN_HoodCloak.uasset
```
