# UI BUILD CHECKLIST — MCP call sequence for `WBP_*` widget assets

**Owner:** the editor-owning agent. **Written by:** the UI lane, which could not run the editor (another lane held it exclusively).
**Companion spec:** `E:\GNight\Research\UI_SPEC.md`. Every step below points at a §-number there.
**Endpoint:** `http://127.0.0.1:8000/mcp` (streamable HTTP, **not** stateless).

---

## 0. READ THIS FIRST — three things that will waste an hour if you skip them

### 0.1 ⛔ `AssetTools` has NO `create_asset`. Confirmed.
The full 21-tool list is in `_staging/mcp_tool_inventory.md:194-198`:
`find_assets · save_assets · load_asset · exists · get_asset_class · delete · move · duplicate · get_dependencies · get_referencers · is_dirty · can_edit_asset · is_checked_out · get_metadata_tags · update_metadata_tags · get_asset_tags · list_folders · create_folder · get_plugin_content_paths · read_file · write_file`

**There is no create.** A previous agent reported this; it is correct, and it is the reason widget creation cannot be one obvious call. What *does* create an asset:
- **`BlueprintTools.create`** — a Widget Blueprint **is** a Blueprint (`UWidgetBlueprint` derives from `UBlueprint`), so this is the path. It is listed at `mcp_tool_inventory.md:184`.
- `UMGToolSet.UMGToolSet` — a registered toolset (`mcp_tool_inventory.md:130`) whose name promises exactly this job.

⚠ **Neither `BlueprintTools.create`'s schema nor `UMGToolSet`'s tool list is in the inventory file.** I am not going to invent their parameter names. **Step 1 below is not optional — it is how you get the real schemas.**

### 0.2 ⚠ Two Windows traps, both already paid for once
From `mcp_tool_inventory.md:63-72`:
1. **Never pass JSON on the `curl` argv** — Windows eats the double quotes, the server replies `{"code":-32700,"message":"Invalid JSON body!"}`. Write the body to a temp file and use `--data-binary @file`. The shipped lib does this.
2. **`Get-Content -Raw` without `-Encoding utf8` turns every Cyrillic `type_id` into `????`.** ⚠ **This one is critical for this task specifically** — every string in this UI is Russian. Use the shipped lib, which reads UTF-8.

**Use the client that already works** (`mcp_tool_inventory.md:46-61`):
```powershell
. 'E:\GNight\_staging\unreal_mcp_lib.ps1'
Invoke-UE -Toolset '<qualified toolset>' -Tool '<tool>' -ToolArgs @{ ... }
```

### 0.3 ⚠ Do NOT run these in an editor viewport
A UMG HUD exists **only in PIE.** `GAMEPLAY_LOOP.md` §9.3 records `shots_nopie.json` (138 B) as the artifact of a lane screenshotting the editor viewport and finding no HUD. Every verification below uses `StartPIE` + `CaptureViewport`. `CaptureViewport` must be called **while PIE is running** — there is no separate PIE-screenshot tool.

---

## 1. Discovery — do this first, and do not skip it

```powershell
# 1a. What toolsets exist right now (52 register over ~90 s; the list grows)
Invoke-UnrealMcp -Method 'tools/list' | Out-File "$env:TEMP\ui_tools.json" -Encoding utf8

# 1b. THE CRITICAL ONE — the UMG toolset's real tool names and schemas.
Invoke-UE -Toolset '' -Tool 'describe_toolset' -ToolArgs @{ toolset_name = 'UMGToolSet.UMGToolSet' }

# 1c. The asset-creation call
Invoke-UE -Toolset '' -Tool 'describe_toolset' -ToolArgs @{ toolset_name = 'editor_toolset.toolsets.blueprint.BlueprintTools' }
#    -> read the `create` entry's inputSchema

# 1d. Property read/write (schemas ARE known — see §2)
Invoke-UE -Toolset '' -Tool 'describe_toolset' -ToolArgs @{ toolset_name = 'editor_toolset.toolsets.object.ObjectTools' }
```

**Gate:** you cannot write a single line of this checklist until 1b and 1c have returned. If `UMGToolSet.UMGToolSet` turns out to be empty or unregistered at the current boot, **say so in your report and fall back to `BlueprintTools.create` + `ObjectTools`**, which is the slower but fully-known path.

