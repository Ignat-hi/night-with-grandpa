# Texture source colour space in UE 5.8 Python — web verification

**Lane:** web-verification · **Date:** 2026-09-29 · **Engine target:** UE 5.8.3, CL 58210709
**Question:** correct way to control a texture's source colour space (sRGB on/off) when importing via
`unreal.AssetImportTask` + `unreal.TextureFactory`. Is `unreal.TextureSourceColorSpace` the right symbol in 5.8?
**Constraints honoured:** read-only except this file. No editor, no UBT, no git, no `Config/` touched.
**Method:** `ddg-search` → `scrapling` stealthy fetch (Cloudflare solved) against `dev.epicgames.com` only.
Every URL below was fetched and read, not inferred from a snippet.

---

## Headline verdict

**`unreal.TextureSourceColorSpace` does not exist.** That URL 404s in 5.8.
The real 5.8 symbol is **`unreal.TextureSourceColorSettings`** — and it is a **struct**, not an enum.
And the premise of the question is wrong in a way that matters: **`unreal.TextureFactory` has no
`color_space_mode` property at all**, in 5.x. There is no import-time colour-space knob on the factory.

Three separate corrections, because the folklore is wrong in three places at once:

| Common belief | Reality in 5.8 |
|---|---|
| `TextureFactory.color_space_mode` exists | **No such property.** Full 30-property list checked. |
| `unreal.TextureSourceColorSpace` is the enum | **404. Symbol does not exist.** |
| `TextureSourceColorSettings` is an enum with `ETS_SRGB`/`ETS_Linear` | It is a **struct**. The old `ETS_*` enum form is not what 5.x exposes. |

---

## 1. `unreal.TextureFactory` — CONFIRMED: no colour space property

<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureFactory>
(5.8 default version, fetched 2026-09-29)

C++ source: `UnrealEd` / `TextureFactory.h`. The complete documented property list is:

```
alpha_coverage_thresholds   (Vector4)
alpha_to_emissive           (bool)
alpha_to_opacity            (bool)
alpha_to_opacity_mask       (bool)
alpha_to_roughness          (bool)
asset_import_task           (AssetImportTask)
automated_import_data       (AutomatedAssetImportData)
blending                    (BlendMode)
compression_settings        (TextureCompressionSettings)
context_class               (type(Class))
create_material             (bool)
create_new                  (bool)
defer_compression           (bool)
do_scale_mips_for_alpha_coverage (bool)
edit_after_new              (bool)
editor_import               (bool)
flip_normal_map_green_channel (bool)
formats                     (Array[str])
lod_group                   (TextureGroup)
mip_gen_settings            (TextureMipGenSettings)
no_alpha                    (bool)
preserve_border             (bool)
rgb_to_base_color           (bool)
rgb_to_emissive             (bool)
shading_model               (MaterialShadingModel)
supported_class             (type(Class))
supported_workflows         (uint8)
text                        (bool)
two_sided                   (bool)
use_new_mip_filter          (bool)
```

No `color_space_mode`. No `srgb`. No `color_space`. The list is alphabetical and complete, so this is
an absence, not a fetch failure. **Answer to the question asked: no, and there is no correct Python type
to report, because the property is not there.**

Corroborating: <https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.8>
— `AssetImportTask` in 5.8 exposes only `async_`, `automated`, `destination_name`, `destination_path`,
`factory`, `filename`, `imported_object_paths`, `options`, `replace_existing`, `replace_existing_settings`,
`result`, `save`. No colour-space field either. **The import task is colour-space-silent.**

## 2. The correct symbol: `unreal.TextureSourceColorSettings` — CONFIRMED

<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.8>

C++ source: **`Engine` / `Texture.h`**. Bases: `StructBase` → it is a **struct** (`FTextureSourceColorSettings`).

Constructor signature (5.8):

```python
unreal.TextureSourceColorSettings(
    encoding_override          : TextureSourceEncoding          = ...,
    color_space               : TextureColorSpace              = ...,
    red_chromaticity_coordinate   : Vector2D = ...,
    green_chromaticity_coordinate : Vector2D = ...,
    blue_chromaticity_coordinate  : Vector2D = ...,
    white_chromaticity_coordinate : Vector2D = ...,
    chromatic_adaptation_method   : TextureChromaticAdaptationMethod = ...,
)
```

Docstring on `encoding_override`: *"Source encoding of the texture, exposing more options than just sRGB."*
That phrase is the whole answer to why there are two enums: **encoding** (transfer curve: sRGB / linear /
LogC / S-Log…) and **colour space** (primaries + white point) are now separate axes.

