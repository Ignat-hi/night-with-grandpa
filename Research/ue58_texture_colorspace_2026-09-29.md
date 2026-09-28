# UE 5.8.3 — texture source colour space from Python (source-derived)

**Lane:** engine-source research · **Date:** 2026-09-29 · **Engine:** UE 5.8.3, `C:\Users\Ignat\UE5.8\UE_5.8`
**Question:** authoritative UE-Python way to set a texture's source colour space (sRGB vs linear)
when importing via `unreal.AssetImportTask` + `unreal.TextureFactory`.
**Constraints honoured:** READ-ONLY. No editor, no UBT, no git, no `Config/`. One file created — this one.

**Trigger:** `_staging/build/ingest_assets.py:236` calls `need("ETextureSourceColorSpace", ...)` and dies with
`GraphError: required API missing: TextureSourceColorSpace`.

---

## 0. Headline

| Question | Answer |
|---|---|
| Does the C++ property exist? | **Yes** — `UTextureFactory::ColorSpaceMode`, `ETextureSourceColorSpace` |
| Is it reachable from Python? | **No.** Not as an attribute, and not via `set_editor_property` either |
| Why does `need(...)` fail? | The name is wrong **and** the symbol is unreachable. Two separate problems |
| What works instead? | Post-import `unreal.Texture.srgb` (bool), set on the imported asset |

---

## 1. `TextureFactory.h` — not where the brief assumed

**`Engine/Source/Runtime/Engine/Classes/Engine/TextureFactory.h` does not exist in 5.8.**
`UTextureFactory` moved to the editor module:

```
Engine/Source/Editor/UnrealEd/Classes/Factories/TextureFactory.h
```

### The enum — `TextureFactory.h:38-45`

```cpp
UENUM()
enum class ETextureSourceColorSpace
{
	/** Auto lets the texture factory figure out in what color space the source image is in. */
	Auto,
	Linear,
	SRGB
};
```

### The property — `TextureFactory.h:151-153`

```cpp
/** Mode for how to determine the color space of the source image. Auto will let the factory decide
 *  based on header metadata or bit depth. Linear or SRGB will force the color space on the resulting texture. */
UPROPERTY(Transient)
ETextureSourceColorSpace ColorSpaceMode;
```

**Exact answers to the brief's question 1:** UPROPERTY name is **`ColorSpaceMode`**, type
**`ETextureSourceColorSpace`**. Note `UPROPERTY(Transient)` — no `EditAnywhere`, no `BlueprintReadWrite`.
That is the whole problem, and it is proved in §3.

### What the three values do — `EditorFactories.cpp:3267-3279`

```cpp
if (ColorSpaceMode == ETextureSourceColorSpace::Auto)
{
	Texture->SRGB = UE::TextureUtilitiesCommon::GetDefaultSRGB(TCSettings, Format, bSRGB);
}
else if (ColorSpaceMode == ETextureSourceColorSpace::Linear)
{
	Texture->SRGB = false;
}
else
{
	check(ColorSpaceMode == ETextureSourceColorSpace::SRGB);
	Texture->SRGB = true;
}
```

The factory knob is **only a writer for `UTexture::SRGB`**. Same code at `EditorFactories.cpp:3690-3698`
(UDIM path) and `:3467`. Default is `Auto` (`EditorFactories.cpp:2847`).

**Consequence:** the fallback in §4 is not a downgrade — it writes *the exact same field the factory
would have written*. The only loss is that you must write it after the import rather than during it.

---

## 2. Grep results — declaration sites

`ETextureSourceColorSpace` / `TextureSourceColorSpace` / `ColorSpaceMode` across `Engine/Source`:

| file:line | what |
|---|---|
| `Editor/UnrealEd/Classes/Factories/TextureFactory.h:39` | **enum DECLARED** |
| `Editor/UnrealEd/Classes/Factories/TextureFactory.h:153` | the `ColorSpaceMode` UPROPERTY |
| `Editor/UnrealEd/Private/Factories/EditorFactories.cpp:2847,3267,3271,3277,3690,3694,3698` | all uses |
| `Runtime/Engine/Classes/Engine/TextureDefines.h:438` | `//TODO: Rename nearly-colliding ETextureSourceColorSpace enum in TextureFactory.h` |
| `Runtime/GeometryFramework/.../BaseDynamicMeshComponent.h:324` | **false positive** — `EDynamicMeshVertexColorTransformMode ColorSpaceMode`, unrelated |