**Useful server behaviour** (`mcp_tool_inventory.md:96`): call *any* tool with `arguments:{}` and the server returns the required-parameter list in its error. That is a free schema probe.

---

## 2. Schemas you can rely on (verified, copy verbatim)

```json
// ObjectTools.set_properties  — NOTE: `values` is a JSON *STRING*, not an object
{"instance": {"refPath":"<object>"}, "values": "<JSON *string* of {prop:value}>"}   -> {"returnValue": <bool>}

// ObjectTools.get_properties
{"instance": {"refPath":"<object>"}, "properties": ["<string>", ...]}               // array REQUIRED

// ObjectTools.list_properties
{"instance": {"refPath":"<object>"}}                                                -> full property dump

// AssetTools.create_folder
{"path": "<string>"}                                                                 // [VERIFY name — inferred from tool name]

// AssetTools.exists / load_asset
{"path": "<string>"}   /   {"asset_path": "<string>"}

// AssetTools.save_assets  *** THE LANDMINE ***
{"asset_paths": ["<array of strings>"]}        // MUST be an array. A bare string string
                                              // returns an error. This was diagnosed once already.

// AssetTools.find_assets
{"folder_path": "<string>", "class_name": "<string>", ...}   // "" = whole project

// BlueprintTools.compile_blueprint
{"blueprint": {"refPath":"<BP>"}, "warnings_as_errors": false}

// EditorToolset.EditorAppToolset.StartPIE
{"options": {"bSimulate": false,
             "playMode": "PlayMode_InViewPort",   // or _InEditorFloating, _Simulate, _InNewProcess
             "warmupSeconds": 2,
             "startTransform": {...}}}            // optional

// EditorToolset.EditorAppToolset.CaptureViewport
{"captureTransform": {"location":{...},"rotation":{...},"scale":{...}},
 "annotations": {"gridSpacing":0,"gridExtent":0,"gridHeight":0,
                 "maxLabelDistance":0,"classFilter":null,"maxLabels":0},   // REQUIRED
 "bShowUI": false}
// decode: [IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($o.image.data))
```

---

## 3. Ordered build sequence

> Rule for the whole list: **create → set the C++ parent (if any) → build the tree → set properties → compile → save → verify in PIE.** Never batch-save; a mid-sequence compile error is far easier to localise unsaved.

### Step 0 — folders
```
AssetTools.create_folder  "/Game/GrandpaNight/UI"          -> WBP_* live here
AssetTools.create_folder  "/Game/GrandpaNight/UI/HUD"
AssetTools.create_folder  "/Game/GrandpaNight/UI/Menus"
AssetTools.create_folder  "/Game/GrandpaNight/UI/Settings"
AssetTools.create_folder  "/Game/GrandpaNight/UI/Common"
```
⚠ `Content/UI` is mentioned in some docs; **`Content/GrandpaNight/UI` is the path that matches the existing `Content/GrandpaNight/Maps/`.** Confirm with the content lane before creating, so you do not end up with two UI roots.

### Step 1 — `WBP_Subtitle` · UI_SPEC §5.3 · **the only one with a C++ parent**
1. Create the asset as a **Widget Blueprint** whose parent class is `GNSubtitleWidget`. ⚠ **This requires `UGNSubtitleWidget` to be compiled first** — it is written but not yet built. A full editor target build is the C++ lane's step; **if the class is not in the class list, stop and report that, do not fall back to a plain UUserWidget** (the C++ half is the whole point).
2. Tree — exact, and the name is load-bearing:
   ```
   CanvasPanel  (root)
   └ SizeBox                       WidthOverride 1280 · MaxDesiredHeight 80
      └ TextBlock   NAME = "SubtitleText"     <-- must be exactly this
   ```
   `meta=(BindWidget)` is **non-optional**, so a wrong or missing name is a **compile error**, which is the intended behaviour. If the WBP compiles with the name wrong, something is off with the class selection.