Defaults, per the 5.0 reference (<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.0>):
`encoding_override=TSE_NONE`, `color_space=TCS_NONE`, `chromatic_adaptation_method=TCAM_BRADFORD`.
Note both default to **NONE**, i.e. "inherit / not overridden" — not "linear".

## 3. The two enums and their exact enumerators — CONFIRMED

Both live in **`Engine/TextureDefines.h`**, and both are documented as mirroring `ColorManagementDefines.h`.

### `unreal.TextureColorSpace` — primaries + white point. sRGB lives here.

<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureColorSpace?application_version=5.8>
*"List of (source) texture color spaces, matching the list in ColorManagementDefines.h."*

| Enumerator | Value | Meaning |
|---|---|---|
| `TCS_NONE` | 0 | No explicit color space definition |
| **`TCS_S_RGB`** | **1** | **sRGB / Rec709 (BT.709) primaries, D65 white point** |
| `TCS_REC2020` | 2 | Rec2020 (BT.2020) primaries, D65 |
| `TCS_ACESAP0` | 3 | ACES AP0 wide gamut, D60 |
| `TCS_ACESAP1` | 4 | ACES AP1 / ACEScg, D60 |
| `TCS_P3DCI` | 5 | P3 Theater, DCI Calibration white point |
| `TCS_P3D65` | 6 | P3 Display, D65 |
| `TCS_RED_WIDE_GAMUT` | 7 | RED Wide Gamut, D65 |
| `TCS_SONY_S_GAMUT3` | 8 | Sony S-Gamut/S-Gamut3, D65 |
| `TCS_SONY_S_GAMUT3_CINE` | 9 | Sony S-Gamut3 Cine, D65 |
| `TCS_ALEXA_WIDE_GAMUT` | 10 | Alexa Wide Gamut, D65 |
| `TCS_CANON_CINEMA_GAMUT` | 11 | Canon Cinema Gamut, D65 |
| `TCS_GO_PRO_PROTUNE_NATIVE` | 12 | GoPro Protune Native, D65 |
| `TCS_PANASONIC_V_GAMUT` | 13 | Panasonic V-Gamut, D65 |
| `TCS_CUSTOM` | 99 | User defined color space and white point |

**There is no `LINEAR` enumerator in `TextureColorSpace`.** This is the single most common source of
wrong answers on this topic. Linear is an *encoding*, not a colour space.

### `unreal.TextureSourceEncoding` — transfer curve. Linear lives here.

<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceEncoding?application_version=5.8>
*"List of (advanced) texture source encodings, matching the list in ColorManagementDefines.h."*

| Enumerator | Value | Meaning |
|---|---|---|
| `TSE_NONE` | 0 | Source encoding is **not overridden** (the default) |
| **`TSE_LINEAR`** | **1** | **Source encoding is considered linear** |
| **`TSE_S_RGB`** | **2** | **sRGB source encoding** |
| `TSE_ST2084` | 3 | SMPTE ST 2084 / PQ |
| `TSE_GAMMA22` | 4 | Gamma 2.2 |
| `TSE_BT1886` | 5 | BT.1886 / Gamma 2.4 |
| `TSE_GAMMA26` | 6 | Gamma 2.6 |
| `TSE_CINEON` | 7 | Cineon |
| `TSE_RED_LOG` | 8 | RED Log |
| `TSE_RED_LOG3G10` | 9 | RED Log3G10 |
| `TSE_S_LOG1` | 10 | Sony SLog1 |
| `TSE_S_LOG2` | 11 | Sony SLog2 |
| `TSE_S_LOG3` | 12 | Sony SLog3 |
| `TSE_ALEXA_V3_LOG_C` | 13 | ARRI Alexa V3 LogC |
| `TSE_CANON_LOG` | 14 | Canon Log |
| `TSE_PRO_TUNE` | 15 | GoPro ProTune |
| `TSE_V_LOG` | 16 | Panasonic V-Log |
| `TSE_HLG` | 17 | HLG (BT.2100) |

**Direct answers to "the exact Python enum name and its enumerator names for sRGB and linear":**

- sRGB → `unreal.TextureColorSpace.TCS_S_RGB` (primaries) and `unreal.TextureSourceEncoding.TSE_S_RGB` (curve)
- linear → `unreal.TextureSourceEncoding.TSE_LINEAR` — **there is no linear entry in `TextureColorSpace`**