The TODO at `TextureDefines.h:438` is Epic flagging the name collision themselves. It introduces the
*other* colour-space enum, `ETextureColorSpace` (`TextureDefines.h:440-459`, entries `TCS_None`,
`TCS_sRGB`, `TCS_Rec2020`, … `TCS_Custom`) plus `ETextureSourceEncoding` (`TextureDefines.h:414-436`,
entries `TSE_None`, `TSE_Linear`, `TSE_sRGB`, `TSE_ST2084`, …). **Neither is the factory knob** — those are
primaries/transfer-curve metadata, used by the asset-level struct in §4.

There is **no `ColorSpaceMode` property in `Runtime/Engine`** on any texture class. The only way to set it
is the factory.

---

## 3. How the enum surfaces in Python — proved, and the answer is "it does not"

**Evidence chain, all source-derived.** `PyGenUtil` / `PyWrapperTypeRegistry` in
`Engine/Plugins/Experimental/PythonScriptPlugin/Source/PythonScriptPlugin/Private/`.

### 3a. The `E`-stripping rule *would* give `unreal.TextureSourceColorSpace`

`PyGenUtil.cpp:2892-2896` (and duplicated at `:3053-3057`):

```cpp
// Strip the "E" prefix from enum names
if (InField.IsA<UEnum>() && FieldName.Len() >= 2 && FieldName[0] == TEXT('E') && FChar::IsUpper(FieldName[1]))
{
	FieldName.RemoveAt(0, EAllowShrinking::No);
}
```

`GetEnumPythonName` → `GetFieldPythonNameImpl` (`PyGenUtil.cpp:3098-3101`). No `ScriptName` metadata
exists on `ETextureSourceColorSpace`, so the mechanical result is `TextureSourceColorSpace`.
Entries would be upper-cased by `PyGenUtil.cpp:3161` → `AUTO`, `LINEAR`, `SRGB`.

**So `unreal.TextureSourceColorSpace.LINEAR` is the name it *would* have.** It is not the name it has.

### 3b. But bare `UENUM()` is not script-exposed — gate 1

`PyGenUtil.cpp:1583-1601`:

```cpp
bool IsScriptExposedEnum(const UEnum* InEnum)
{
	if (IsBlueprintGeneratedEnum(InEnum))     return true;
	if (InEnum->GetBoolMetaData(BlueprintTypeMetaDataKey)) return true;
	if (InEnum->GetBoolMetaData(NotBlueprintTypeMetaDataKey)) return false;
	return false;                              // <-- bare UENUM() lands here
}
```

`ETextureSourceColorSpace` is declared `UENUM()` — **no `BlueprintType`**. It is not blueprint-generated.
Therefore `IsScriptExposedEnum` → **false**, so `ShouldExportEnum` (`PyGenUtil.cpp:1795-1797`) → **false**.

### 3c. Referenced types bypass that gate — and this one is never referenced

`PyWrapperTypeRegistry.cpp:1174` and `:1200`:

```cpp
static const EPyTypeGenerationFlags ReferenceGenerationFlags =
	EPyTypeGenerationFlags::ForceShouldExport | EPyTypeGenerationFlags::IncludeBlueprintGeneratedTypes;
...
for (const UEnum* Enum : InGeneratedWrappedTypeReferences.EnumReferences)
	GenerateWrappedEnumType(Enum, ..., ReferenceGenerationFlags);
```

and the gate itself, `PyWrapperTypeRegistry.cpp:2507`:

```cpp
if (!EnumHasAnyFlags(InGenerationFlags, EPyTypeGenerationFlags::ForceShouldExport)
	&& !PyGenUtil::ShouldExportEnum(InEnum))
{ return nullptr; }
```

So an enum **is** force-generated if any *exported* property or function signature references it. That is
why `unreal.TextureCompressionSettings` exists even though `TextureDefines.h:390` is also a bare `UENUM()`:
it is referenced by `UTexture::CompressionSettings`, which **is** exported.