3. `SubtitleText` properties — `SetFont` Roboto 30, `SetColorAndOpacity` `#E8E4DA`, `SetShadowOffset (2,2)`, `SetShadowColorAndOpacity (0,0,0,0.85)`, `SetJustification Center`, `SetAutoWrapText true`, `SetWrapTextAt 1280`, `SetLineHeightPercentage 1.15`, `SetTextOverflowPolicy Ellipsis`.
4. ⚠ **Do NOT set the WBP's Tick Frequency.** It must stay `Auto` — any other value *disables* ticking and every subtitle in the game silently dies. Verified: `UserWidget.cpp:2348` leaves `bCanTick = false` for any non-`Auto` value. UI_SPEC §5.3 and the class header both carry this warning.
5. `AssetTools.save_assets {"asset_paths":["/Game/GrandpaNight/UI/HUD/WBP_Subtitle"]}`
6. **Verify S1** (UI_SPEC §8): PIE → `Play Voice Line` on the subsystem → shoot. Then switch language mid-line and shoot again.

### Step 2 — `WBP_ListenVignette` · UI_SPEC §4 · the highest-value widget
1. Create a plain **Widget Blueprint** (parent `UserWidget`, no C++).
2. Tree — back to front, Z 0, `Hit Test Invisible` on the root:
   ```
   CanvasPanel
   ├ Image   "VigEdge"    radial-gradient brush · Image Size 1920x1080 · tint #000000
   ├ Border  "VigTop"     anchor top-stretch    · Height 12% · #000000 @ 0.55
   ├ Border  "VigBottom"  anchor bottom-stretch · Height 12% · #000000 @ 0.55
   └ Image   "VigPulse"   centred · soft ring · opacity 0.10
   ```
3. ⛔ **The radial-gradient brush resource does not exist** — you must create a 256×256 radial gradient texture (`Content/GrandpaNight/UI/Common/T_RadialGradient`) and set `Tiling: No Tile`. There is no art in `Content/` at all today.
4. ⚠ **`VigEdge`/`VigTop`/`VigBottom`/`VigPulse` are MY names, not engine names.** They are so the Blueprint logic has something to address. Rename freely; they are not a contract.
5. `UWidgetAnimation`s: `Anim_Listen_In` (0.18 s — edge 0→0.82, letterbox slide-in, pulse 0.86→1.0) and `Anim_Listen_Out` (**0.30 s**, deliberately slower).
6. **Verify S2** (UI_SPEC §8): hold listen → shoot → release → shoot. ⛔ **Assert no pixel indicates a direction.**

### Step 3 — `WBP_NightClock` · §3.2
`CanvasPanel` → `SizeBox 200x48` (top offset 40, align 0.5/0) → `TextBlock "ClockText"`, Roboto Medium 26, `#C8C2B4`, shadow (1,1) @ 0.8, letter-spacing +4.
⚠ **Do not drive this from `OnGameHourPassed`.** `BEAT_SHEET.md:153` has never seen it fire in PIE. Poll `GetCurrentGameHour()` in the widget's own tick. Format with `FString::Printf("%02d:%02d")` — **not** `FText::AsNumber`, which would localise and group the digits.
Expose one `float Phase1Dim` parameter (default 1.0; set to 0.5 in `L_ParkNight`).
**Verify S3.**

### Step 4 — `WBP_StaminaBar` · §3.3
`CanvasPanel` → `SizeBox 320x8` (bottom offset 120, align 0.5/0) → `Overlay` → `Border "Track"` (`#1A1814`) + `Border "Fill"` (colour driven by value).
⛔ **Not a `UProgressBar`** — it cannot be made to read as a Soviet industrial gauge.
`UWidgetAnimation` `Anim_Pulse2Hz` (scale 1.0→1.06, opacity 0.75→1.0) for the `<0.2 + breath-held` state.
⚠ **Half this widget is blocked:** the breath skin needs `bInHideVolume`, which **does not exist** (UI_SPEC §9 item 5). Build the sprint skin, `Collapsed` the rest, and report the block. **Do not fake a hide-volume variable.**
**Verify S4** — the `Collapsed`-in-base-loop assertion is the important one.

### Step 5 — `WBP_FlashlightBattery` · §3.4 · ⛔ **SPEC ONLY**
Layout is final in §3.4 so it is drop-in, but **there is no battery variable, no drain rate and no pickup anywhere in `Source/`.** Create nothing. Report the block. (UI_SPEC §9 item 6.)