## 4. Renamed between versions? — CONFIRMED, and the folklore is wrong

The question assumed a rename to `TextureSourceColorSpace`. **No such rename happened, in either direction.**
Fetched `TextureSourceColorSettings` at each version:

| Version | Result |
|---|---|
| 4.26 | **404** |
| 4.27 | **404** |
| 5.0 | struct, 7 fields, identical shape |
| 5.1 | struct, 7 fields, identical shape |
| 5.3 | struct, 7 fields, identical shape |
| 5.8 | struct, 7 fields, identical shape |

And `unreal.Texture` in 4.27 has an `srgb` property but **no `source_color_settings` property at all**
(<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=4.27>).

So: the Python symbol `unreal.TextureSourceColorSettings` was **introduced in UE 5.0** as part of the
OCIO / `ColorManagementDefines.h` rework, alongside the new `SourceColorSettings` UPROPERTY on
`UTexture`. It has been **stable and unrenamed across all of 5.0 → 5.8**. In 4.26/4.27 the
`ETextureSourceColorSettings` enum simply was not exposed in the Python reference under that name.

The only observable documentation drift inside 5.x is cosmetic: 5.0/5.1 render property names as
*"Color Space:"* / *"Encoding Override:"*; 5.3+ drop the redundant display-name prefix and show bare
`color_space` / `encoding_override`. Same symbols, same types. The 5.1+ constructor signature also
stops printing default values.

## 5. The simpler alternative: setting `srgb` on the Texture AFTER import — CONFIRMED that it exists

`unreal.Texture` 5.8 property list
(<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.8>):

- `source_color_settings` → `TextureSourceColorSettings` — [Read-Write] *Texture color management settings*
- `srgb` → `bool` — present, present in 5.5, present in 4.27

5.1 docstring for `srgb` (<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.1>):
*"SRGB: This should be unchecked if using alpha channels individually as masks."*
5.3 restates it as *"Whether Texture and its source are in SRGB Gamma color space. Can only be used with
8-bit and compressed formats."*
In 5.8 the property is listed with type `bool` but **the description string is empty in the reference** —
so the caveat that `srgb` is 8-bit/compressed-only is CONFIRMED as of 5.3, not re-confirmed for 5.8.

**This is the only route the 5.8 Python API offers for a scripted import**, because the factory and the
import task are both silent on colour space.

```python
import unreal

def import_texture_srgb(path, dest_path, dest_name, *, srgb=True):
    """Import a texture and force its source colour space AFTER the fact.

    srgb=False is the correct setting for non-colour data: normal, roughness,
    metallic, AO, masks. srgb=True for base colour / emissive.
    """
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", dest_path)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)

    factory = unreal.TextureFactory()          # no colour-space field exists on this class
    task.set_editor_property("factory", factory)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    loaded = task.get_editor_property("imported_object_paths")
    for p in loaded:
        tex = unreal.EditorAssetLibrary.load_asset(p)
        if isinstance(tex, unreal.Texture):
            tex.set_editor_property("srgb", srgb)   # the simple route
            unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return loaded
```

Full-fidelity route, when the primaries/encoding actually matter (LogC, P3, HLG sources):

```python
    settings = tex.get_editor_property("source_color_settings")   # returns a copy; mutate then set
    settings.set_editor_property("encoding_override",
                                 unreal.TextureSourceEncoding.TSE_S_RGB)   # or TSE_LINEAR
    settings.set_editor_property("color_space",
                                 unreal.TextureColorSpace.TCS_S_RGB)
    tex.set_editor_property("source_color_settings", settings)
```

**Caveat on the two knobs disagreeing.** `srgb` is the legacy coarse switch; `source_color_settings` is
the new one. The API reference does not document how they interact, and **I could not find a primary
source that says whether writing one clobbers the other.** Pick one. For a 5.8 pipeline, prefer
`source_color_settings` (the axis-aligned one) and treat `srgb` as the legacy fallback.

---

## UNVERIFIED — no primary source found, do not treat as fact

1. **Whether `srgb` is formally deprecated in 5.8.** The property is still listed and still typed
   `bool` in the 5.8 reference, and no deprecation marker appears. Absence of a marker is not
   confirmation of non-deprecation. Check `Texture.h` locally.