`ETextureSourceColorSpace` is referenced by exactly one thing — `UTextureFactory::ColorSpaceMode` — and
that property is not exported. So it never enters `EnumReferences`, never gets forced, and
**`unreal.TextureSourceColorSpace` does not exist**.

`ETextureColorSpace` and `ETextureSourceEncoding` **do** exist, because they are referenced by
`FTextureSourceColorSettings` ← `UTexture::SourceColorSettings` (`Texture.h:1585-1586`), which is
`BlueprintReadWrite`. This independently corroborates `Research/web_texture_colorspace_2026-09-29.md:86-96`.

### 3d. `ColorSpaceMode` is not a Python attribute — gate 2

`PyGenUtil.cpp:1609-1613`:

```cpp
bool IsScriptExposedProperty(const FProperty* InProp)
{
	return !InProp->HasMetaData(ScriptNoExportMetaDataKey)
		&& InProp->HasAnyPropertyFlags(CPF_BlueprintVisible | CPF_BlueprintAssignable);
}
```

`ColorSpaceMode` is `UPROPERTY(Transient)` → neither `CPF_BlueprintVisible` nor `CPF_BlueprintAssignable`
→ `ShouldExportProperty` (`PyGenUtil.cpp:1805-1809`) → **false**. The editor-only path
`ShouldExportEditorOnlyProperty` (`:1811-1815`) requires `CPF_Edit` (i.e. `EditAnywhere`) → also **false**.

This is exactly why Epic's published 30-property list for `TextureFactory` contains `compression_settings`,
`lod_group`, `mip_gen_settings`, `shading_model`, `flip_normal_map_green_channel` — every `EditAnywhere`
UPROPERTY in the header — and **no** `color_space_mode`
(`Research/web_texture_colorspace_2026-09-29.md:36-67`). My source reading and that fetched list agree
property-for-property.

### 3e. …and `set_editor_property` cannot rescue it

`get/set_editor_property` is documented as "any property **visible to the editor**"
(`PyWrapperObject.cpp:1133-1135`) and does use **raw reflection**, not the filtered descriptor list —
`FindEditorPropertyImpl`, `PyWrapperObject.cpp:749-773`:

```cpp
const FProperty* ResolvedProp = Class->FindPropertyByName(ResolvedName);
```

So the *name* `color_space_mode` **will** resolve. The value is where it dies.
`NativizeProperty` → `NativizeEnumEntry` (`PyConversion.cpp:613-627`):

```cpp
EnsureWrappedBlueprintEnumType(EnumType);
PyTypeObject* PyEnumType = FPyWrapperTypeRegistry::Get().GetWrappedEnumType(EnumType);
FPyWrapperEnumPtr PyEnum = FPyWrapperEnumPtr::StealReference(FPyWrapperEnum::CastPyObject(PyObj, PyEnumType, &Result));
```

`EnsureWrappedBlueprintEnumType` (`PyConversion.cpp:597-611`) generates **only** for
`IsBlueprintGeneratedEnum` — native C++ enums are skipped. `GetWrappedEnumType`
(`PyWrapperTypeRegistry.cpp:2668-2678`) then returns the **generic, entry-less** `PyWrapperEnumType`.
`CastPyObject` therefore rejects a plain `int` as well as any real enum entry.

**Verdict: `color_space_mode` is unreachable from UE 5.8 Python by every route.** There is no enum symbol
to pass and no int coercion. The `need(...)` call cannot be made to succeed — it must be removed.

---

## 4. The fallback: asset-level colour space on `unreal.Texture`

All on the **`UTexture` base class** (`Texture.h:1260`; it is the only `UCLASS` in the file after :1259,
so every line below is on the base, inherited by `Texture2D`/`TextureCube`/…).

| C++ | file:line | specifiers | Python |
|---|---|---|---|
| `SRGB : 1` | `Texture.h:1571-1573` | `EditAnywhere, BlueprintReadWrite`, `DisplayName="sRGB"` | `srgb` (bool) |
| `CompressionSettings` | `Texture.h:1510-1512` | `EditAnywhere, BlueprintReadWrite` | `compression_settings` |
| `LODGroup` | `Texture.h:1542-1544` | `EditAnywhere, BlueprintReadWrite` | `lod_group` |
| `SourceColorSettings` | `Texture.h:1584-1586` | `EditAnywhere, BlueprintReadWrite` | `source_color_settings` (struct) |

