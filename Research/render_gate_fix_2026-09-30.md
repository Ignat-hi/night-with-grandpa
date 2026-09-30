# Render-gate fix — 2026-09-30

**Lane:** sole owner of the Unreal editor. **Scope:** make the render gate gate.
**Files touched:** `Saved/shots/*` (new captures only), four scratch scripts under
`_staging/build/`, this report. **Nothing else.** `BP_Threat.uasset` and
`L_FactoryNight.umap` are byte-identical to their pre-session hashes (verified below).

The question this run had to answer is not "is the floor material applied" — that was
already read-back verified. It is **"can a render be made to carry that claim, and what
does the render then actually say?"** Both halves are answered below, with numbers and
with images I opened and looked at.

---

## 0. Headline

| | |
|---|---|
| MATERIAL view mode as a **view mode** | ❌ **Not reachable.** Measured negative across 40/40 toolsets, 6 console commands, and the whole `unreal` Python namespace. |
| MATERIAL **read** (unlit albedo) | ✅ **Reached and proven**, via `ShowFlag.Lighting 0`, with three independent measurements. |
| Lighting / darkness (cause 2) | ✅ **Solved structurally** — the material read removes lighting by definition, so this level's darkness cannot hide albedo. |
| Settle frames (cause 3) | ✅ **5 per capture**, recorded per capture, spread 0.005–0.112 %. |
| Gizmos (cause 4) | 🟡 **Mostly removed.** Selection outlines, the `ORIGIN(0,0)` label and the annotation grid are gone. **Two editor widgets survive and I could not remove them** (§4). |
| **What the floor actually is** | ⛔ **A flat, untextured fill.** HF = 0.106 / 0.111 / 0.111 in three independent regions. The lane's claim is **refuted**, and now with a method that could have shown texture if it were there. |

---

## 1. Cause 1 — was a MATERIAL view mode reachable? **No. Here is the proof.**

### 1.1 The MCP surface has no view-mode tool, no cvar setter, no console tool

`list_toolsets` returns **40** toolsets. I described **all 40** and scanned every tool
name. The complete render-related surface is:

```
EditorToolset.EditorAppToolset.CaptureViewport
EditorToolset.EditorAppToolset.CaptureEditorImage
EditorToolset.EditorAppToolset.CaptureAssetImage
EditorToolset.EditorAppToolset.SetCameraTransform
EditorToolset.EditorAppToolset.SelectActors / GetSelectedActors
EditorToolset.EditorAppToolset.SearchCVars          <-- READ-ONLY, there is no setter
editor_toolset...ProgrammaticToolset.execute_tool_script
```

Full dump: `_staging/build/render_gate_toolset_scan.txt` (776 049 bytes, 40 toolsets).
**There is no view-mode tool, no cvar setter and no console-command tool anywhere.**
That is why the earlier lane's `viewmode` call returned `False` — there is no such tool
to call, so any call fails.

The programmatic sandbox is not a way round it. Its own environment description:

> `frozenset({'math', 're', 'copy', 'time', 'datetime', 'json'})` … `execute_tool()`

No `unreal`, no `os`, no `subprocess`. It cannot reach a cvar or the editor world.

**Consequence:** the only route is in-editor Python, run with
`-ExecutePythonScript=` — the path `art_pass_factory.py:15` already documents.

### 1.2 The Python namespace has no view-mode setter either

`dir(unreal)` filtered for view/shading entry points returned exactly:
`['EditorLevelLibrary', 'SceneViewExtensionIsActiveFunctor', 'ViewModeIndex']` — no
setter. I also enumerated both plausible subsystems in full; **neither has one**:

- `unreal.EditorLevelLibrary` — 47 members, no view mode
  (`get/set_level_viewport_camera_info`, `editor_set_game_view`, `select_nothing`, …)