### Step 6 — `WBP_ObjectiveLine` · §5.2
`CanvasPanel` → `SizeBox 900` (top offset 96, align 0.5/0) → `TextBlock "ObjectiveText"`, Roboto italic 24, `#B0AA9C`, shadow (1,1), auto-wrap 900, max 2 lines.
One `FText ObjectiveText` variable set by the **level Blueprint**. `UWidgetAnimation` `Anim_Objective`: fade in 0.6 s → hold 2.8 s → fade out 0.6 s.
**Verify S6.**

### Step 7 — `WBP_CrouchIndicator` · §5.1 · **build last**
`TextBlock` only, Roboto Condensed Bold 18, uppercase, `#8A8578` @ 0.7, bottom-centre offset 152. No icon — `Content/` has no art.
Source: `IsCrouched()` (built-in `ACharacter`). **Consider never building this** — §5.1 says so.

### Step 8 — `WBP_DeathCard` · §5.4
`Border` fullscreen `#000000` → centred `TextBlock "DeathText"`, Roboto Light 34, `#6E6A60`: **«дождь продолжается»** (GDD-approved, `GDD.md:45`).
`UWidgetAnimation`: black fade 1.2 s → text in at +2.0 s → hold 6 s → prompt.
⛔ **Assert the negative:** no score, no retry button, no "YOU DIED". `GDD.md:45` explicitly rejects them. Screenshot S7 is the gate.
⚠ The death **path** is contested — `GAMEPLAY_LOOP.md` §8.1 finds it forked with the AI taking the broken branch. Verify the trigger before wiring the caller.