**There is no `force_linear` and no `color_space` bool.** `srgb` is the switch; `srgb=False` *is* linear.
This is also what your current ingest already relies on — confirmed as a live fallback.

Python name derivation, for the record: `GetPropertyPythonName` (`PyGenUtil.cpp:3298-3302`) →
`PythonizePropertyName` (`:1951-1982`) → no `b`/`In` prefix to strip on `SRGB` → `PythonizeName(Lower)` →
**`srgb`**.

`FTextureSourceColorSettings` (`Texture.h:1217-1257`) is a **struct**, not an enum — it carries
`EncodingOverride` (`ETextureSourceEncoding`) and `ColorSpace` (`ETextureColorSpace`) plus four
chromaticity `Vector2D`s. This matches `web_texture_colorspace_2026-09-29.md:82-96`.

### 4a. Two behaviours that will bite a roughness/AO pipeline

**(i) sRGB is force-disabled for some compression settings.**
`Texture.cpp:773-780`, inside `UTexture::ValidateSettingsAfterImportOrEdit` (declared `:616`):

```cpp
const bool bPreventSRGB = CompressionSettings == TC_Alpha || CompressionSettings == TC_Normalmap
	|| CompressionSettings == TC_Masks || UE::TextureDefines::IsHDR(CompressionSettings);
if (bPreventSRGB && SRGB == true) { SRGB = false; bRequiresNotifyMaterials = true; }
```

Good news for `TC_MASKS` / `TC_NORMALMAP` / `TC_ALPHA` — you cannot get them wrong.
**Danger:** because this runs *after import and after edit*, setting `srgb=True` on a `TC_MASKS` texture
silently reverts. It also means `srgb=False` on a `TC_DEFAULT` map is **not** self-enforcing — nothing
stops it from being wrong.

**(ii) `Auto` is a trap for 16-bit and float sources.**
`GetDefaultSRGB`, `Runtime/TextureUtilitiesCommon/Private/TextureImportSettings.cpp:296-334`:

```cpp
if (TC == TC_Default || TC == TC_EditorIcon)
{
	if (ERawImageFormat::GetFormatNeedsGammaSpace(...)) return ImportImageSRGB;   // U8/BGRA8
	else return true;   // "counter-intuitively, U16 and F32 always want SRGB *on*"
}
else
{
	// TC_HDR, NormalMap, etc. we want SRGB off
	return false;
}
```

So a **16-bit or float roughness map imported as `TC_Default` gets sRGB forced ON** by `Auto`. This is
precisely the case the unreachable `ColorSpaceMode = Linear` existed to protect against, and it is why the
explicit post-import `srgb = False` in §5 is load-bearing rather than redundant. `Texture.cpp:319-322`
documents the reason: `SRGB` is overloaded onto both source interpretation and platform encoding.

---

## 5. The working snippet

Write it against the imported asset, after `AssetImportTask.execute_import`. Delete the
`need("TextureSourceColorSpace", ...)` call at `ingest_assets.py:236` and the
`set_prop(f, "color_space_mode", ...)` at `:335`.

```python
import unreal

TC_DEFAULT   = unreal.TextureCompressionSettings.TC_DEFAULT
TC_NORMALMAP = unreal.TextureCompressionSettings.TC_NORMALMAP
TC_MASKS     = unreal.TextureCompressionSettings.TC_MASKS
TG_COLOR     = unreal.TextureGroup.TEXTUREGROUP_WORLD
TG_DATA      = unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP


def _srgb_for(role: str) -> bool:
    """True = sRGB on (colour); False = linear (roughness / normal / AO / masks)."""
    return role in {"basecolor", "emissive", "specular", "decal"}


def import_texture(src: str, dest: str, role: str) -> "unreal.Texture2D":
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.replace_existing_settings = True   # keep the settings set below
    # NOTE: do NOT pin task.factory — see §6.
    task.execute_import()

    tex = unreal.load_asset(task.imported_object_paths[0])

    if role == "normal":
        tex.set_editor_property("compression_settings", TC_NORMALMAP)
        tex.set_editor_property("lod_group", TG_DATA)
        # sRGB is force-off for TC_Normalmap (Texture.cpp:773-780); set for clarity.
        tex.set_editor_property("srgb", False)
    elif role in {"roughness", "ao", "mask", "metallic"}:
        tex.set_editor_property("compression_settings", TC_MASKS)
        tex.set_editor_property("lod_group", TG_COLOR)
        # REQUIRED: Auto would leave this ON for U16/F32 sources
        # (TextureImportSettings.cpp:317-323). Explicit, because nothing enforces it.
        tex.set_editor_property("srgb", False)
    else:
        tex.set_editor_property("compression_settings", TC_DEFAULT)
        tex.set_editor_property("lod_group", TG_COLOR)
        tex.set_editor_property("srgb", True)

    unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return tex
```