- `unreal.LevelEditorSubsystem` — 40 members, no view mode
  (`editor_set_viewport_realtime`, `get_level_viewport_fov`, `get_exact_camera_view`, …)

### 1.3 The `viewmode` console command is a no-op — and here is why I can say so

`execute_console_command` returns `None` for everything, so a return value proves
nothing. I measured the **image mean** before and after each candidate command instead.
The frame-to-frame noise band, measured inside single 3-frame grabs at a fixed pose, was
`63.19 / 57.88 / 60.40` and `56.64 / 60.66 / 55.21` — i.e. **±5.5 %**.

| command | mean after | Δ vs baseline | honest reading |
|---|---|---|---|
| `viewmode material` | 55.21 | −8.60 % | inside noise |
| `viewmode 8` | 56.24 | −6.89 % | inside noise |
| `viewmode lit` | 57.50 | −4.80 % | inside noise |
| `viewmode 1` | 60.33 | −0.11 % | inside noise |

**Every delta is inside the noise band, so all four are indistinguishable from a no-op.**
The "CHANGED" my own diagnostic printed against a 3 % threshold was wrong and I am
retracting it: a ±8.6 % swing is what noise looks like here, not a view-mode change. This
is the same species of error as the numbers this project already paid for.

### 1.4 What I used instead — and the exact route

`ShowFlag.<Name>` cvar overrides. Their own help text says they work *"in editor and
game"*. The route, with the syntax that actually works:

```python
unreal.SystemLibrary.execute_console_command(world, "ShowFlag.Lighting 0")
unreal.SystemLibrary.get_console_variable_string_value("ShowFlag.Lighting")   # -> "0"
```

`render_gate_final2.py:96` (the flag set), `:335` (`flag()`, which sets **and reads
back**), `:343` (`flags()`, which **fails the run if any member is not what was asked**).

**The syntax matters and the wrong one fails silently — this is a trap worth recording:**

| command | read-back | effect |
|---|---|---|
| `set ShowFlag.Lighting 0` | `2` | ❌ **silent no-op** |
| `ShowFlag.Lighting 0` | `0` | ✅ works |
| `SHOW_Lighting 0` | `0` | ✅ works |
| `show Lighting` | `0` | ✅ works |
| `set r.ScreenPercentage 77` | `0` | ❌ silent no-op |
| `r.ScreenPercentage 77` | `77` | ✅ works |

My **first** run used `set ` throughout, so all eight gizmo flags silently did nothing
and the phase reported success while changing nothing. The bare form works. Evidence:
`Saved/shots/render_gate_diag_log.txt`, the `Q1/Q2` block.

### 1.5 The unlit flag set — and one flag that must NOT be in it

```python
UNLIT = ["ShowFlag.Lighting", "ShowFlag.LightingOnlyOverride",
         "ShowFlag.DynamicShadows", "ShowFlag.LightShafts",
         "ShowFlag.EyeAdaptation"]          # render_gate_final2.py:96
```

`ShowFlag.PostProcessing` is **deliberately excluded**, and getting that wrong cost a
whole run. Forcing `PostProcessing 0` removes the entire post chain including the sRGB
encode, so a linear albedo lands near 0/255 and the image goes black. Measured: my
`rgC1_unlit_floor` and `rgC3_unlit_floor_tonemap` came back **byte-identical**
(`b64=43196` both, mean 0.09, 99.9 % of pixels crushed below 8/255) — proving the
tonemapper was *not* the cause, which is what pointed at post-processing. With post left
on, the same unlit configuration produces mean 192 and a fully readable image.

### 1.6 A cheaper route exists and is documented, not used

`unreal.SceneCaptureSource.SCS_BASE_COLOR` **exists** in 5.8 — a true base-colour pass.
Not used because there is no way to get the pixels out: `unreal.KismetRenderingLibrary`
is **absent** (measured `hasattr` → `False`). Recorded so the next lane does not
re-derive it.

### 1.7 Honest naming of what I delivered