### Step 9 — `WBP_PauseMenu` · §5.5
Full-screen `Border #000000 @ 0.72` + an inset 1 px `#3A3630` border (40 px) → centred `VerticalBox` 420 wide, 5 `Button`+`TextBlock` rows (§5.5 has the copy). Roboto Condensed 28 headers / 22 rows, 12 px spacing.
⚠ Buttons must be `IsFocusable` and accept **both** keyboard and gamepad accept — an input-unbound project (todo #0) means a keyboard-only menu can trap the player.
**Verify S8.**

### Step 10 — `WBP_SettingsMenu` · §6
`Border #0C0B0A @ 0.90` → `VerticalBox` 720 → header + tab `HorizontalBox` (4 `Button`s) + **`WidgetSwitcher` "SettingsTabs"** (4 children) + footer (Apply / Restore Defaults / Back).
Tab bodies: **Graphics** (§6.1 table — 6 `ComboBoxString`/`CheckBox` rows + the 4 parent `UGameUserSettings` rows), **HDR** (§6.6), **Audio** (⛔ blocked — no volume/subtitle-scale settings exist, §6.1), **Controls** (§7 — static `[DRAFT]` text, todo #0).
Tab switching: `SettingsTabs->SetActiveWidgetIndex(n)`.
⚠ **`[VERIFY]` the Designer control names before building the tab strip.** The `WidgetSwitcher` *class* exists (`Components/WidgetSwitcher.h`, verified) but the UMG editor's palette entry names are version-specific and the `umg` skill warns about exactly this. I could not confirm them without the editor.
**Verify S9** — every row must read back the *actual* value from `UGNGameUserSettings`, and the DLSS rows must be **enabled**.

### Step 11 — `WBP_HDRCalibration` · §6.6-6.7
Full-screen `Border #000000` (mandatory — clean near-black is the comparison anchor) → `VerticalBox`: Panel 1 white `Image` (`SizeBox 320x240`), Panel 2 emissive `Image` (custom material, `ScalarParameter = TargetNits/PaperWhiteNits`), Panel 3 UI-luminance toggle + slider, then a `TextBlock "RevertCountdown"`.
⚠ **The emissive material does not exist and must be authored** — and whether UMG clamps emissive >1.0 in HDR composition is `[UNCITED]` (plan §6 item 3). If it clamps, the fallback is a scene-space quad in front of a calibration camera. Stage F (.exr) is the closure test.
⛔ **Every HDR control sits behind `IsHDRAvailable()`.** On this machine it returns false, so the expected result is **the HDR group absent and the SDR tab shown.** If the HDR group renders, the gate is broken — that is what screenshot S10 exists to catch.
**Sliders read their bounds from `GetMinPeakNits()`/`GetMaxPeakNits()`/`GetMinPaperWhiteNits()`/`GetMaxPaperWhiteNits()`** — never retyped constants.
**⏱ 15 s auto-revert:** call `BeginHDROutputCalibration()` on open, `ApplyHDRSettings()` on every change, and `RevertHDROutputCalibration()` on 15 s of inactivity, on Cancel, and on Back. Countdown = a `UWidgetAnimation` with 15 keyframes, not a tick. **Wrap the revert in a 0.3 s fade-out / 0.3 s fade-in** — `.cpp:254-255` warns the swapchain change black-flashes, and the fade is what hides it.
**SDR tab** (§6.8): 11-step grayscale ramp `HorizontalBox` (40×120 `Border`s) with labelled pure-black and pure-white end stops + a brightness slider. ⚠ **`Gamma` console command availability is `[UNCITED]`** — type `Gamma` in the PIE console and report. If absent, substitute `r.DefaultFeature.AutoExposure.Bias` **and change the label** (it is EV, not gamma).

### Step 12 — `WBP_MainMenu` · §5.6
⛔ **The rain-window background texture does not exist** and `Content/` has no UI art. Create the widget and the layout; leave the background `Collapsed` and report.
Title `TextBlock` Roboto Condensed Light 64, uppercase, letter-spacing **+18**, `#D8D4CC`, centred, with a 1 px `#4A4640` rule 120 px wide beneath.
Rows: Новая ночь / Продолжить / Настройки / Управление / Выход. **`Продолжить` must be `Collapsed`** — there is no save-slot system, so "continue" would be a lie.
⚠ **Confirm the title string with LO before it goes in.** `.uproject` says `NightWithGrandpa`; Research docs render it «Ночь с Дедом». A title card is the least cheap place to be wrong.
**Verify S11.**

### Step 13 — the root, and the ONE caller line
`WBP_HUD` · §3.1: `CanvasPanel` → `SizeBox 1920x1080` → `ScaleBox` (Scale to Fit — letterbox, never crop) → children in the §3 Z-order: Vignette 0, Clock 10, Objective 20, Battery 30, Stamina 40, Crouch 50, Subtitle 60. DeathCard/Pause/Settings/Main are **not** children — they are separate widgets added on demand at Z 100/200/300/400.

⚠ **There is no `AHUD` subclass in this project**, and `HUDClass` only accepts an `AHUD` — a `UUserWidget` cannot be a HUD class. So the caller is **a per-level (or PlayerController) Blueprint**: `BeginPlay` → `Create Widget(WBP_HUD)` → `Add To Viewport`. **Zero C++ change, zero `Config/` change.** The level lane owns that one line. **Confirm it exists before shipping the HUD** — an `AddToViewport` nobody calls is a widget that never renders and looks like a C++ bug.

---

## 4. What I could NOT verify without the editor — read this before trusting the checklist

| # | Unknown | Why it matters | How to close it |
|---|---|---|---|
| 1 | **`UMGToolSet.UMGToolSet`'s tool names and schemas.** The toolset is registered (`mcp_tool_inventory.md:130`) but the inventory file never enumerates it. | It is the most likely path for building a widget tree. | Step 1b. Non-negotiable. |
| 2 | **`BlueprintTools.create`'s inputSchema.** Listed at `:184`, schema never captured. | This is the fallback asset-creation path. | Step 1c. |
| 3 | **Exact UMG Designer palette control names in 5.8.** The `umg` skill warns these are version-specific; I verified the C++ *classes* but not the editor's *labels*. | Affects the settings tab strip and every row type. | Open the UMG palette in 5.8 and read them. Do not trust my guesses. |
| 4 | **Whether a Widget Blueprint can be parented to `UGNSubtitleWidget` over MCP at all**, vs needing the editor UI. | The single most important asset in the project. | After the class compiles, try it on `WBP_Subtitle` first, before building anything else. |
| 5 | **Whether a `Collapsed` `SObjectWidget` keeps ticking.** | I designed `UGNSubtitleWidget` to **never** collapse, precisely because I could not test this. If you collapse the subtitle in the designer, you may kill the tick. | Leave the subtitle's visibility alone. If you must collapse it, test S1 with a 6-second line and watch for a frozen subtitle. |
| 6 | **Radial-gradient brush creation over MCP** — no texture tooling is enumerated in the inventory. | `WBP_ListenVignette`'s primary element. | Import a generated 256×256 gradient, or author it in the editor. |
| 7 | **Whether `Gamma` exists as a console command.** | The SDR tab's one control. | Type it in the PIE console. Plan §4 flags it `[UNCITED]` too. |
| 8 | **Whether the class list contains `GNSubtitleWidget` at all** — the class is **written but never compiled** (no UBT run — not mine). | Step 1's hard gate. | If missing: report it. Do **not** substitute a plain `UUserWidget`. |

**Also worth knowing:** there is **no console-exec tool anywhere in the 52 toolsets** (`mcp_tool_inventory.md:351`), so you cannot drive `Gamma`/`r.*` from MCP. `SearchCVars` is read-only. Any cvar verification has to come from the log or from outside the editor.

---

## 5. ⚠ How to actually verify a cvar — do NOT trust the log

This matters for step 9 (the Graphics tab), so it is worth its own section. `Research/FOR_RESEARCHER.md` **F1 / REFUTED-1** overturns the audit method this project has been using for weeks, and the overturning is backed by engine source:

- **`deferred - dummy variable created` does NOT mean a cvar is dead.** The value *and its `SetBy` priority* are held by a dummy and transferred when the real cvar registers (`ConfigUtilities.cpp:412-426` → `ConsoleManager.cpp:3326-3346`, Epic's own comment: `// The existing one came from the ini, get the value`). It means only *"not yet registered when the ini was parsed"* — the normal path for any cvar in a plugin or game module.
- **`Set CVar` is logged only on a change** (`ConfigUtilities.cpp:388` guards it with `bChanged`). A cvar set to the value it already holds logs **nothing**. So absence of `Set CVar` is not evidence of failure either.

**⇒ A boot log cannot establish a cvar's state, in either direction.** Do not use either log idiom to decide whether a DLSS row should be enabled.

**Use these instead, in order:**

1. **`EditorToolset.EditorAppToolset.SearchCVars`** with `{"name": "NGX"}` — read-only, and it reports the live value. This is the right tool to close the §6.4 question of whether `r.NGX.DLSS.Preset` / `r.NGX.DLSS.Enable` are registered on this boot. It is the *only* MCP call in this whole document that can answer a cvar question, and it is worth running it during step 1 rather than at the end.
2. **Registration in the plugin source** — which is how UI_SPEC §6.4 settled it statically: `Select-String -Path "E:\GNight\Plugins\DLSS\Source\*\*\Private\*.cpp" -Pattern 'r\.NGX\.[A-Za-z0-9_.]*' -AllMatches`. The registered set has `r.NGX.DLSS.Enable` and `r.NGX.DLSS.Preset` and **not** `r.NGX.DLSSAA.Mode` / `r.NGX.DLSS.Quality` / `r.NGX.DLSSAA.DLAAEnable`.
3. **Read `GetFlags() & ECVF_SetByMask`** if you ever get C++ access — that is what tells you *which source won*, which is the actual question behind UI_SPEC §6.2.

**And one log line IS worth grepping** — because unlike the two above it is emitted unconditionally on a failure. `FOR_RESEARCHER.md` **F2** documents the scalability interlock at `ConfigUtilities.cpp:337-346`:

```
Scalability.ini can only set ECVF_Scalability console variables ('<name>'='<value>' is ignored)
```

Any hit in `Saved/Logs/NightWithGrandpa.log` means a `sg.*` key in `DefaultScalability.ini` was **silently dropped** — which is exactly the condition under which the settings menu's tier dropdown would promise "Ultra" and deliver Reference (UI_SPEC §6.9). **Grep for it during step 9 and report the count.**

⚠ **`FOR_RESEARCHER.md` did not exist when this checklist was drafted** (it appeared at 00:59:42 on 2026-09-26, mid-task). It is the standing verification ledger and is **append-only with a `REFUTED` section** — read it before trusting any cvar claim in *any* project document, including this one. Its `OPEN` items O1–O11 and `REFUTED` entries 1–7 are each worth a skim; four of its five refutations were load-bearing for plans other lanes were executing.

---

*Written by the UI lane without editor access. Every schema marked "verified" is quoted from `_staging/mcp_tool_inventory.md`, which was captured live from this editor on 2026-09-25 21:40-21:55. Every "⚠ my name, not an engine name" is flagged. No editor, UBT build, Blender, REAPER or llama-server was launched, and nothing was executed against `127.0.0.1:8000` — another lane held the editor exclusively.*