**sRGB on for a colour map** — the last branch: `compression_settings = TC_DEFAULT`,
**`srgb = True`**.

**Linear off-sRGB for roughness / AO** — `compression_settings = TC_MASKS`,
**`srgb = False`**.
**Normal map** — `compression_settings = TC_NORMALMAP`; `srgb` is already force-disabled by
`Texture.cpp:773-780`, so setting it `False` is documentation, not a change.

Equivalent direct-attribute form, since `SRGB` is `BlueprintReadWrite` and therefore a real Python
attribute (not just an `editor_property`):

```python
tex.srgb = False
```

### Robustness notes

- Use `set_editor_property` for the enum-typed fields and plain assignment for `srgb`; both work, and
  `set_editor_property` is the more predictable of the two.
- Verify, do not assume:
  `assert tex.get_editor_property("srgb") is False` after the linear branches. For `TC_MASKS` the
  engine enforces it; for `TC_DEFAULT` nothing does.
- `unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP` is **UNVERIFIED** — I did not read the
  `TEXTUREGROUP_*` enumerator list in `TextureDefines.h:27ff`. Confirm the exact member name, or use
  `lod_group` values you already have working in `ingest_assets.py`.
- The exact Python spelling of the `FTextureSourceColorSettings` struct — `unreal.TextureSourceColorSettings`
  per `web_texture_colorspace_2026-09-29.md:80-96` — is **UNVERIFIED from source**: I found no
  `ScriptName` metadata on the `USTRUCT` at `Texture.h:1217`, and struct prefix handling differs from the
  `E`-strip rule proven in §3a. The **member** names `encoding_override` / `color_space` are corroborated
  by the web lane. You do not need this struct: `srgb` covers the sRGB/linear axis on its own.

---

## 6. Separate finding: do not pin `task.factory` in 5.8

Epic's own first-party Python, `Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/texture.py:28-31`:

```python
# Validate via TextureFactory without pinning task.factory; pinning
# bypasses the Interchange path, which legacy UTextureFactory mishandles.
require_factory_supports(source_file, unreal.TextureFactory())
```

In 5.8, texture import runs through **Interchange** by default. Assigning `task.factory =
unreal.TextureFactory()` opts out of it. The snippet in §5 deliberately leaves `task.factory` unset.
**UNVERIFIED** — the consequence of *how* Interchange "mishandles" legacy factories was not traced; only
the Epic comment is quoted. Worth checking against your ingest before relying on it.

---

## 7. Corrections to the existing project docs

`_staging/build/INGEST.md:65-66,299` and `ingest_assets.py:175-191` state that the factory's colour-space
knob is `ColorSpaceMode` and that `ColorSpaceMode = Linear` is "load-bearing". The C++ property reference
is **correct** (`TextureFactory.h:151-153`). The claim that it is settable — and the resulting
`need("ETextureSourceColorSpace", ...)` at `ingest_assets.py:236` — is **not**, and should be rewritten to
say the C++ property exists but is unreachable from 5.8 Python, with the post-import `srgb` write as the
supported path. `ingest_level_materials.py:1276` and `:1353` already say this correctly — those two
files contradict `INGEST.md`.

`Research/web_texture_colorspace_2026-09-29.md` is **correct** on the Python API surface and correctly
identifies `TextureSourceColorSettings` as a struct. It is incomplete in one respect: it concludes from
the documented property list that `color_space_mode` is "not there", and does not consider the raw-reflection
`get/set_editor_property` route (`PyWrapperObject.cpp:756`). That route does find the property — it fails
one step later, on enum nativization (§3e). Same conclusion, incomplete reasoning.