**I did not set a MATERIAL view mode, and I do not claim to have.** What I delivered is
the *read* a material view mode exists to provide — the unlit albedo — through the same
show flag UE's own Material/Unlit view modes set. That is a different claim and it is
the one the evidence supports.

---

## 2. Cause 2 — was the scene too dark to read albedo? **Yes, and it no longer matters.**

Two independent methods, both recorded.

**(a) The material read needs no light at all.** With `ShowFlag.Lighting 0` the albedo is
written directly, so this level's darkness cannot hide it. Proof, from the same pose,
lit vs unlit:

| | lit | unlit | Δ |
|---|---|---|---|
| mean luminance | 47.39 | **181.86** | **+283.8 %** |
| red bias (R−B) | **+22.44** | **+1.29** | lighting removed |
| spatial spread (`relflat`) | 0.380 | **0.144** | falloff removed |

The red bias is the decisive one: the level's emergency lights are red, so a lit frame
*must* be R≫B. Going from +22.44 to +1.29 is the signature of lighting switching off.
`render_gate_final2.py:210` computes R−B, `:212` computes `relflat`, `:540-553` prints
the three verdicts. Same result on all three subjects.

**(b) The lit read uses the level's own lights** — which is what the player actually
sees, and therefore the more relevant image for "can the player read it".

### 2.1 A temporary light was tried and it failed — reported, not hidden

I spawned a movable `DirectionalLight` (never saved) and swept intensity:

| intensity | 0 | 300 | 1200 | 4000 | 9000 |
|---|---|---|---|---|---|
| image mean | 41.90 | **0.03** | **0.03** | **0.02** | **0.03** |

**Every non-zero intensity blacked the frame.** An earlier run measured 20 000 → mean
34.34, i.e. *brighter* but still not the intended effect, so the behaviour is **not
monotonic in intensity and its cause is `UNVERIFIED`.** Two useful facts came out of it:
a large light makes the image *darker* (59.59 → 34.34 at 20 000) because auto-exposure
pulls down, and the fix for run 2's `light_color` crash is that `LightColor` is an
`FColor`, not an `FLinearColor` — `unreal.Color(255,255,255,255)`.

### 2.2 A near-miss I caught in my own work, recorded because it is the failure mode

Because the sweep chose intensity **0** (it was nearest mid-grey of the whole sweep), the
light-independence control in that run compared **light 0 against light 0** and reported
`0.00 %` — printed as a **pass**. It proved nothing. That is precisely the promotion this
project keeps paying for, so it is written down rather than quietly dropped, and the
final run replaced it with the three light-independent measurements in §2(a), which
need no light at all.

---

## 3. Cause 3 — auto-exposure and settle frames

**`SETTLE = 5`** frames before every kept frame (`render_gate_final2.py:87`), against a
gate minimum of 3. Every capture decodes its own PNG in-process (`png_metrics`,
`:131`) and the mean-luminance curve is printed per capture. The spread is measured, not
asserted:

| capture | 5-frame mean curve | last-3 spread |
|---|---|---|
| `rg1_lit_floor_close` | 50.13 50.05 50.26 50.27 50.28 | 0.040 % |
| `rg2_lit_floor_wall` | 47.37 47.35 47.38 47.39 47.39 | 0.021 % |
| `rg3_lit_drum` | 26.91 26.82 26.83 26.86 26.85 | 0.112 % |
| `rg4_unlit_floor_close` | 192.19 192.20 192.19 192.19 192.20 | **0.005 %** |
| `rg5_unlit_floor_wall` | 181.88 181.87 181.87 181.86 181.86 | **0.005 %** |
| `rg6_unlit_drum` | 148.01 148.02 148.01 148.02 148.02 | **0.007 %** |