2. **Whether writing `srgb` after import actually re-decodes the texture** (vs. only flipping a
   platform-data flag, leaving already-built mips gamma-wrong). This is engine runtime behaviour; the
   API reference is silent. **This is the highest-risk unknown for a scripted bake** — if it does not
   trigger a rebuild, the asset silently ships wrong gamma. Verify by reading the result, not the call.
3. **Whether `TextureFactory` settings are honoured at all in 5.8**, given texture import runs through
   Interchange. No 5.8 API statement either way. The closest documented anchor is a forum answer
   (5.1-era) pointing at **Project Settings → Import → Textures → `DefaultTexturePipeline`** as the place
   per-asset import settings actually live:
   <https://forums.unrealengine.com/t/pipeline-automation-packed-texture-maps-as-linear-not-srgb/747350>
   Treat that as a lead to verify locally, not as 5.8 documentation.
4. **Whether `replace_existing_settings` resets `srgb` on re-import.** The property exists on
   `AssetImportTask` (bool) but no source documents its interaction with a post-hoc `srgb` write.
   The name implies factory settings win on replace, which would undo the post-import write.
   **Treat re-import as a correctness risk until tested.**
5. **Whether `SourceColorSettings` is `WITH_EDITORONLY_DATA`-guarded** in this engine. If it is, it
   will be absent on a cooked/standalone `UTexture` and any runtime code touching it will not compile
   out the way one would expect. Local-lane question.

---

## For the local C++ lane — where to check, and what to expect

A separate lane is reading the actual headers. These are the exact symbols to look for, from the
`Module`/`File` metadata the API reference reports:

- `Engine/Source/Runtime/Engine/Classes/Engine/TextureDefines.h` — `ETextureColorSpace` (the `TCS_*`
  enumerators, values 0/1/2/3/4/5/6/7/8/9/10/11/12/13/99 as tabulated above) and
  `ETextureSourceEncoding` (the `TSE_*` enumerators, 0–17).
- `Engine/Source/Runtime/Engine/Classes/Engine/Texture.h` — `FTextureSourceColorSettings` (7 fields) and
  `UTexture::SourceColorSettings`.
- `Engine/Source/Editor/UnrealEd/Classes/Factories/TextureFactory.h` — confirm there is genuinely no
  colour-space member, **including non-UPROPERTY private state**, which the Python reference cannot show.
- `UTexture::SRGB` — expect a bitfield (`uint8 SRGB : 1`); Python surfaces it as `bool`.

**Where web and local are most likely to disagree, and how to read it:** the API reference documents the
*Python-exposed* surface. A local header can legitimately show members the Python binding hides
(`NotBlueprintable`, `Transient`, `AdvancedDisplay`, private, or editor-only). So a local
`TextureFactory.h` member that has no web counterpart is not a contradiction of this document — it is a
member Python cannot reach, which is exactly why the import-time route is unavailable. The
contradiction that *would* matter is a local enum named `TextureSourceColorSpace` with a
`TextureFactory::ColorSpaceMode` property, because then the web reference is simply out of date for
5.8.3. That is the one thing worth a hard confirmation.

---

## Sources fetched (all read in full, 2026-09-29)

| # | URL | Verdict |
|---|---|---|
| 1 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureFactory | 5.8 — no colour-space property |
| 2 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.8 | no colour-space field |
| 3 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.8 | `srgb`, `source_color_settings` |
| 4 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.5 | same pair |
| 5 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.3 | `srgb` caveat text |
| 6 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=5.1 | `srgb` docstring |
| 7 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Texture?application_version=4.27 | `srgb` only, no `source_color_settings` |
| 8 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.8 | struct, 7 fields |
| 9 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.3 | struct, unchanged |
| 10 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.1 | struct, unchanged |
| 11 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=5.0 | struct + default values |
| 12 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=4.27 | **404** |
| 13 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSettings?application_version=4.26 | **404** |
| 14 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceColorSpace?application_version=5.8 | **404 — symbol does not exist** |
| 15 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureColorSpace?application_version=5.8 | 15 enumerators, no LINEAR |
| 16 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/TextureSourceEncoding?application_version=5.8 | 18 enumerators, TSE_LINEAR=1 |
| 17 | https://forums.unrealengine.com/t/pipeline-automation-packed-texture-maps-as-linear-not-srgb/747350 | 3dRaven: import pipeline stack, not factory |

Note on source priority: all 16 API-reference pages are primary Epic documentation, which is the highest
tier available for a question about Epic's own Python bindings. Source 17 is a forum post, used only to
flag a lead for local verification, and is labelled as such above. No blog was relied on for any claim.