---

## 8. Evidence index

| Claim | file:line |
|---|---|
| Enum declared `Auto/Linear/SRGB` | `Editor/UnrealEd/Classes/Factories/TextureFactory.h:38-45` |
| `UPROPERTY(Transient) ColorSpaceMode` | `Editor/UnrealEd/Classes/Factories/TextureFactory.h:151-153` |
| Default `Auto` | `Editor/UnrealEd/Private/Factories/EditorFactories.cpp:2847` |
| Three modes write `Texture->SRGB` | `Editor/UnrealEd/Private/Factories/EditorFactories.cpp:3267-3279` (+`:3690-3698`, `:3467`) |
| `TextureFactory.h` is not in Runtime/Engine | engine-wide `Get-ChildItem -Recurse -Filter TextureFactory.h` → only `Editor/UnrealEd/Classes/Factories/` |
| Name collision TODO | `Runtime/Engine/Classes/Engine/TextureDefines.h:438` |
| `ETextureColorSpace` | `Runtime/Engine/Classes/Engine/TextureDefines.h:440-459` |
| `ETextureSourceEncoding` | `Runtime/Engine/Classes/Engine/TextureDefines.h:414-436` |
| `UTexture::SRGB` (`sRGB`) | `Runtime/Engine/Classes/Engine/Texture.h:1571-1573` |
| `UTexture::CompressionSettings` | `Runtime/Engine/Classes/Engine/Texture.h:1510-1512` |
| `UTexture::LODGroup` | `Runtime/Engine/Classes/Engine/Texture.h:1542-1544` |
| `UTexture::SourceColorSettings` | `Runtime/Engine/Classes/Engine/Texture.h:1584-1586` |
| `FTextureSourceColorSettings` struct | `Runtime/Engine/Classes/Engine/Texture.h:1217-1257` |
| sRGB force-off for TC_Alpha/Normalmap/Masks/HDR | `Runtime/Engine/Private/Texture.cpp:773-780` (in `ValidateSettingsAfterImportOrEdit`, `:616`) |
| `GetDefaultSRGB` — U16/F32 force sRGB ON | `Runtime/TextureUtilitiesCommon/Private/TextureImportSettings.cpp:296-334` |
| `E`-prefix strip rule | `PythonScriptPlugin/Private/PyGenUtil.cpp:2892-2896`, `:3053-3057` |
| Enum entry upper-casing | `PythonScriptPlugin/Private/PyGenUtil.cpp:3161` |
| Bare `UENUM()` not script-exposed | `PythonScriptPlugin/Private/PyGenUtil.cpp:1583-1601` |
| `ShouldExportEnum` | `PythonScriptPlugin/Private/PyGenUtil.cpp:1795-1797` |
| Property needs `CPF_BlueprintVisible` | `PythonScriptPlugin/Private/PyGenUtil.cpp:1609-1613`, `:1805-1809`, `:1811-1815` |
| Referenced types force-exported | `PythonScriptPlugin/Private/PyWrapperTypeRegistry.cpp:1174`, `:1200`, `:2507` |
| `get/set_editor_property` uses raw reflection | `PythonScriptPlugin/Private/PyWrapperObject.cpp:749-773`, `:1133-1135` |
| Enum nativization fails for native UENUM | `PythonScriptPlugin/Private/PyConversion.cpp:597-611`, `:613-627` |
| `GetWrappedEnumType` returns entry-less fallback | `PythonScriptPlugin/Private/PyWrapperTypeRegistry.cpp:2668-2678` |
| Python property-name casing | `PythonScriptPlugin/Private/PyGenUtil.cpp:3298-3302`, `:1951-1982` |
| Epic: don't pin `task.factory` in 5.8 | `Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/texture.py:28-31` |

## 9. UNVERIFIED

- Exact `TEXTUREGROUP_*` enumerator names in the §5 snippet (`TextureDefines.h:27ff` not read).
- Exact Python name of `FTextureSourceColorSettings` (no `ScriptName` found; see §5).
- Interchange-vs-legacy-factory consequence beyond Epic's own comment (§6).
- No editor was launched and no Python was executed. Every claim above is derived from source or from the
  prior web lane's fetched Epic docs. The one runtime-shaped claim — that the snippet behaves as
  described — is untested.