Two things worth noting. First, these are an order of magnitude tighter than the ±5.5 %
noise I measured in the diagnostic — because the run does not thrash view modes and the
scene is fully settled before capture. Second, the **unlit** curves are the flattest in
the set (0.005 %), which is the intended consequence of `ShowFlag.EyeAdaptation 0`:
auto-exposure is out of the image entirely, so exposure can no longer contaminate a
material measurement. **The flatness is the evidence, not a claim about it.**

---

## 4. Cause 4 — gizmos: mostly gone, two survivors I could not remove

### 4.1 Removed, and verified by read-back

`unreal.EditorLevelLibrary.select_nothing()` → selected actors **0**, and all eight
show flags read back `0` (`render_gate_final2.py:494`, `flags()` fails the run otherwise):

```
ShowFlag.SelectionOutline  ShowFlag.Selection      ShowFlag.LightRadius
ShowFlag.LightInfluences   ShowFlag.ShadowFrustums ShowFlag.CompositeEditorPrimitives
ShowFlag.Grid              ShowFlag.Navigation
```

Plus the annotation overlay: `maxLabels=0` → the tool returned **`labeledActors: 0`** on
every capture, so the `ORIGIN(0,0)` label is structurally gone (it was a *selected
actor's name label* — that is what deselecting removes).

**The fine grid and the long yellow lines were not gizmos at all.** They are the MCP
tool's own **annotation grid**, drawn in the annotation pass — which is why
`ShowFlag.Grid 0` (read back `0`) did not remove them, and that failure is itself the
proof. `gridSpacing: 0` does not disable it, it selects a default. Fixed by pushing the
values past the frustum and **reading back what the tool says is in force**:

```
requested: gridSpacing 100000, gridExtent 1000000, gridHeight 0
tool reports: {"spacingCm": 100000, "extentCm": 1000000, "height": 0}   # :90
```

No grid line can now fall inside the view. Confirmed by eye on every unlit capture.

### 4.2 Two survivors — reported, not glossed

The **world-origin axis lines** (one green, one blue/red, running across the frame) and
the **two corner axis triads** (bottom-left `Z/X/Y`, bottom-right `X->/Y->`) survive every
flag. Cause: `SearchCVars` returns **zero** cvar hits for `ShowFlag.OriginAxis`,
`ShowFlag.OriginPoint`, `ShowFlag.OriginLighting` and `AxisWidget` — they are not exposed
as overridable cvars in 5.8, and `SHOW_OriginAxis 0` changed nothing measurable. So
these are **not removable through this tool surface**; they are viewport chrome, not scene
gizmos, and they do not obscure either subject. Flagged as an open item, not as a pass.

---

## 5. What the render actually says — the eyes gate

I decoded each capture to PNG and **opened it with the `read` tool and looked**. Then,
because a visual impression is not a measurement in this project, I measured the same
PNGs offline (`_staging/build/render_gate_texture_probe.py`): **HF** = mean
`|I(x+1,y) − I(x,y)|` over a region (`:87`, `:98`), which is deliberately insensitive to
smooth shading gradients, so it separates **texture** from **lighting** (`:109-115`).

### 5.1 The floor is a flat, untextured fill — the earlier claim is refuted

| region | mean | sd | **HF** | reading |
|---|---|---|---|---|
| `rg5` floor, unlit albedo | 197.32 | 5.68 | **0.106** | flat fill |
| `rg4` floor, unlit albedo, close | 198.07 | 4.88 | **0.111** | flat fill |
| `rg6` floor, unlit albedo, behind drum | 180.92 | 4.50 | **0.111** | flat fill |
| `rg2` floor, LIT | 51.80 | 5.30 | **0.114** | flat fill |

Three independent poses, two lighting modes, **HF ≈ 0.11** — the quantisation floor. A
tiled concrete surface scores 3–20. **The floor albedo carries no texture.**

By eye, in `rg5_unlit_floor_wall.png`, the floor is a uniform near-white field while the
**wall behind it in the same frame** shows a visible tiled crosshatch. That comparison is
the control that makes this a specific defect rather than "the capture cannot show
texture": the same frame, same flags, same exposure — the wall reads, the floor does not.

**The claim being refuted** — *"Floor fix confirmed by render, not by assertion:
`fac_04_wallref.png` shows textured concrete, not a flat fill"* — is **false**. The
material is applied (read-back verified by the earlier lane, and I re-confirmed the
assignment: `SM_FactoryFloor_v2` → `M_Concrete002_Ground`). What is missing is the
texture that material is supposed to show.

### 5.2 The drum: correct scale, but effectively untextured and unreadable in play

| region | mean | sd | **HF** | reading |
|---|---|---|---|---|
| `rg6` drum core, unlit albedo | 27.99 | 9.29 | **0.607** | flat fill |
| `rg6` drum mid-band, unlit | 27.05 | 1.81 | **0.617** | flat fill |
| `rg3` drum core, **LIT** | **2.05** | 11.79 | **0.299** | black |

By eye in `rg6_unlit_drum.png` the drum is **unmistakably a 200 L oil drum at correct
scale** — upright, with both rolling hoops, the lid rim, correct proportions, standing on
the floor with the 9 m wall 60 m behind for depth. A faint diamond-plate motif *is*
perceptible on close inspection, but at **0.6 of 255 levels** of contrast it is at the
edge of visibility and it does not read as metal. For scale: the mesh measures
**88.00 cm** full height (`get_bounds().box_extent.z × 2`), the camera is 250 cm back at
62 cm, and the drum subtends ~298 of 862 px — consistent with 88 cm at that distance and
FOV. **The "import scale is 1.0, not 100" fact is confirmed on a placed actor.**

**Can the player read it?** No. In the lit capture the drum's core measures **mean 2.05 /
255** — effectively black. It is a silhouette.

### 5.3 The three gate questions, answered from the images

1. **Does it render at all?** Yes — geometry, props and layout all render, in both modes.
2. **Can the player read it?** **The wall yes, the floor no, the drum no.** The wall is
   the one well-lit, legible surface in `rg2_lit_floor_wall.png`. The floor is a dark
   featureless field that receives essentially no light (HF 0.114 even when lit). The
   drum is a black silhouette. Two of the three subjects fail readability *as lit*.
3. **Does the material read as the intended substance?** **Concrete: no** — the floor is
   a flat fill. **Metal: no** — the drum is a flat dark grey at 0.6 levels of contrast.
   The wall (`M_Concrete002`, HF 2.05) is the only surface with a texture, and it is weak.

**And the control that keeps this honest:** the background structures in `rg6` are richly
textured and clearly detailed. The capture method demonstrably *can* show texture. The
floor and the drum simply do not have any.

---

## 6. Facts corrected along the way

- **The floor is on `M_Concrete002_Ground`, not `M_Concrete002`.** Measured off the
  loaded level. The perimeter 9 m walls are the ones on `M_Concrete002`.
- **`gridSpacing: 0` does not disable the MCP annotation grid**; it selects a default.
- **`set <cvar> <v>` is a silent no-op in this editor.** The bare form works.
- **`LightColor` is an `FColor`**, not an `FLinearColor`.
- **A large directional light makes this scene darker, not brighter** (auto-exposure).
- `SM_FacAAA_Barrel_02` and `SM_FacAAA_barrel_03` are still on **`WorldGridMaterial`**
  (4 actors) while `SM_Barrel_01` carries `M_MetalPlates006`. Reported, not fixed —
  this is a capture task.

---

## 7. Gate conditions: which I could not satisfy

| # | Condition | Status |
|---|---|---|
| 1 | A MATERIAL view mode genuinely active, with printed evidence | ❌ **NOT SATISFIED as stated.** No view mode is reachable (§1). I delivered the equivalent unlit-albedo read and proved it three ways. I am not claiming a view mode was set. |
| 2 | Enough light on the subject to read albedo, method recorded | ✅ Satisfied — unlit read (darkness removed structurally) + lit read on the level's own lights. A temporary light was attempted and **failed** (§2.1, cause `UNVERIFIED`). |
| 3 | ≥ 3 settle frames, count recorded | ✅ Satisfied — 5 per capture, spread 0.005–0.112 %, printed per capture. |
| 4 | No gizmos, no debug text, no `ORIGIN(0,0)` | 🟡 **Partially.** All selection outlines, labels and the annotation grid are gone and verified. **World-origin axis lines and the two corner axis triads remain** and are not removable via this tool surface (§4.2). |

**The headline honesty statement:** condition 1 is not satisfied in its literal form, so
**the factory floor material remains visually verified only as "a flat, untextured fill"** —
which is a real finding, not a weak image. **No material in this level should be promoted
to "verified by render" on the strength of this run.** The floor, the drum and the
wall all fail the "does the material read as the intended substance" test, and the
capture method has been shown capable of showing texture when texture exists.

---

## 8. Captures

All in `E:\GNight\Saved\shots\`. `.txt` is the base64 the MCP tool wrote; `.png` is the
decoded image **I opened and looked at**.

| capture | mode | what it is |
|---|---|---|
| `rg1_lit_floor_close.png` | LIT | floor surface + 9 m wall, close, pitch −30 |
| `rg2_lit_floor_wall.png` | LIT | **the player view** — floor + 9 m wall + props, eye 165 cm |
| `rg3_lit_drum.png` | LIT | oil drum, 250 cm |
| `rg4_unlit_floor_close.png` | UNLIT | **the material read of the floor** |
| `rg5_unlit_floor_wall.png` | UNLIT | **floor + wall in one frame — the control** |
| `rg6_unlit_drum.png` | UNLIT | **drum: scale read and material read in one image** |

Supporting evidence: `Saved/shots/render_gate_capture_log.txt` (run 1, the `set`-syntax
no-op), `render_gate_diag_log.txt` (the exec/viewmode/light measurements),
`render_gate_final_log.txt` (run 3, the black-frame and vacuous-control findings),
`render_gate_final2_log.txt` (**the run of record** — every number in this report).

Scripts, all under `_staging/build/`, none named `art_pass_*`:
`render_gate_capture.py`, `render_gate_diag.py`, `render_gate_final.py`,
`render_gate_final2.py`, `render_gate_texture_probe.py`, `render_gate_toolset_scan.txt`.

---

## 9. Integrity

| file | SHA256 (first 16) | verdict |
|---|---|---|
| `Content/GN_Character/BP_Threat.uasset` | `109DEDAC27FD9C49` | **unchanged** — matches the pre-session baseline |
| `Content/GrandpaNight/Maps/L_FactoryNight.umap` | `5D328F8C82976F02` | **unchanged** — never saved |

`git status` over `Content/GrandpaNight/Maps/`, `Content/GN_Character/`, `Source/`,
`Config/` reports no change from this lane. (`L_ParkNight.umap` shows as modified, but it
was already modified in the working tree **before** this lane started.)

No level was saved. The final run reported `dirty map packages: 0`. No `.umap`, no
`Source/**`, no `Config/**`, no floor material, no tile scale, no prop placement was
touched. No UBT run — the editor was never closed while a build was needed, and no build
was needed because no source changed.

## 10. Recommended next step (not done here)

`M_Concrete002_Ground` is applied to the floor and shows HF 0.11 — a flat fill. Either
the material is a default/untextured instance, or its base-colour texture failed to
bind. That is an **art** task on another lane; this report is the evidence it needs, and
the gate procedure in §1–§4 is now reusable: `unreal` view mode is impossible, so use
`ShowFlag.Lighting 0` with `PostProcessing` left **on**, 5 settle frames, and the
annotation grid pushed past the frustum.
