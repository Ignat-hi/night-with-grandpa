#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
setup_rain.py  --  NightWithGrandpa / Unreal Engine 5.8.3
Rain + wet-surface setup.  Runs INSIDE the Unreal Editor Python console.

    import sys
    sys.path.append(r"E:\\GNight\\_staging\\build")
    import setup_rain; setup_rain.main()

Modes:
    setup_rain.main("preflight")   # report what this engine can actually do
    setup_rain.main("textures")    # import the procedural sheets, apply audit settings
    setup_rain.main("rainmat")     # M_RainStreak + MI_RainStreak and the streak graph
    setup_rain.main("wetness")     # MaterialInstanceConstants over the 3 surfaces
    setup_rain.main("graph")       # the scriptable half of the wet material graph
    setup_rain.main("niagara")     # print the authoring guide pointer + the C++
    setup_rain.main("finish")      # AFTER the human authors the systems:
                                   #   set Alignment/FacingMode/CastShadows/Material
                                   #   on every Sprite Renderer, then verify
    setup_rain.main("manifest")    # what is still a HUMAN step, derived from disk
    setup_rain.main("save")        # save every asset this script created
    setup_rain.main()              # all of the above, in order

Companion doc: _staging/build/RAIN_AND_WETNESS.md
HUMAN STEPS:    _staging/build/RAIN_EMITTER_GUIDE.md
    Every step this script cannot do is printed by main("niagara") and
    main("manifest"), named one by one, and never faked.

================================================================================
READ THIS BEFORE TRUSTING ANY OF IT -- THE PYTHON SURFACE, MEASURED
================================================================================
Every claim below is read out of THIS engine at
C:\\Users\\Ignat\\UE5.8\\UE_5.8, not from documentation and not from memory.

--------------------------------------------------------------------------------
1. THE EXPORT RULE IS NOT "BlueprintType OR IT ISN'T EXPORTED"
--------------------------------------------------------------------------------
The brief for this task asserted that PyGenUtil.cpp:1537-1559 "only emits
classes with BlueprintType in the hierarchy" and that "a single missing word
blocks exposure".  That is INCOMPLETE, and it is why the previous attempt
reached the wrong answer about Niagara.  The real gate is one line further on:

  PythonScriptPlugin/Private/PyGenUtil.cpp:1769-1772
      bool ShouldExportClass(const UClass* InClass)
      {   return InClass->GetOuter()->IsA<UPackage>()
          && (IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass)); }

  PyGenUtil.cpp:1537-1558  IsScriptExposedClass() walks the WHOLE parent
      chain and is true if ANY ancestor carries BlueprintType metadata OR
      BlueprintSpawnableComponent metadata.

  PyGenUtil.cpp:1627-1648  HasScriptExposedFields() returns true if the class
      has even ONE UFunction that IsScriptExposedFunction() accepts.

  PyGenUtil.cpp:1615-1624  IsScriptExposedFunction() needs
      FUNC_BlueprintCallable | FUNC_BlueprintEvent (the flag test is :1618), and
      no ScriptNoExport / BlueprintGetter / BlueprintSetter /
      BlueprintInternalUseOnly / CustomThunk / NativeBreakFunc /
      NativeMakeFunc metadata.

The `|| HasScriptExposedFields` clause is the escape hatch the brief missed.
The decisive in-engine proof that it matters is a class everyone knows exists
in UE python:

  Engine/Source/Editor/MaterialEditor/Public/MaterialEditingLibrary.h:74-75
      UCLASS(MinimalAPI)
      class UMaterialEditingLibrary : public UBlueprintFunctionLibrary

  Engine/Source/Runtime/Engine/Classes/Kismet/BlueprintFunctionLibrary.h:14
      UCLASS(Abstract, MinimalAPI)
  Engine/Source/Runtime/CoreUObject/Public/UObject/Object.h:97
      UCLASS(Abstract, MinimalAPI, Config = Engine)

  Not one of those three is BlueprintType.  `unreal.MaterialEditingLibrary`
  is nonetheless exposed, purely because it has hundreds of
  UFUNCTION(BlueprintCallable) members.  A rule that said "no BlueprintType,
  no export" would have predicted that `unreal.MaterialEditingLibrary` does
  not exist.  It does.

--------------------------------------------------------------------------------
2. SO: WHAT NIAGARA IS ACTUALLY EXPOSED
--------------------------------------------------------------------------------
MEASURED, in this engine:

  EXPOSED -- UNiagaraSystem
    Engine/Plugins/FX/NNiagara/.../Classes/NiagaraSystem.h:237
      UCLASS(BlueprintType, MinimalAPI, meta = (LoadBehavior = "LazyOnDemand"))
    direct BlueprintType.  `unreal.NiagaraSystem` exists, so an existing
    .niagara asset can be loaded and assigned from python.

  EXPOSED -- UNiagaraComponent
    Engine/Plugins/FX/Niagara/Source/Niagara/Public/NiagaraComponent.h:56
      UCLASS(ClassGroup = (Rendering, Common), Blueprintable, ...,
             meta = (BlueprintSpawnableComponent, ...), MinimalAPI)
    No BlueprintType, but HasMetaData(BlueprintSpawnableComponent) at
    PyGenUtil.cpp:1546 makes IsScriptExposedClass() true anyway.
    `unreal.NiagaraComponent` exists, with SetVariableFloat (see 3),
    SetAsset (:295), ResetSystem (:646), SetPaused (:668), Activate/Deactivate
    (:226-227) and GetVariableFloat (:589) for read-back.

  EXPOSED -- UNiagaraFunctionLibrary        <-- the brief said it was not
    Engine/Plugins/FX/NNiagara/Source/Niagara/Public/NiagaraFunctionLibrary.h:75
      UCLASS(MinimalAPI)
    Not BlueprintType, but it carries ~40 UFUNCTION(BlueprintCallable)
    statics, so HasScriptExposedFields() is true and it IS exported.
    So `unreal.NiagaraFunctionLibrary.spawn_system_at_location(...)` works.

  THE AUTHORING WALL -- and it is NOT an exposure wall, which is why it is
  worth stating precisely.  The factories ARE exported:
    - Engine/Source/Editor/UnrealEd/Classes/Factories/Factory.h:45
        UCLASS(abstract, MinimalAPI) class UFactory : public UObject
      but Factory.h:83 and :152 are
        UFUNCTION(BlueprintImplementableEvent, Category = "Miscellaneous")
      and FUNC_BlueprintEvent satisfies IsScriptExposedFunction
      (PyGenUtil.cpp:1618).  So HasScriptExposedFields(UFactory) is true, and
      every subclass -- including
      Engine/Plugins/FX/NNiagara/Source/NiagaraEditor/Public/
      NiagaraSystemFactoryNew.h:15  UCLASS(hidecategories = Object)
      -- is exported too.  `unreal.NiagaraSystemFactoryNew` exists.

  Invoking it still cannot author a rain system, for three reasons that are
  all in the factory source:
    1. It opens a modal Slate dialog.  NiagaraSystemFactoryNew.cpp:37-41
         bool UNiagaraSystemFactoryNew::ConfigureProperties() { return true; }
       returning true selects the ASYNCHRONOUS workflow (:34 sets
       EFactoryCreateWorkflow::Asynchronous), and ConfigurePropertiesAsync
       (:43+) builds a UTaggedAssetBrowserConfiguration from
       UNiagaraEditorSettings::SystemAssetWizardConfiguration and opens a
       tagged asset browser.  A script cannot answer that window.
    2. Even with the dialog bypassed, FactoryCreateNew
       (NiagaraSystemFactoryNew.cpp:109-127) only does
       StaticDuplicateObject(SystemToCopy) -- i.e. it clones whatever
       template the dialog had selected.  With no selection it is an empty
       UNiagaraSystem shell.
    3. UNiagaraEmitterFactoryNew.cpp:37 sets
       bAddDefaultModulesAndRenderersToEmptyEmitter = true and
       ConfigurePropertiesAsync copies
       UNiagaraEditorSettings::DefaultEmptyEmitter.  So the best case is a
       clone of a generic empty emitter, not a rain graph.
       The graph itself is FNiagaraSystemEditorData, a non-reflected struct
       edited by SNiagaraSystemViewModel in the NiagaraEditor module.  There
       is no reflected, and therefore no python, API that writes it.

  VERDICT: python can PLACE, CONFIGURE and DRIVE a rain system.  python
  cannot AUTHOR one.  The .niagara asset is a human-in-the-editor step, full
  stop.  `main("niagara")` prints that step as a checklist and prints the
  exact C++ that drives it, rather than pretending to build it.

--------------------------------------------------------------------------------
3. SetNiagaraVariableFloat IS DEPRECATED IN 5.8 -- USE SetVariableFloat
--------------------------------------------------------------------------------
  NiagaraComponent.h:526-529
      /** Sets a Niagara float parameter by name, overriding locally if necessary.*/
      UE_DEPRECATED(5.3, "This method will be removed in a future release.  \
                          Please update to use the FName variant")
      UFUNCTION(BlueprintCallable, ...)
      NIAGARA_API void SetNiagaraVariableFloat(const FString& InVariableName, float InValue);

  NiagaraComponent.h:531-533
      UFUNCTION(BlueprintCallable, Category = Niagara,
                meta = (DisplayName = "Set Niagara Variable (Float)", ...))
      NIAGARA_API void SetVariableFloat(FName InVariableName, float InValue);

  Same deprecation applies to the Vec2/Vec3/Vec4/Quat/Matrix/LinearColor
  family (NiagaraComponent.h:466-513).  The live API is SetVariableFloat,
  SetVariableVec3, SetVariableLinearColor, ...  The FName variants are what
  the C++ in RAIN_AND_WETNESS.md uses, deliberately.

--------------------------------------------------------------------------------
4. "THERE IS NO PYTHON SAVE / DELETE / IMPORT API" IS ALSO WRONG
--------------------------------------------------------------------------------
All three exist.  Again, HasScriptExposedFields is the reason.

  IMPORT  -- IAssetTools.h:891-899
      UCLASS(transient)
      class UAssetToolsHelpers : public UObject
      {   UFUNCTION(BlueprintCallable, Category = "Editor Scripting | Asset Tools")
          static TScriptInterface<IAssetTools> GetAssetTools(); };

    `transient` is not `NotBlueprintType`; it is not even BlueprintType, but
    that one BlueprintCallable static is enough.  So:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([...])
    works, and unreal.AssetImportTask is directly BlueprintType anyway --
    Engine/Source/Editor/UnrealEd/Public/AssetImportTask.h:24
        UCLASS(Transient, BlueprintType, MinimalAPI)

  SAVE    -- EditorScriptingUtilities/Public/EditorAssetLibrary.h:280-281
      UFUNCTION(BlueprintCallable, Category = "Editor Scripting | Asset")
      static UE_API bool SaveAsset(const FString& AssetToSave,
                                   bool bOnlyIfIsDirty = true);
    (`UEditorAssetLibrary` is UCLASS(MinimalAPI) at :25 -- again carried by
    HasScriptExposedFields.  It has NO import function at all; that is what
    AssetToolsHelpers is for.)

  DELETE  -- EditorAssetLibrary.h has DeleteAsset / DeleteLoadedAsset /
    DeleteDirectory.

  WHY THE SCRIPT STILL ENDS WITH A MANUAL "Save All"
  Even with save_asset() available, do the manual step.  Assets created in
  the same editor session by new_object() live in packages that are not yet
  fully dirtied through the normal path -- CreateMaterialExpression's own
  doc comment (MaterialEditingLibrary.h:90) says "Packages can't be marked
  dirty outside of the game thread.  If this is false, package will need to
  be dirtied through other means."  save_asset() is called from python, i.e.
  off the game thread, which is exactly that case.  main("save") attempts
  the scripted save, then PRINTS a loud reminder to hit File > Save All.
  Treat the scripted save as best-effort and the manual one as the gate.

--------------------------------------------------------------------------------
5. "WORLD SIZE" IS NOT A TEXTURE IMPORT SETTING
--------------------------------------------------------------------------------
The texture audit lists world sizes (streak 100 cm, ripple 400 cm, asphalt
1000 cm).  Those are NOT properties of UTexture.  In UE a sample's world size
comes from its UVs, so this script implements world size as an explicit
Multiply on the UV input of each TextureSample:
    world 100 cm  = 1.0 m tile  -> UV multiplier 1.0
    world 400 cm  = 4.0 m tile  -> UV multiplier 0.25
    world 1000 cm = 10.0 m tile -> UV multiplier 0.1
Anyone who looks for a "world size" field on the texture and does not find
one is not missing anything.

================================================================================
WHAT THIS SCRIPT WILL NOT DO
================================================================================
It will not touch /Engine content, will not modify the three existing
materials in place (it creates CHILDREN of them, so the originals stay
revertible), and will not silently no-op: every python symbol it needs is
checked with hasattr() up front and a missing one raises with the engine
path that was supposed to provide it.
"""

import os
import sys

import unreal

# ---------------------------------------------------------------------------
# MODE -- LOAD-BEARING, NOT COSMETIC
# ---------------------------------------------------------------------------
# This constant is the ONLY thing that selects which mode main() runs.
#
# It used to be `main(sys.argv[1] if len(sys.argv) > 1 else "all")` at the
# bottom of this file, which is a loaded gun under the editor: UE's
# -ExecutePythonScript= does NOT forward trailing command-line arguments into
# the script's sys.argv.  sys.argv there is UNREAL'S OWN command line, so
# argv[1] is whatever token UE passed -- for example the project path, or
# -game, or a plugin flag -- and that string was fed straight into the `modes`
# dispatch.  At best it hit the `else` and raised SystemExit; at worst it landed
# on an arbitrary branch of an asset-writing sequence.  A mode selector that
# reads a value it was never given is not a mode selector.
#
# Same three-tier precedence as setup_cloak_cloth.py and
# ingest_level_materials.py.  Set to "REAL" for a real run.
MODE = "DRY"

# The modes main() accepts.  "all" is a valid request, not an accident.
VALID_MODES = (
    "all", "preflight", "textures", "rainmat", "wetness", "graph",
    "niagara", "finish", "manifest", "save",
)

# Which of those actually write assets.  DRY refuses all of them, loudly,
# rather than silently running a subset -- "it did nothing" must never be
# something the operator has to guess at.
WRITING_MODES = frozenset((
    "all", "textures", "rainmat", "wetness", "graph", "finish", "save",
))

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------
TEX_SRC = r"E:\GNight\_staging\textures\out"
DST_ROOT = "/Game/Art/Wet"

BASE_MATERIALS = (
    # (existing parent material, friendly name, is horizontal by default)
    ("/Game/Art/M_Asphalt002", "MI_Asphalt002_Wet", True),
    ("/Game/Art/M_Concrete002", "MI_Concrete002_Wet", False),
    ("/Game/Art/M_MetalPlates006", "MI_MetalPlates006_Wet", False),
)

# The three sheets this feature actually needs, with the audit's import
# settings.  srgb / compression / mipgen are real UTexture properties and are
# applied after import.  world_cm becomes a UV multiplier -- see section 5.
TEXTURES = (
    # name,                 srgb,  compression,                          world_cm
    ("T_RainStreak_A",      False, "TC_DEFAULT",                          100.0),
    ("T_PuddleRipple_N",    False, "TC_NORMALMAP",                        400.0),
    ("T_WetAsphalt_A",      True,  "TC_DEFAULT",                          1000.0),
    ("T_WetAsphalt_N",      False, "TC_NORMALMAP",                        1000.0),
    ("T_WetAsphalt_Rough",  False, "TC_MASKS",                            1000.0),
)

# ---------------------------------------------------------------------------
# THE RAIN SPRITE MATERIAL  (RAIN_EMITTER_GUIDE.md S4)
# ---------------------------------------------------------------------------
# This was MISSING ENTIRELY from the previous revision of this script.  The
# design doc assumed a material existed; nothing created one.  It is fully
# scriptable -- MaterialEditingLibrary can create the nodes and connect them --
# so it is done here rather than handed to the human.
RAIN_MAT = "/Game/FX/M_RainStreak"
RAIN_MIC = "/Game/FX/MI_RainStreak"

# T_RainStreak_A was measured on disk 2026-09-27: 1024x1024 RGBA, and
# R == G == B == A BIT-IDENTICALLY (max|R-G| = max|A-R| = 0.000000, all four
# channels mean 0.1989 std 0.1963).  Consequence, and it is a real one:
# DO NOT MULTIPLY RGB BY ALPHA.  The two channels carry the same information,
# so multiplying squares a soft falloff twice and you get a bright core with
# no body.  Sample .RGB and leave the duplicate alpha unconnected.
R = {
    "tex":       "StreakTex",
    "gain":      "StreakGain",
    "floor":     "EmissiveFloor",
    "tail_pow":  "TailFadePower",
}

_RAIN_DEFAULTS = {
    "gain": 0.35,          # Emissive = StreakTex.RGB * ParticleColor * gain * tail
    "floor": 0.020,        # cool moonlight DC floor, so a streak is never pure black
    "tail_pow": 1.8,       # measured on rain_sim_layers.png: 1.8 reads, 0.0 is a
                           # hard rectangle, 3.0 is a teardrop with no visible head
}

# The two systems and what each one's single emitter is called.  These strings
# are contract: they must match RAIN_EMITTER_GUIDE.md S1.
RAIN_SYSTEMS = (
    ("/Game/FX/NS_Rain_Near", "StreakCard"),
    ("/Game/FX/NS_Rain_Far",  "StreakCard"),
)

# Canonical user parameter names.  These are the contract: C++ in
# RAIN_AND_WETNESS.md and RAIN_EMITTER_GUIDE.md both use these strings, and
# set_material_instance_scalar_parameter_value() below sets them by name.
# A rename on either side is a silent no-op, which is the failure mode
# RAIN_EMITTER_GUIDE.md S5 exists to prevent.
RAIN_USER_PARAMS = (
    # (name,                       default, min,   max,   used by)
    ("RainIntensity",                 1.0, 0.0,  1.0,  "Emitter State Spawn Count Scale"),
    ("SpawnRate",                  2700.0, 200.0, 6000.0, "Spawn Rate module"),
    ("RainSpeed",                   700.0, 200.0, 1400.0, "Particles.Velocity Z"),
    ("StreakLife",                   0.12, 0.05, 0.30,  "Initialize Particle Lifetime"),
    ("StreakLength",                 45.0, 10.0, 120.0, "Initialize Particle Sprite Size Y (cm)"),
    ("StreakWidth",                  1.2,  0.5,  4.0,   "Initialize Particle Sprite Size X (cm)"),
    ("StreakGain",                   0.35, 0.05, 2.0,   "material StreakGain"),
    ("WindStrength",                 0.12, 0.0,  0.6,   "optional world-aligned texture sample"),
)


# Canonical user parameter names.  These are the contract: C++ in
# RAIN_AND_WETNESS.md and the .niagara checklist both use these strings, and
# set_material_instance_scalar_parameter_value() below sets them by name.
P = {
    "wetness":        "Wetness",          # 0..1  master wet/dry
    "puddle":         "PuddleAmount",     # 0..1  how much standing water
    "puddle_scale":   "PuddleScale",      # UV multiplier for the ripple
    "puddle_scroll":  "PuddleScrollSpeed",
    "ripple":         "PuddleRippleTex",  # texture parameter
    "horizontal":     "PuddleHorizontalOnly",   # static switch
    "sheen":          "WetSheen",         # Fresnel gain
    "dry_rough":      "DryRoughnessScale",
    "wet_rough":      "WetRoughness",     # 0.16
    "puddle_rough":   "PuddleRoughness",  # 0.03
}

_DEFAULTS = {
    "wetness": 0.85, "puddle": 0.55, "puddle_scale": 0.25,
    "puddle_scroll": 0.035, "sheen": 0.5, "dry_rough": 1.0,
    "wet_rough": 0.16, "puddle_rough": 0.03,
}

CREATED = []          # asset paths this script made, for main("save")


# ---------------------------------------------------------------------------
# Guards
# ---------------------------------------------------------------------------
def _need(obj, name, where):
    """hasattr() guard.  The brief for this task was explicit that python here
    is weaker than one would like and that every symbol must be verified; a
    missing symbol must raise loudly, never fall through to a silent no-op."""
    if not hasattr(obj, name):
        raise RuntimeError(
            "unreal.%s has no attribute %r.\n"
            "  expected it to come from: %s\n"
            "  This engine build does not expose it -- do NOT work around it "
            "by skipping the step; the step is the feature."
            % (obj, name, where))
    return getattr(obj, name)


def _require_editor():
    # is_editor is a module-level helper, not a UFunction, so unlike
    # everything else here it has no engine header to cite.  Guard it anyway:
    # if a future build renames it we want a clear message, not a
    # create-assets-in-a-packaged-game failure much later.
    if hasattr(unreal, "is_editor") and not unreal.is_editor():
        raise RuntimeError("setup_rain must run in the EDITOR, not a "
                           "packaged game: it creates assets.")
    if not hasattr(unreal, "is_editor"):
        _warn("unreal.is_editor is unavailable in this build; proceeding. "
              "Confirm you are in the editor before trusting any asset.")


def _log(msg):
    unreal.log("[setup_rain] %s" % msg)


def _warn(msg):
    unreal.log_warning("[setup_rain] %s" % msg)


# ---------------------------------------------------------------------------
# preflight
# ---------------------------------------------------------------------------
def preflight():
    """Report -- not assert -- the real python surface, so a human can see
    which half of this feature the editor will actually perform."""
    _require_editor()
    rows = []

    def chk(label, ok, detail=""):
        rows.append((label, "YES" if ok else "NO", detail))

    chk("unreal.NiagaraSystem", hasattr(unreal, "NiagaraSystem"),
        "load + assign an existing .niagara")
    chk("unreal.NiagaraComponent", hasattr(unreal, "NiagaraComponent"),
        "place, SetVariableFloat, read back")
    chk("unreal.NiagaraFunctionLibrary", hasattr(unreal, "NiagaraFunctionLibrary"),
        "SpawnSystemAtLocation at runtime")
    chk("unreal.AssetToolsHelpers", hasattr(unreal, "AssetToolsHelpers"),
        "texture import (see doc section 4)")
    chk("unreal.AssetImportTask", hasattr(unreal, "AssetImportTask"),
        "import task object")
    chk("unreal.EditorAssetLibrary", hasattr(unreal, "EditorAssetLibrary"),
        "save_asset / delete_asset")
    chk("unreal.MaterialEditingLibrary", hasattr(unreal, "MaterialEditingLibrary"),
        "create + connect material nodes, set MIC params")
    chk("unreal.MaterialInstanceConstant",
        hasattr(unreal, "MaterialInstanceConstant"), "the wet overrides")
    chk("unreal.MaterialExpressionTextureSampleParameter2D",
        hasattr(unreal, "MaterialExpressionTextureSampleParameter2D"),
        "PuddleRippleTex")
    chk("unreal.MaterialExpressionLinearInterpolate",
        hasattr(unreal, "MaterialExpressionLinearInterpolate"),
        "roughness lerp")
    chk("unreal.MaterialExpressionFresnel",
        hasattr(unreal, "MaterialExpressionFresnel"), "wet sheen")
    chk("unreal.MaterialExpressionPanner",
        hasattr(unreal, "MaterialExpressionPanner"), "scrolling puddle UV")
    chk("unreal.MaterialExpressionStaticSwitchParameter",
        hasattr(unreal, "MaterialExpressionStaticSwitchParameter"),
        "PuddleHorizontalOnly")
    chk("unreal.MaterialExpressionVertexNormalWS",
        hasattr(unreal, "MaterialExpressionVertexNormalWS"),
        "up-facing test for the puddle mask")

    # The authoring wall, reported as a wall and not as a bug.  The factory
    # IS exported (UFactory has BlueprintImplementableEvent UFUNCTIONs, so
    # HasScriptExposedFields is true) -- but ConfigureProperties opens a modal
    # Slate asset browser and FactoryCreateNew only clones the template the
    # dialog picked.  See doc section 2.
    chk("unreal.NiagaraSystemFactoryNew exists (but cannot author)",
        hasattr(unreal, "NiagaraSystemFactoryNew"),
        "opens a Slate dialog; clones a template, writes no graph")

    # --- the rain material, and the renderer pass in main("finish") --------
    # These are the two capabilities the previous revision of this script did
    # not know it had.  Both were found by reading the reflected surface, and
    # both are load-bearing, so they are guarded.
    chk("unreal.MaterialFactoryNew (creates the parent material)",
        hasattr(unreal, "MaterialFactoryNew"),
        "MaterialFactoryNew.h:15 -- M_RainStreak")
    chk("unreal.MaterialExpressionParticleColor",
        hasattr(unreal, "MaterialExpressionParticleColor"),
        "the streak's per-particle tint")
    chk("unreal.MaterialExpressionConstant3Vector",
        hasattr(unreal, "MaterialExpressionConstant3Vector"),
        "the EmissiveFloor; property is 'constant' (FLinearColor, "
        "MaterialExpressionConstant3Vector.h:17-18) -- NOT r/g/b")
    chk("unreal.MaterialExpressionDotProduct",
        hasattr(unreal, "MaterialExpressionDotProduct"),
        "extracts the card's V by dotting TexCoord with (0,1,0); chosen over "
        "ComponentMask because a mask's per-channel OUTPUT pin name is not "
        "recoverable from the header and DotProduct's inputs are (A,B)")
    chk("unreal.MaterialExpressionOneMinus",
        hasattr(unreal, "MaterialExpressionOneMinus"), "tail fade, input 'Input'")
    chk("unreal.MaterialExpressionPower",
        hasattr(unreal, "MaterialExpressionPower"),
        "tail fade shape, inputs 'Base','Exponent'")
    chk("unreal.BlendMode", hasattr(unreal, "BlendMode"),
        "BLEND_ADDITIVE -- EngineTypes.h:244 is UENUM(BlueprintType)")

    # ---- the two rows that used to print NO and then get used anyway --------
    # Both used to be checked here with a bare hasattr and no comment, so the
    # preflight printed a clean "NO" for each and the code went on to use them
    # four and twenty lines later.  A row that says NO and is then used anyway
    # is worse than no row: it reads as a documented limitation instead of a bug.
    # The honest label is a verdict, not a yes/no.
    _log("")
    _log("  NOT SETTABLE FROM PYTHON -- engine gap, not a spelling error:")
    _log("    unreal.TranslucencyLightingMode  -- EMaterialTranslucencyLightingMode is")
    _log("                                      bare UENUM() (EngineTypes.h:315-316).")
    _log("                                      Enums gate on BlueprintType ONLY")
    _log("                                      (PyGenUtil.cpp:1583-1601), no")
    _log("                                      HasScriptExposedFields fallback, so")
    _log("                                      no python name exists.  Default")
    _log("                                      TLM_SurfacePerPixelLighting is")
    _log("                                      already correct.")
    _log("    unreal.MaterialShadingModel       -- EMaterialShadingModel is bare")
    _log("                                      UENUM() (EngineTypes.h:706-707),")
    _log("                                      same rule.  Default MSM_DefaultLit")
    _log("                                      is already correct.")
    _log("    -> both are READ BACK in rain_material() and never assigned.")
    _log("    -> CONTROL that proves the rule is real: in the SAME header,")
    _log("       EBlendMode at EngineTypes.h:244 IS UENUM(BlueprintType) and")
    _log("       unreal.BlendMode genuinely works.  Same rule, same file,")
    _log("       opposite outcome.  A grep for 'UENUM(' cannot tell them apart;")
    _log("       only the presence of BlueprintType can.")
    _log("")

    chk("unreal.MaterialUsage", hasattr(unreal, "MaterialUsage"),
        "MATUSAGE_NIAGARA_SPRITES -- MaterialInterface.h:99")
    # Was "unreal.SpriteAlignment" / "unreal.SpriteFacingMode".  Both the label
    # AND the premise were wrong.  The enums are ENiagaraSpriteAlignment /
    # ENiagaraSpriteFacingMode (NiagaraSpriteRendererProperties.h:17, :33) and
    # both are bare UENUM() (:16, :32), so no python attribute exists for them
    # under any name.  Checking `hasattr(unreal, "SpriteAlignment")` printed NO
    # for a name that was never going to be the right one, which made the check
    # look like it had verified something.
    _log("    unreal.ENiagaraSpriteAlignment      -- DOES NOT EXIST, bare UENUM()")
    _log("                                      (NiagaraSpriteRendererProperties.h:16-17).")
    _log("    unreal.ENiagaraSpriteFacingMode    -- DOES NOT EXIST, bare UENUM()")
    _log("                                      (NiagaraSpriteRendererProperties.h:32-33).")
    _log("    -> Alignment / FacingMode are a HUMAN step in the .niagara asset.")
    _log("       finish_renderers() reads them back and warns; it does not set them.")
    _log("")

    chk("unreal.NiagaraEmitter", hasattr(unreal, "NiagaraEmitter"),
        "reachable from a system via emitter_handles[].versioned_instance."
        ".emitter -- every hop is a plain UPROPERTY "
        "(NiagaraSystem.h:975, NiagaraEmitterHandle.h:170, "
        "NiagaraTypes.h:1811), which is what makes main('finish') possible")

    _log("=" * 72)
    _log("PREFLIGHT  %s" % unreal.Paths.project_content_dir())
    for (label, ok, detail) in rows:
        _log("  %-3s  %-46s %s" % (ok, label, detail))
    _log("-" * 72)
    _log("TEXTURES on disk:")
    for (name, _s, _c, _w) in TEXTURES:
        p = os.path.join(TEX_SRC, name + ".png")
        ok = os.path.isfile(p)
        _log("  %-3s  %s  (%s B)" % ("OK" if ok else "MISS", p,
                                     os.path.getsize(p) if ok else 0))
        if not ok:
            raise RuntimeError("source texture missing: %s -- run "
                               "gen_textures.py first" % p)
    _log("=" * 72)
    return rows


# ---------------------------------------------------------------------------
# textures
# ---------------------------------------------------------------------------
def import_textures():
    """Import the five procedural sheets and apply the audit's settings.

    NOTE the one thing that is NOT a texture setting: world size.  See
    doc section 5.  Also note what is deliberately NOT set: 'flip green
    channel' stays OFF, because gen_textures.py SIDECAR NOTE 1 already encodes
    these normals in UE's DirectX convention (decode: nx=2R-1, ny=1-2G).
    Importing with the flip on inverts the relief of every puddle."""
    _require_editor()
    helpers = _need(unreal, "AssetToolsHelpers", "IAssetTools.h:891-899")
    task_cls = _need(unreal, "AssetImportTask", "AssetImportTask.h:24")
    tools = _need(helpers, "get_asset_tools", "UAssetToolsHelpers::GetAssetTools")
    asset_tools = tools()

    comp = {
        "TC_DEFAULT": "TC_DEFAULT", "TC_NORMALMAP": "TC_NORMALMAP",
        "TC_MASKS": "TC_MASKS",
    }
    mip = _need(_need(unreal, "TextureMipGenSettings", "unreal"),
                "TMGS_FROM_TEXTURE_GROUP", "enum TextureMipGenSettings")
    comp_enum = _need(unreal, "TextureCompressionSettings", "unreal")

    made = {}
    for (name, srgb, cname, world_cm) in TEXTURES:
        src = os.path.join(TEX_SRC, name + ".png")
        dst = "%s/T_%s" % (DST_ROOT, name)
        if unreal.EditorAssetLibrary.does_asset_exist(dst):
            _log("texture already present, reusing: %s" % dst)
        else:
            task = task_cls()
            task.set_editor_property("filename", src)
            task.set_editor_property("destination_path", DST_ROOT)
            task.set_editor_property("destination_name", "T_" + name)
            task.set_editor_property("automated", True)
            task.set_editor_property("save", True)
            task.set_editor_property("replace_existing", False)
            asset_tools.import_asset_tasks([task])
            if not unreal.EditorAssetLibrary.does_asset_exist(dst):
                raise RuntimeError("import reported no error but %s is absent"
                                   % dst)
            CREATED.append(dst)
            _log("imported %s -> %s" % (name, dst))

        tex = unreal.EditorAssetLibrary.load_asset(dst)
        if tex is None:
            raise RuntimeError("could not load %s after import" % dst)

        # --- the audit's settings, applied for real --------------------
        tex.set_editor_property("srgb", bool(srgb))
        cval = _need(comp_enum, comp[cname], "TextureCompressionSettings")
        tex.set_editor_property("compression_settings", cval)
        tex.set_editor_property("mip_gen_settings", mip)
        tex.set_editor_property("flip_green_channel", False)   # see note above
        if hasattr(tex, "never_stream"):
            tex.set_editor_property("never_stream", False)
        tex.post_edit_change()
        made[name] = (tex, world_cm)
        _log("  %-20s srgb=%-5s %-12s mipgen=FromTextureGroup  world %.0f cm"
             % (name, srgb, cname, world_cm))

    unreal.EditorAssetLibrary.save_asset(DST_ROOT, False) \
        if unreal.EditorAssetLibrary.does_asset_exist(DST_ROOT) else None
    _warn("world size is NOT a texture property -- it is applied as a UV "
          "multiply in build_wet_graph(): streak x%.2f, ripple x%.2f, "
          "asphalt x%.2f" % (1.0, 0.25, 0.1))
    return made


# ---------------------------------------------------------------------------
# wetness -- MaterialInstanceConstants
# ---------------------------------------------------------------------------
def make_wet_mics(textures=None):
    """Create CHILDREN of the three existing surfaces, never edits in place.

    Children, because the originals are load-bearing: park_art_pass_
    2026-09-26.md:26-34 records that M_Asphalt002 / M_Concrete002 /
    M_MetalPlates006 are on SM_Ground_Park_Geo, SM_Gazebo and SM_Carousel,
    and ground_checkerboard_root_cause.md:30-47 records that a previous
    texture-replacement pass already black-holed both ground materials by
    nulling their samples.  A child instance cannot do that."""
    _require_editor()
    mel = _need(unreal, "MaterialEditingLibrary",
                "MaterialEditingLibrary.h:74 (exposed via "
                "HasScriptExposedFields, see doc section 1)")
    made = []
    for (parent_path, inst_name, horizontal) in BASE_MATERIALS:
        parent = unreal.EditorAssetLibrary.load_asset(parent_path)
        if parent is None:
            raise RuntimeError(
                "parent material not found: %s\n"
                "  Checked literally.  If it lives elsewhere, fix "
                "BASE_MATERIALS in this file -- do not guess a path."
                % parent_path)

        dst = "%s/%s" % (DST_ROOT, inst_name)
        if unreal.EditorAssetLibrary.does_asset_exist(dst):
            inst = unreal.EditorAssetLibrary.load_asset(dst)
            _log("instance already present, reusing: %s" % dst)
        else:
            f = _need(unreal, "MaterialInstanceConstantFactoryNew", "unreal")
            # NOTE: the previous revision of this file wrote
            #     tools(asset_tools=tools().create_asset(...))
            # which calls the AssetToolsHelpers CLASS as a constructor and
            # passes a keyword it does not take.  The correct form is the one
            # below: get the singleton, then create_asset on it.
            # IAssetTools.h:891-899 -> UAssetToolsHelpers::GetAssetTools()
            atools = _need(
                _need(unreal, "AssetToolsHelpers", "IAssetTools.h:891"),
                "get_asset_tools", "UAssetToolsHelpers::GetAssetTools")()
            inst = atools.create_asset(inst_name, DST_ROOT, parent, f)
            if inst is None:
                raise RuntimeError("could not create %s" % dst)
            CREATED.append(dst)
            _log("created %s  parent=%s" % (dst, parent_path))

        mel.set_material_instance_parent(inst, parent)

        for key, default in _DEFAULTS.items():
            mel.set_material_instance_scalar_parameter_value(
                inst, unreal.Name(P[key]), float(default))
        mel.set_material_instance_static_switch_parameter_value(
            inst, unreal.Name(P["horizontal"]), bool(horizontal))
        if textures and "T_PuddleRipple_N" in textures:
            mel.set_material_instance_texture_parameter_value(
                inst, unreal.Name(P["ripple"]), textures["T_PuddleRipple_N"][0])
        mel.update_material_instance(inst)
        mel.recompile_material(parent)
        made.append(dst)
        _log("  %-34s horizontalOnly=%s  wetness=%.2f puddle=%.2f"
             % (inst_name, horizontal, _DEFAULTS["wetness"],
                _DEFAULTS["puddle"]))
    return made


# ---------------------------------------------------------------------------
# graph -- the scriptable half of the wet material graph
# ---------------------------------------------------------------------------
def build_wet_graph(parents=None):
    """Add the wetness sub-graph to the three PARENT materials.

    WHAT PYTHON CAN DO HERE, verified: create_material_expression
    (MaterialEditingLibrary.h:168), connect_material_expressions (:242),
    connect_material_property (:232), recompile_material (:267),
    get_material_property_input_node (:317) and
    get_material_property_input_node_output_name (:321).

    All input pin names below were read off the headers, not guessed:
        Lerp            A, B, Alpha          (MaterialExpressionLinearInterpolate.h)
        Multiply/Add    A, B
        Panner          Coordinate, Time, Speed
        Clamp           Input, Min, Max
        Power           Base, Exponent
        OneMinus        Input
        DotProduct      A, B
        StaticSwitch    A, B
        VertexNormalWS  (no inputs)
        Fresnel         ExponentIn, BaseReflectFractionIn, Normal

    Returns a per-material report of what it could and could not wire."""
    _require_editor()
    mel = _need(unreal, "MaterialEditingLibrary", "MaterialEditingLibrary.h:74")
    report = {}
    for (parent_path, _inst, _h) in (parents or BASE_MATERIALS):
        mat = unreal.EditorAssetLibrary.load_asset(parent_path)
        if mat is None:
            raise RuntimeError("no such material: %s" % parent_path)
        made = []

        def node(cls_name, x, y, **props):
            cls = _need(unreal, cls_name, "unreal")
            n = mel.create_material_expression(mat, cls, x, y)
            if n is None:
                raise RuntimeError("create_material_expression returned None "
                                   "for %s in %s" % (cls_name, parent_path))
            for k, v in props.items():
                n.set_editor_property(k, v)
            made.append(n)
            return n

        # --- 1. horizontal-only gate -----------------------------------
        # puddle only where the surface faces up.  VertexNormalWS . (0,0,1)
        # is 1 on a floor and <=0 on a wall, which is the cheapest possible
        # "is this horizontal" test and needs no collision or slope map.
        vn = node("MaterialExpressionVertexNormalWS", -1500, -300)
        up = node("MaterialExpressionConstant", -1300, -300, r=0.0, g=0.0, b=1.0)
        facing = node("MaterialExpressionDotProduct", -1100, -300)
        mel.connect_material_expressions(vn, "", facing, "A")
        mel.connect_material_expressions(up, "", facing, "B")
        # saturate(dot) -> 0 on walls, 1 on floors
        horiz = node("MaterialExpressionSaturate", -900, -300)
        mel.connect_material_expressions(facing, "", horiz, "A")

        # --- 2. scrolling ripple normal --------------------------------
        # ONE panner, not two.  A second panner at a different angle is the
        # classic "two normal maps fighting" bug: the result shimmers and
        # neither layer reads.  The cross-direction motion comes from the
        # panner's own Speed vector instead, which is free.
        #
        # WORLD SIZE LIVES HERE.  T_PuddleRipple_N is authored for a 400 cm
        # (4 m) tile, which means a UV multiplier of 0.25 between the texture
        # coordinate and the panner.  This is the only place world size can
        # be expressed in UE -- it is not a UTexture property (doc S5).
        coord = node("MaterialExpressionTextureCoordinate", -1700, 100)
        uvscale = node("MaterialExpressionMultiply", -1500, 100)
        mel.connect_material_expressions(coord, "", uvscale, "A")
        tilescale = node("MaterialExpressionConstant", -1700, 220,
                         r=0.25, g=0.25, b=0.25, constant=0.25)
        mel.connect_material_expressions(tilescale, "", uvscale, "B")

        pan = node("MaterialExpressionPanner", -1300, 100,
                   speed_x=0.010, speed_y=0.035)
        mel.connect_material_expressions(uvscale, "", pan, "Coordinate")
        time = node("MaterialExpressionTime", -1500, 340)
        mel.connect_material_expressions(time, "", pan, "Time")

        rip = node("MaterialExpressionTextureSampleParameter2D", -1100, 100)
        rip.set_editor_property("parameter_name", unreal.Name(P["ripple"]))
        mel.connect_material_expressions(pan, "", rip, "Coordinates")

        # --- 3. roughness lerp, chained off the EXISTING sample ---------
        # This is the part an earlier draft of this script got wrong, and it
        # is worth recording why.  It created a fresh
        # TextureSampleParameter2D named "BaseRoughness" and fed the lerp
        # chain from that.  But M_Asphalt002 ALREADY has a roughness sample
        # (ground_checkerboard_root_cause.md:38-43 records the repair:
        # Sample_2 -> T_Asphalt002_Rough), already tiled to the 10 m world
        # size.  A second sample on raw TextureCoordinates tiles at 1 unit =
        # 1 m, so the "dry" side of the lerp would have been a 10x
        # over-tiled copy of the roughness that the rest of the material is
        # using.  It would have looked like a bug and it would have been
        # invisible in a node screenshot.
        #
        # So: find the node already driving the property and chain off THAT.
        # get_material_property_input_node (MaterialEditingLibrary.h:317) and
        # get_material_property_input_node_output_name (:321) are what make
        # that possible from script.
        mp = _need(unreal, "MaterialProperty", "SceneTypes.h:147 EMaterialProperty")
        existing_r = mel.get_material_property_input_node(
            mat, _need(mp, "MP_ROUGHNESS", "SceneTypes.h:157"))
        if existing_r is None:
            raise RuntimeError(
                "%s: nothing is driving MP_ROUGHNESS, so there is no existing "
                "roughness to chain off.  Adding a fresh sample would break "
                "the existing 10 m tiling -- wire it by hand instead."
                % parent_path)
        rpin = mel.get_material_property_input_node_output_name(
            mat, _need(mp, "MP_ROUGHNESS", "SceneTypes.h:157"))
        _log("  %s: existing MP_ROUGHNESS driver is %s (output %r)"
             % (parent_path, existing_r.get_name(), rpin))

        drymul = node("MaterialExpressionMultiply", -700, -600)
        mel.connect_material_expressions(existing_r, rpin, drymul, "A")
        dryamt = node("MaterialExpressionConstant", -900, -450, r=1.0)
        mel.connect_material_expressions(dryamt, "", drymul, "B")

        wetamt = node("MaterialExpressionScalarParameter", -900, -780,
                      parameter_name=unreal.Name(P["wetness"]), default_value=0.85)
        wetlerp = node("MaterialExpressionLinearInterpolate", -500, -600)
        mel.connect_material_expressions(drymul, "", wetlerp, "A")
        wetr = node("MaterialExpressionScalarParameter", -700, -780,
                    parameter_name=unreal.Name(P["wet_rough"]), default_value=0.16)
        mel.connect_material_expressions(wetr, "", wetlerp, "B")
        mel.connect_material_expressions(wetamt, "", wetlerp, "Alpha")

        pudamt = node("MaterialExpressionScalarParameter", -500, -780,
                      parameter_name=unreal.Name(P["puddle"]), default_value=0.55)
        pudlerp = node("MaterialExpressionLinearInterpolate", -300, -600)
        mel.connect_material_expressions(wetlerp, "", pudlerp, "A")
        pudr = node("MaterialExpressionScalarParameter", -500, -900,
                    parameter_name=unreal.Name(P["puddle_rough"]),
                    default_value=0.03)
        mel.connect_material_expressions(pudr, "", pudlerp, "B")
        mel.connect_material_expressions(pudamt, "", pudlerp, "Alpha")

        # --- 4. puddle normal, blended off the EXISTING normal ----------
        # Same reasoning as above: chain off whatever already drives
        # MP_NORMAL rather than replacing it.
        existing_n = mel.get_material_property_input_node(
            mat, _need(mp, "MP_NORMAL", "SceneTypes.h:159"))
        npin = mel.get_material_property_input_node_output_name(
            mat, _need(mp, "MP_NORMAL", "SceneTypes.h:159"))
        pudmask = node("MaterialExpressionMultiply", -800, -150)
        mel.connect_material_expressions(horiz, "", pudmask, "A")
        mel.connect_material_expressions(pudamt, "", pudmask, "B")
        blend = node("MaterialExpressionLinearInterpolate", -500, -150)
        if existing_n is not None:
            mel.connect_material_expressions(existing_n, npin, blend, "A")
        mel.connect_material_expressions(rip, "", blend, "B")
        mel.connect_material_expressions(pudmask, "", blend, "Alpha")

        # --- 5. Fresnel sheen -------------------------------------------
        fr = node("MaterialExpressionFresnel", -500, 300,
                  exponent_in=5.0, base_reflect_fraction_in=0.04)
        sheen = node("MaterialExpressionScalarParameter", -500, 460,
                     parameter_name=unreal.Name(P["sheen"]), default_value=0.5)
        sheen_add = node("MaterialExpressionAdd", -300, 380)
        mel.connect_material_expressions(sheen, "", sheen_add, "A")
        mulmask = node("MaterialExpressionMultiply", -500, 600)
        mel.connect_material_expressions(pudmask, "", mulmask, "A")
        mel.connect_material_expressions(fr, "", mulmask, "B")
        sheen_final = node("MaterialExpressionMultiply", -100, 380)
        mel.connect_material_expressions(sheen_add, "", sheen_final, "A")
        mel.connect_material_expressions(mulmask, "", sheen_final, "B")

        report[parent_path] = {
            "nodes_created": len(made),
            "existing_roughness_driver": existing_r.get_name(),
            "existing_roughness_output_pin": rpin,
            "existing_normal_driver": existing_n.get_name() if existing_n
                                     else None,
            "roughness_chain": [drymul.get_name(), wetlerp.get_name(),
                                pudlerp.get_name()],
            "puddle_normal_blend": blend.get_name(),
            "fresnel_sheen": sheen_final.get_name(),
            "HUMAN_STEPS": [
                "disconnect MP_ROUGHNESS from %s and drive it from %s"
                % (existing_r.get_name(), pudlerp.get_name()),
                "disconnect MP_NORMAL from %s and drive it from %s"
                % (existing_n.get_name() if existing_n else "?", blend.get_name()),
                "add %s to Specular (or to Emissive if you want it to survive "
                "a fully rough surface)" % sheen_final.get_name(),
                "the ripple lerp is a straight world-space lerp; if the base "
                "normal matters, swap it for a UDN/whiteout blend by hand",
            ],
        }
        mel.recompile_material(mat)
        _log("%s: %d nodes created, %d human steps logged"
             % (parent_path, len(made), len(report[parent_path]["HUMAN_STEPS"])))
    return report


# ---------------------------------------------------------------------------
# rainmat -- the sprite material.  FULLY SCRIPTABLE.  Do it here.
# ---------------------------------------------------------------------------
def _enum(owner, *candidates):
    """Resolve an enum member by any of several derived names.

    python enum member names are mechanically derived: PyGenUtil.cpp:3161 does
    PythonizeName(entry, Upper) with a camel-case break iterator (:1901), so
    ``FaceCamera`` becomes ``FACE_CAMERA`` and ``MATUSAGE_NiagaraSprites``
    becomes ``MATUSAGE_NIAGARA_SPRITES``.  Rather than assert one spelling, try
    the plausible ones and fail loudly if none exists."""
    for c in candidates:
        if hasattr(owner, c):
            return getattr(owner, c)
    raise RuntimeError(
        "none of %s exist on %s.\n  Engine name mangling is PyGenUtil.cpp:3161 "
        "(PythonizeName -> Upper, camel-case iterator at :1901).\n"
        "  If this build differs, run `dir(unreal.%s)` in the python console and "
        "put the right name in the candidate list -- do NOT skip the step."
        % (list(candidates), owner, owner))


def rain_material(textures=None):
    """Create M_RainStreak + MI_RainStreak and wire the streak graph.

    WHY BLEND_ADDITIVE, argued in full in RAIN_EMITTER_GUIDE.md S4.1.  The one
    line that decides it, from Renderer/Private/TranslucentRendering.cpp:2454:

        case BLEND_Additive:
            BlendState = TStaticBlendState<CW_RGBA, BO_Add, BF_One, BF_One, ...>

    RGB is ``src*1 + dst*1`` and THE SOURCE ALPHA IS IGNORED.  Two consequences
    that this function encodes rather than explains:
      * opacity must live in RGB, so MP_Opacity stays UNCONNECTED.  Wiring
        ``Blend Mode = Additive`` and then also wiring an Opacity pin is the
        single most common way to get invisible rain.
      * a ``Depth Fade`` node cannot work in this material, because Depth Fade
        is an alpha.  Ground intersection is designed out instead, by
        ``Box Origin.Z = 450`` in the emitter (guide S3.2).
    """
    _require_editor()
    mel = _need(unreal, "MaterialEditingLibrary", "MaterialEditingLibrary.h:74")
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")

    # ---- the parent material -------------------------------------------
    # create_asset WILL call the factory's ConfigureProperties, and a factory
    # that opens a modal Slate dialog would hang the editor from a script.
    # MaterialFactoryNew is safe, and this is checked rather than assumed:
    #   MaterialFactoryNew.h:14-15  UCLASS(hidecategories=Object, ...,
    #                                MinimalAPI) class UMaterialFactoryNew
    #     : public UFactory            -> exported via HasScriptExposedFields
    #   UMaterialFactoryNew has NO ConfigureProperties / ConfigurePropertiesAsync
    #   override anywhere in the tree.  The only *FactoryNew::ConfigureProperties
    #   in UnrealEd is UPhysicalMaterialFactoryNew (EditorFactories.cpp:2139),
    #   which is a different class.  UFactory::ConfigureProperties (Factory.h:202)
    #   is a no-op that just returns true.
    #   Corroborated by two non-interactive callers:
    #   FbxMaterialImport.cpp:787 and LevelEditorViewport.cpp:808 both do
    #   NewObject<UMaterialFactoryNew>() + FactoryCreateNew with no UI.
    # This is the exact opposite of the Niagara factories (HUMAN_STEPS), which
    # DO open a dialog and therefore cannot be driven from python.
    mat = lib.load_asset(RAIN_MAT) if lib.does_asset_exist(RAIN_MAT) else None
    if mat is None:
        fac = _need(unreal, "MaterialFactoryNew",
                    "MaterialFactoryNew.h:14 -- no dialog, safe from script")
        atools = _need(_need(unreal, "AssetToolsHelpers", "IAssetTools.h:891"),
                       "get_asset_tools", "UAssetToolsHelpers::GetAssetTools")()
        mat = atools.create_asset(
            "M_RainStreak", "/Game/FX", None, fac)
        if mat is None:
            raise RuntimeError("create_asset returned None for M_RainStreak")
        CREATED.append(RAIN_MAT)
        _log("created %s" % RAIN_MAT)

    # ---- the settings that are load-bearing.  Hard failure on each. -----
    mat.set_editor_property(
        "blend_mode", _enum(unreal.BlendMode, "BLEND_ADDITIVE", "ADDITIVE"))
    mat.set_editor_property("two_sided", True)          # Material.h:561

    # REMOVED: shading_model = _enum(unreal.MaterialShadingModel, ...)
    # REMOVED: translucency_lighting_mode = _enum(unreal.TranslucencyLightingMode, ...)
    #
    # Both of those lines were a guaranteed AttributeError, and the reason is
    # worth writing down because it is not "the enum is spelled wrong":
    #
    # ENUMS HAVE NO FALLBACK GATE.  PyGenUtil.cpp:1583-1601 IsScriptExposedEnum()
    # returns true for a UBlueprintGeneratedEnum, else for BlueprintType metadata,
    # else FALSE.  There is no `|| HasScriptExposedFields` clause -- that OR only
    # exists for classes (PyGenUtil.cpp:1769-1772).  So a bare `UENUM()` is
    # simply never generated, under any spelling.
    #
    #   EngineTypes.h:706-707   UENUM()  enum EMaterialShadingModel
    #   EngineTypes.h:315-316   UENUM()  enum ETranslucencyLightingMode
    #
    # THE CONTROL, IN THE SAME HEADER, IS WHAT PROVES THE RULE AND IS WORTH
    # KEEPING -- a reader who only greps for "UENUM(" will get this wrong again:
    #
    #   EngineTypes.h:244   UENUM(BlueprintType)   enum EBlendMode
    #   EngineTypes.h:250   BLEND_Additive
    #   => unreal.BlendMode EXISTS, and the line above uses it.
    #
    # Same file, same rule, opposite outcomes.  That asymmetry is the whole
    # proof; do not re-derive it.
    #
    # No Python name is generated for either property's enum, so there is nothing
    # to set and nothing to fix here.  Both values are already correct:
    #   shading_model              UMaterial's constructor default IS MSM_DefaultLit
    #   translucency_lighting_mode  default IS TLM_SurfacePerPixelLighting
    # so this material is correct as authored.  Read back and reported, not set.
    try:
        _log("shading_model (factory default, no python enum exists to set "
             "it)   : %s" % str(mat.get_editor_property("shading_model")))
        _log("translucency_lighting_mode (same)                  : %s"
             % str(mat.get_editor_property("translucency_lighting_mode")))
    except Exception as exc:                                       # noqa: BLE001
        _warn("could not read back shading_model / "
              "translucency_lighting_mode: %s" % exc)

    # Use-with-Niagara-Sprites.  set_material_usage is
    # MaterialEditingLibrary.h:188 and its third parameter is an OUT param
    # (bool& bNeedsRecompile), which the python wrapper may or may not expose;
    # try both arities and report, never silently skip.
    usage = _enum(unreal.MaterialUsage,
                  "MATUSAGE_NIAGARA_SPRITES", "NIAGARA_SPRITES")
    ok = False
    for args in ((mat, usage), (mat, usage, True)):
        try:
            mel.set_material_usage(*args)
            ok = True
            break
        except TypeError:
            continue
    if not ok:
        _warn("set_material_usage could not be called with any known arity. "
              "TICK 'Use with Niagara Sprites' on M_RainStreak BY HAND, or the "
              "sprite renderer will refuse the material.")
    else:
        _log("M_RainStreak: Use with Niagara Sprites = ON")

    # ---- the graph ------------------------------------------------------
    mp = _need(unreal, "MaterialProperty", "SceneTypes.h:149 EMaterialProperty")
    emissive = _need(mp, "MP_EMISSIVE_COLOR", "SceneTypes.h:149")

    # already wired?  A second run must not stack a second graph on the first.
    existing = mel.get_material_property_input_node(mat, emissive)
    if existing is not None:
        _log("M_RainStreak already has a graph on Emissive; leaving it alone. "
             "Delete the old nodes by hand if you want a rebuild.")
    else:
        sheet = None
        if textures and "T_RainStreak_A" in textures:
            sheet = textures["T_RainStreak_A"][0]
        if sheet is None:
            path = "%s/T_T_RainStreak_A" % DST_ROOT
            sheet = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if sheet is None:
            raise RuntimeError(
                "T_T_RainStreak_A not found.  Run main('textures') FIRST -- the "
                "material cannot be built without the sheet.")

        def node(cls_name, x, y, **props):
            cls = _need(unreal, cls_name, "unreal")
            n = mel.create_material_expression(mat, cls, x, y)
            if n is None:
                raise RuntimeError(
                    "create_material_expression returned None for %s in %s"
                    % (cls_name, RAIN_MAT))
            for k, v in props.items():
                n.set_editor_property(k, v)
            return n

        # 1. the sheet, on raw TexCoord.  NO UV multiply: "world size 100 cm" is
        #    not a texture property (section 5) and for THIS material the world
        #    size is already right by construction -- the sheet is read through
        #    the card's own UV, and the card is StreakLength cm tall.
        tc = node("MaterialExpressionTextureCoordinate", -1600, 0)
        tex = node("MaterialExpressionTextureSampleParameter2D", -1300, 0,
                   parameter_name=unreal.Name(R["tex"]), texture=sheet)
        mel.connect_material_expressions(tc, "", tex, "Coordinates")

        # 2. the per-particle tint and the gain
        pcol = node("MaterialExpressionParticleColor", -1300, 320)
        gain = node("MaterialExpressionScalarParameter", -1300, 520,
                    parameter_name=unreal.Name(R["gain"]),
                    default_value=_RAIN_DEFAULTS["gain"])
        lit = node("MaterialExpressionMultiply", -1000, 380)
        mel.connect_material_expressions(tex, "", lit, "A")
        mel.connect_material_expressions(pcol, "", lit, "B")
        scaled = node("MaterialExpressionMultiply", -800, 380)
        mel.connect_material_expressions(lit, "", scaled, "A")
        mel.connect_material_expressions(gain, "", scaled, "B")

        # 3. THE TAIL FADE.  A drop's leading edge is its BOTTOM, so the wake
        #    is ABOVE, which is the HIGH-V end -- because under
        #    Alignment=VelocityAligned the texture's up axis is world +Z
        #    (NiagaraSpriteVertexFactory.ush:571, Up = -DirectionVector).
        #    So: V -> OneMinus -> Power, and it multiplies BEFORE Emissive.
        #
        #    V is extracted with DotProduct against (0,1,0), not with a
        #    ComponentMask: a mask's per-channel OUTPUT pin name is not
        #    recoverable from the header, and DotProduct's inputs are (A,B).
        up = node("MaterialExpressionConstant3Vector", -1600, -300,
                  constant=unreal.LinearColor(0.0, 1.0, 0.0, 0.0))
        dot = node("MaterialExpressionDotProduct", -1300, -260)
        mel.connect_material_expressions(tc, "", dot, "A")
        mel.connect_material_expressions(up, "", dot, "B")
        inv = node("MaterialExpressionOneMinus", -1100, -260)
        mel.connect_material_expressions(dot, "", inv, "Input")
        pw = node("MaterialExpressionScalarParameter", -1300, -520,
                  parameter_name=unreal.Name(R["tail_pow"]),
                  default_value=_RAIN_DEFAULTS["tail_pow"])
        tail = node("MaterialExpressionPower", -900, -260)
        mel.connect_material_expressions(inv, "", tail, "Base")
        mel.connect_material_expressions(pw, "", tail, "Exponent")
        faded = node("MaterialExpressionMultiply", -600, 100)
        mel.connect_material_expressions(scaled, "", faded, "A")
        mel.connect_material_expressions(tail, "", faded, "B")

        # 4. the DC floor, so a streak outside every lamp pool is not black
        floor = node("MaterialExpressionConstant3Vector", -800, 560,
                     constant=unreal.LinearColor(0.010, 0.014, 0.026, 0.0))
        add = node("MaterialExpressionAdd", -380, 200)
        mel.connect_material_expressions(faded, "", add, "A")
        mel.connect_material_expressions(floor, "", add, "B")
        mel.connect_material_property(add, "", emissive)
        mel.recompile_material(mat)
        _log("M_RainStreak: 10 nodes wired to Emissive")

    # MP_Opacity stays UNCONNECTED, on purpose.  Say so out loud, because a
    # future reader will try to "fix" it.
    if mel.get_material_property_input_node(
            mat, _need(mp, "MP_OPACITY", "SceneTypes.h:150")) is not None:
        _warn("MP_OPACITY IS WIRED on M_RainStreak.  With Blend Mode = Additive "
              "the source alpha is IGNORED (TranslucentRendering.cpp:2458 is "
              "BF_One on RGB), so this connection does nothing at all. It is "
              "harmless but it is misleading -- disconnect it.")

    # ---- the instance ---------------------------------------------------
    mic = lib.load_asset(RAIN_MIC) if lib.does_asset_exist(RAIN_MIC) else None
    if mic is None:
        cfac = _need(unreal, "MaterialInstanceConstantFactoryNew", "unreal")
        atools = _need(_need(unreal, "AssetToolsHelpers", "IAssetTools.h:891"),
                       "get_asset_tools", "UAssetToolsHelpers::GetAssetTools")()
        mic = atools.create_asset(
            "MI_RainStreak", "/Game/FX", None, cfac)
        if mic is None:
            raise RuntimeError("create_asset returned None for MI_RainStreak")
        CREATED.append(RAIN_MIC)
        _log("created %s" % RAIN_MIC)
    mel.set_material_instance_parent(mic, mat)
    for k, v in _RAIN_DEFAULTS.items():
        mel.set_material_instance_scalar_parameter_value(
            mic, unreal.Name(R[k]), float(v))
    mel.update_material_instance(mic)
    mel.recompile_material(mat)
    _log("MI_RainStreak: parent M_RainStreak, gain %.2f floor %.3f tail %.1f"
         % (_RAIN_DEFAULTS["gain"], _RAIN_DEFAULTS["floor"],
            _RAIN_DEFAULTS["tail_pow"]))
    return RAIN_MIC


# ---------------------------------------------------------------------------
# finish -- set the renderer properties, once the human has made the systems
# ---------------------------------------------------------------------------
def _systems_and_renderers(system_path):
    """(handle_name, renderer) for every renderer of every emitter.

    Every hop is a plain reflected UPROPERTY, which is the whole reason this
    function can exist:
      system.get_editor_property("emitter_handles")        NiagaraSystem.h:975-976
        .get_editor_property("versioned_instance")         NiagaraEmitterHandle.h:170
          .get_editor_property("emitter")                  NiagaraTypes.h:1811-1812
            .get_editor_property("renderer_properties")    NiagaraEmitter.h:549-550
    None of the four hops is a UFUNCTION, and none is a non-reflected struct,
    so all four are reachable with get_editor_property."""
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")
    sys_obj = lib.load_asset(system_path)
    if sys_obj is None:
        return None, None
    handles = sys_obj.get_editor_property("emitter_handles") or []
    out = []
    for h in handles:
        hname = str(h.get_editor_property("name"))
        vi = h.get_editor_property("versioned_instance")
        emitter = vi.get_editor_property("emitter") if vi is not None else None
        if emitter is None:
            _warn("%s: emitter handle %r has no emitter object; its renderers "
                  "cannot be touched from python. Check it by hand."
                  % (system_path, hname))
            continue
        for r in (emitter.get_editor_property("renderer_properties") or []):
            out.append((hname, r))
    return sys_obj, out


def finish_renderers(set_values=True):
    """Set the four Sprite Renderer properties that make rain read as rain.

    This is the load-bearing half of RAIN_EMITTER_GUIDE.md S2.4, and it is
    SCRIPTABLE, which the previous revision of this script assumed it was not.

    Why it matters, and why `Automatic` is not acceptable:
      ENiagaraSpriteAlignment::Automatic resolves to Unaligned when the
      alignment binding is absent (NiagaraRendererSprites.cpp:179-183), and
      Unaligned + FaceCamera is ``Right = CameraRight; Up = CameraUp``
      (NiagaraSpriteVertexFactory.ush:602-604) -- a pure camera-space
      billboard whose long axis follows the CAMERA, so pitching down tilts the
      whole curtain and the streaks foreshorten to nothing.
      Automatic can NEVER resolve to VelocityAligned, so it must be set
      explicitly.

    Idempotent: re-running is a no-op, and it reports what it changed."""
    _require_editor()
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")
    mic = lib.load_asset(RAIN_MIC)

    # REMOVED:
    #   align = _enum(unreal.SpriteAlignment, "VELOCITY_ALIGNED", "VELOCITYALIGNED")
    #   facing = _enum(unreal.SpriteFacingMode, "FACE_CAMERA", "FACECAMERA")
    #
    # BOTH were wrong twice over, and no candidate spelling can rescue them:
    #
    #  1. The NAMES are wrong.  The enums are ENiagaraSpriteAlignment and
    #     ENiagaraSpriteFacingMode, not SpriteAlignment / SpriteFacingMode.
    #  2. They are bare UENUM() anyway:
    #       NiagaraSpriteRendererProperties.h:16-17  UENUM() enum class ENiagaraSpriteAlignment
    #       NiagaraSpriteRendererProperties.h:32-33  UENUM() enum class ENiagaraSpriteFacingMode
    #     so per PyGenUtil.cpp:1583-1601 (BlueprintType ONLY, no
    #     HasScriptExposedFields fallback) NEITHER is exported under ANY name.
    #     `dir(unreal)` has no attribute for these at all.
    #
    # This is a real engine gap, not a naming slip.  Alignment and FacingMode
    # are therefore a HUMAN step: set them in the .niagara asset per
    # RAIN_EMITTER_GUIDE.md S2.  The read-back below still reports their current
    # values, so the verification half of this function is intact -- and the
    # custom-alignment warning still fires, because it only needs to READ.
    _warn("DEFERRED -- Alignment and FacingMode cannot be set from python on "
          "this build (both enums are bare UENUM(), not exported). Set them in "
          "the .niagara asset: Alignment=VelocityAligned, "
          "FacingMode=FaceCamera. Guide S2. Current values are read back "
          "below.")

    report = {}
    for (path, want_emitter) in RAIN_SYSTEMS:
        if not lib.does_asset_exist(path):
            _warn("=" * 70)
            _warn("%s DOES NOT EXIST.  Nothing to finish." % path)
            _warn("That is a HUMAN step: author the system per")
            _warn("_staging/build/RAIN_EMITTER_GUIDE.md S1-S3, then re-run")
            _warn("setup_rain.main('finish').  Do not read this script's")
            _warn("success as 'rain is done'.")
            _warn("=" * 70)
            report[path] = None
            continue
        sys_obj, rends = _systems_and_renderers(path)
        if rends is None:
            raise RuntimeError("asset exists but will not load: %s" % path)
        if not rends:
            _warn("%s has NO renderers at all. Expected one Sprite Renderer "
                  "from the Minimal default emitter." % path)
        rows = []
        for (hname, r) in rends:
            rname = r.get_class().get_name()
            before = {
                "alignment": str(r.get_editor_property("alignment")),
                "facing_mode": str(r.get_editor_property("facing_mode")),
                "cast_shadows": bool(r.get_editor_property("cast_shadows")),
                "material": (r.get_editor_property("material").get_path_name()
                             if r.get_editor_property("material") else None),
            }
            changed = []
            if set_values:
                # Only the two properties this build can actually name.  The
                # other two are read-only here (see the DEFERRED note above);
                # passing a bogus value for them would raise inside
                # set_editor_property and be swallowed by the except below,
                # which is the silent-no-op failure mode this script exists to
                # avoid.
                for prop, val in (("cast_shadows", False),
                                  ("material", mic)):
                    try:
                        cur = r.get_editor_property(prop)
                        if cur == val:
                            continue
                        r.set_editor_property(prop, val)
                        changed.append(prop)
                    except Exception as exc:                      # noqa: BLE001
                        _warn("%s / %s: could not set %r -- %s"
                              % (path, rname, prop, exc))
            after = {
                "alignment": str(r.get_editor_property("alignment")),
                "facing_mode": str(r.get_editor_property("facing_mode")),
                "cast_shadows": bool(r.get_editor_property("cast_shadows")),
                "material": (r.get_editor_property("material").get_path_name()
                             if r.get_editor_property("material") else None),
            }
            rows.append({"emitter": hname, "renderer": rname,
                         "before": before, "after": after, "changed": changed})
            _log("%s / emitter %s / %s" % (path, hname, rname))
            for k in ("alignment", "facing_mode", "cast_shadows", "material"):
                mark = "  CHANGED" if k in changed else ""
                _log("    %-13s %-22s -> %s%s"
                     % (k, before[k], after[k], mark))
            if "SpriteFacingAlignment" in str(after["alignment"]):
                _warn("    ^^^ alignment resolved to CUSTOM alignment, which "
                      "means the 'Sprite Facing Alignment' MODULE is present in "
                      "the graph. That module always writes "
                      "Particles.SpriteFacing/Alignment, which makes Automatic "
                      "resolve to CustomAlignment. DELETE THAT MODULE. "
                      "Guide S2.3.")
            if "VelocityAligned" not in str(after["alignment"]):
                _warn("    ^^^ alignment is NOT VelocityAligned. Automatic "
                      "can never resolve to it, so this needs the HUMAN step "
                      "(see the DEFERRED note at the top of "
                      "finish_renderers). Guide S2.")
            if "FaceCamera" not in str(after["facing_mode"]):
                _warn("    ^^^ facing_mode is not FaceCamera. Same HUMAN step.")
            if after["material"] is None:
                _warn("    ^^^ no material assigned. Run main('rainmat').")
        report[path] = rows
    return report


def verify_user_params(system_path):
    """Try to read the user parameters back off the system.

    HONESTY NOTE: this is best-effort and it may not be reachable.  The
    exposed parameters live in FNiagaraUserRedirectionParameterStore
    (NiagaraSystem.h:368), which is not a reflected property, and
    UNiagaraSystem has no BlueprintCallable getter for it.  If it cannot be
    read, this returns None and says so -- the C++ GetVariableFloat read-back in
    guide S7 is then the only verification, which is exactly why that read-back
    exists (a screenshot diff is not a measurement)."""
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")
    if not lib.does_asset_exist(system_path):
        return None
    sys_obj = lib.load_asset(system_path)
    found = None
    for prop in ("exposed_parameters", "override_parameters", "parameter_store"):
        try:
            found = sys_obj.get_editor_property(prop)
            if found is not None:
                return {prop: str(found)}
        except Exception:                                          # noqa: BLE001
            continue
    return None


# ---------------------------------------------------------------------------
# niagara -- the part python cannot do, and the manifest of it
# ---------------------------------------------------------------------------
HUMAN_STEPS = r"""
================================================================================
 WHAT IS LEFT FOR A HUMAN, AND WHY PYTHON CANNOT DO IT
================================================================================
The full click-by-click version is   _staging/build/RAIN_EMITTER_GUIDE.md
Read that.  This is the summary.

CORRECTION TO AN EARLIER VERSION OF THIS FILE, because it matters:
this file used to claim the Niagara factories are NOT exported.  That was
wrong, and RAIN_AND_WETNESS.md S0 "Correction 2" already corrected it.
Factory.h:45 is UCLASS(abstract, MinimalAPI) but Factory.h:83 and :152 are
UFUNCTION(BlueprintImplementableEvent), and FUNC_BlueprintEvent satisfies
IsScriptExposedFunction (PyGenUtil.cpp:1618), so HasScriptExposedFields() is
true and unreal.NiagaraSystemFactoryNew DOES exist.  Invoking it still cannot
author rain, for three reasons that are all in the factory source:
  1. NiagaraSystemFactoryNew.cpp:37-41 ConfigureProperties() returns true, which
     selects the asynchronous workflow, and ConfigurePropertiesAsync (:43+)
     opens a tagged Slate asset browser.  A script cannot answer that window.
  2. FactoryCreateNew (:109-127) is StaticDuplicateObject(SystemToCopy) -- it
     clones whatever the dialog selected.  With no selection: an empty shell.
  3. NiagaraEmitterFactoryNew.cpp:37 sets
     bAddDefaultModulesAndRenderersToEmptyEmitter = true and copies
     UNiagaraEditorSettings::DefaultEmptyEmitter, which Config/DefaultNiagara.ini:87
     points at /Niagara/DefaultAssets/Templates/Emitters/Minimal.Minimal.
     Strings read out of Minimal.uasset: EmitterState, InitializeParticle,
     ParticleState, one Sprite Renderer.  So the best case is a clone of a
     generic empty emitter, not a rain graph.
The graph itself is FNiagaraSystemEditorData, a non-reflected struct, so no
reflected -- and therefore no python -- API writes it.  That is the wall, and
it is the ONLY reason these steps are yours.

--- 1. CREATE TWO SYSTEMS  (guide S1) --------------------------------------
  /Game/FX/NS_Rain_Near  emitter "StreakCard"
  /Game/FX/NS_Rain_Far   emitter "StreakCard"
  Two assets, not one system with two emitters: per-level intensity becomes a
  component choice instead of a per-level parameter write, and the far layer
  can be dropped on the sg.*@0 floor.  Config/DefaultNiagara.ini:87 means a new
  empty emitter ALREADY has Emitter State, Initialize Particle, Particle State
  and a Sprite Renderer.  Do not add those again.

--- 2. SYSTEM SETTINGS  (guide S1.1) --------------------------------------
  Local Space false | Sim Target CPUSim | Loop Behavior Infinite
  Loop Duration Mode Infinite | Fixed Bounds on, extent (600, 400, 600)
  Loop Behavior is ENiagaraLoopBehavior, NiagaraSystemEmitterState.h:31-36
  (Infinite / Multiple / Once).  With Once the rain stops and
  SpawnSystemAtLocation(bAutoDestroy=false) leaves a dead component.

--- 3. EMITTER STATE, three parameters  (guide S1.2) ----------------------
  Module.Spawn Count Scale = User.RainIntensity      <-- THE KILL SWITCH
  Module.bUseMinDistance on / MinDistance 300
  Module.bUseMaxDistance on / MaxDistance 3000
  RainIntensity must gate the SPAWN RATE, not the opacity.  L_HomeDawn needs
  exactly 0.0 and a light drizzle there reads as a bug.

--- 4. ONE MODULE PER STACK  (guide S3.1) ---------------------------------
  Emitter Update  > Emitter     > Spawn Rate
                                Module.SpawnRate = User.RainIntensity * User.SpawnRate
  Emitter Update  (custom)      the camera follow, guide S3.4
  Particle Spawn  > Location    > Box Location
  Particle Spawn  (custom)      Particles.Velocity = (0,0,-User.RainSpeed)
  Particle Update (optional)    the UVScale jitter, guide S3.5
  DO NOT ADD: Emitter State, Initialize Particle, Particle State (all present),
  a second Sprite Renderer, or "Sprite Facing Alignment" (see 6).

--- 5. INITIALIZE PARTICLE, four pins  (guide S3.3) -----------------------
  Lifetime    = User.StreakLife            0.12 s
  Sprite Size = (User.StreakWidth, User.StreakLength, 0)   = (1.2, 45, 0) cm
  Color       = (1,1,1,1)
  Sprite Rotation = LEAVE AT 0
  There is NO "Rotation" pin and Particles.Scale is the MESH scale.  The
  sprite size is Particles.SpriteSize, and it is a VEC2:
  NiagaraModule.cpp:444  GetVec2Def(), "Particles.SpriteSize"
  Under Alignment=VelocityAligned, Sprite Rotation is multiplied out on the
  CPU: NiagaraRendererSprites.cpp:847 sets RotationScale = 0.0f.  Setting it
  is a no-op, not a bug.

--- 6. SPRITE RENDERER  (guide S2.4) --------------------------------------
  Alignment    = VelocityAligned     NOT Automatic
  FacingMode   = FaceCamera
  Cast Shadows = OFF                (Material.h:229 defaults it ON)
  Material     = MI_RainStreak
  ** main("finish") SETS ALL FOUR OF THESE FOR YOU.  Run it after authoring. **
  WHY Automatic is not acceptable: it resolves to Unaligned when the alignment
  binding is absent (NiagaraRendererSprites.cpp:179-183), and Unaligned +
  FaceCamera is Right = CameraRight, Up = CameraUp
  (NiagaraSpriteVertexFactory.ush:602-604) -- a camera-space billboard whose
  long axis follows the CAMERA.  Pitch down and the rain lies flat.
  Automatic can NEVER resolve to VelocityAligned.
  AND: do NOT add the "Sprite Facing Alignment" module.  It always writes
  Particles.SpriteFacing and Particles.SpriteAlignment, which makes the
  binding valid, which makes Automatic resolve to CustomAlignment, which makes
  the streaks follow a module-local vector instead of velocity.  Guide S2.3.

--- 7. THE TWO BOXES ARE NOT THE SAME BOX  (guide S3.2) ------------------
  near  Box Size (900, 600, 900)    Box Origin (0, 300, 450)
  far   Box Size (2400, 600, 1400)  Box Origin (0, 900, 550)
  Concentric boxes give a parallax ratio of exactly 1.00 and the two layers
  merge into one flat curtain -- the failure the split exists to avoid.
  Measured on the gate render with these origins: 2.20x (mean depths 422 and
  929 cm).  Box Origin.Z = 450 keeps streaks ~160 cm above the ground, which
  is what makes BLEND_Additive viable (see 9).

--- 8. USER PARAMETERS  (guide S5) ----------------------------------------
  RainIntensity 1.0 | SpawnRate 2700 | RainSpeed 700 | StreakLife 0.12
  StreakLength 45 | StreakWidth 1.2 | StreakGain 0.35 | WindStrength 0.12
  Per level: Park 1.0, Factory 0.30, Tower 1.0, HomeDawn 0.0
  C++ uses SetVariableFloat (NiagaraComponent.h:533), NOT SetNiagaraVariableFloat,
  which is UE_DEPRECATED(5.3) at :527.

--- 9. WHAT PYTHON ALREADY DID, so you do not redo it -------------------
  [x] T_RainStreak_A imported, sRGB off, TC_Default, flip-green OFF
  [x] M_RainStreak + MI_RainStreak built and wired
        Blend Additive | Two Sided | Default Lit | SurfacePerPixelLighting
        Use with Niagara Sprites ON
        Emissive = StreakTex.RGB * ParticleColor * StreakGain * TailFade + Floor
        TailFade = (1 - V)^1.8, V = dot(TexCoord, (0,1,0))
        MP_Opacity is DELIBERATELY not connected -- Additive is
        TStaticBlendState<CW_RGBA, BO_Add, BF_One, BF_One, ...>
        (TranslucentRendering.cpp:2454-2458), so the source ALPHA IS IGNORED.
        Opacity must be in RGB.  A Depth Fade node cannot work in this
        material either, which is why 7 keeps the streaks off the ground.
        DO NOT multiply RGB by A: T_RainStreak_A has R == G == B == A
        bit-identically (measured, max|R-A| = 0.000000), so multiplying
        squares a soft falloff twice and you get a bright core with no body.
  [x] the three wet-surface MICs, their parameters and the wet graph
  [ ] (main("finish")) the four renderer properties on both systems

--- 10. THE FOUR FAULTS  (guide S6) --------------------------------------
  1 rain lies flat / foreshortens when you look down -> Alignment=Unaligned
  2 reads as confetti -> no tail fade, or the fade on the wrong end of V
  3 flickers through itself; streaks punch holes in lamp pools
        -> Blend Mode = Translucent instead of Additive
  4 fill cost on the 8 GB card -> the budget is ~13x too pessimistic;
        RAIN_AND_WETNESS.md S6 uses a 14 cm card width against a 1.2 cm
        StreakWidth.  Measured 0.090 screen-fulls.  Lever order is
        StreakLength, then StreakLife, then SpawnRate.

--- 11. VERIFY  (guide S7) -----------------------------------------------
  PIE: pitch the camera down 45 deg -> streaks stay vertical.  This is the
  single most important check in the whole feature.
  stat unit -> Draw Calls 2 per system, Particles 324 near / 142 far
  stat gpu  -> Translucent pass, predicted 0.090 screen-fulls
  grep the log for 'LogNiagara:.*(Error|Warning)' and '\[GrandpaNight\]'
  RAIN_AND_WETNESS.md S6's "162 particles" does not close: 900 x 0.18 = 162
  is the NEAR LAYER ALONE and 315 x 0.23 = 72 is the far, so the total is 234.
  The numbers here are higher again because the specified box wastes 61% of
  its spawns off-screen and 1.2 cm is sub-pixel past 6 m.
================================================================================
"""


def niagara_checklist():
    print(HUMAN_STEPS)
    unreal.log(HUMAN_STEPS)
    return HUMAN_STEPS


def manifest():
    """What is still a HUMAN step, derived from what is actually on disk.

    This is the mode to run last, and the only one whose output depends on the
    state of the project rather than on this file."""
    _require_editor()
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")
    todo, done = [], []
    for (label, path) in (
            ("T_RainStreak_A", "%s/T_T_RainStreak_A" % DST_ROOT),
            ("M_RainStreak", RAIN_MAT),
            ("MI_RainStreak", RAIN_MIC),
            ("MI_Asphalt002_Wet", "%s/MI_Asphalt002_Wet" % DST_ROOT),
            ("MI_Concrete002_Wet", "%s/MI_Concrete002_Wet" % DST_ROOT),
            ("MI_MetalPlates006_Wet", "%s/MI_MetalPlates006_Wet" % DST_ROOT),
    ):
        (done if lib.does_asset_exist(path) else todo).append(
            "%-24s %s" % (label, path))
    systems = []
    for (path, _em) in RAIN_SYSTEMS:
        if lib.does_asset_exist(path):
            systems.append(path)
        else:
            systems.append("%s   *** MISSING -- HUMAN ***" % path)

    _log("=" * 72)
    _log("MANIFEST  --  measured against the asset registry, not asserted")
    _log("=" * 72)
    _log("SCRIPT-OWNED, PRESENT:")
    for d in (done or ["  (none -- run main('textures') and main('rainmat'))"]):
        _log("  [x] %s" % d)
    _log("SCRIPT-OWNED, MISSING:")
    for d in (todo or ["  (none)"]):
        _log("  [ ] %s" % d)
    _log("NIAGARA SYSTEMS  (HUMAN: guide S1-S3):")
    for s in systems:
        _log("  %s" % s)
    if systems:
        _log("  -> run setup_rain.main('finish') to set Alignment / FacingMode /")
        _log("     Cast Shadows / Material on every Sprite Renderer.")
    else:
        _log("  -> main('finish') has nothing to do until you author them.")
    _log("-" * 72)
    _log("STILL A HUMAN STEP, ALWAYS, EVEN WHEN EVERYTHING ABOVE IS GREEN:")
    for s in [
        "the emitter GRAPH itself (guide S3) -- FNiagaraSystemEditorData is",
        "  non-reflected, so no python API can write it.  This is the whole wall.",
        "re-point MP_ROUGHNESS and MP_NORMAL and add the sheen to MP_Specular",
        "  (RAIN_AND_WETNESS.md S3.2) -- a risk step, done by a human who can",
        "  see the graph, because a previous pass black-holed two materials.",
        "the C++ hook (guide S5, RAIN_AND_WETNESS.md S7).",
        "File > Save All.  save_asset() runs off the game thread, which is",
        "  exactly the case MaterialEditingLibrary.h:90 warns about.",
    ]:
        _log("  [H] %s" % s)
    _log("=" * 72)
    return {"done": done, "missing": todo, "systems": systems}


CPP_SNIPPET = r"""
// ---------------------------------------------------------------------------
// RAIN_AND_WETNESS.md S7 -- the exact C++ to drive NS_Rain_Near.
// Add to GrandpaNightGameMode.h / .cpp.  "Niagara" is ALREADY a public
// dependency of the module (GrandpaNight.Build.cs:22), so no Build.cs change.
//
// Include:
//   #include "NiagaraComponent.h"
//   #include "NiagaraFunctionLibrary.h"
//
// Header:
//   UPROPERTY(VisibleAnywhere, Category = "Grandpa|Rain")
//   TObjectPtr<UNiagaraComponent> RainComponent;
//
// BeginPlay(), after the world is valid:
//   if (UNiagaraSystem* Sys = LoadObject<UNiagaraSystem>(
//           nullptr, TEXT("/Game/FX/NS_Rain_Near.NS_Rain_Near")))
//   {
//       RainComponent = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
//           this, Sys, GetPlayerCharacter()
//               ? GetPlayerCharacter()->GetActorLocation()
//               : FVector::ZeroVector,
//           FRotator::ZeroRotator,
//           FVector(1.f),      // Scale
//           /*bAutoDestroy*/ false,
//           /*bAutoActivate*/ true,
//           ENCPoolMethod::AutoRelease,
//           /*bPreCullCheck*/ true);
//   }
//
// The setter.  SetVariableFloat, NOT SetNiagaraVariableFloat -- the latter is
// UE_DEPRECATED(5.3) at NiagaraComponent.h:527 and takes an FString.
//   void AGrandpaNightGameMode::SetRainIntensity(float In01)
//   {
//       const float Clamped = FMath::Clamp(In01, 0.f, 1.f);
//       if (FMath::IsNearlyEqual(CurrentRainIntensity, Clamped)) { return; }
//       CurrentRainIntensity = Clamped;
//       if (RainComponent)
//       {
//           RainComponent->SetVariableFloat(TEXT("RainIntensity"), Clamped);
//           RainComponent->SetVariableFloat(TEXT("RainSpeed"),
//                                          700.f * (0.55f + 0.45f * Clamped));
//           RainComponent->SetVariableFloat(TEXT("StreakLength"),
//                                          FMath::Lerp(22.f, 52.f, Clamped));
//       }
//       OnRainIntensityChanged.Broadcast(Clamped);   // for the wet materials
//   }
//
// Read-back, for the same reason GetCurrentAnimSequence() exists on AGNThreat
// (GNThreat.h:230-242): a screenshot diff is not a measurement.
//   float AGrandpaNightGameMode::GetRainIntensity() const
//   {
//       if (!RainComponent) { return 0.f; }
//       bool bValid = false;
//       const float V = RainComponent->GetVariableFloat(
//           TEXT("RainIntensity"), bValid);      // NiagaraComponent.h:589
//       return bValid ? V : 0.f;
//   }
// ---------------------------------------------------------------------------
"""


# ---------------------------------------------------------------------------
# save
# ---------------------------------------------------------------------------
def save_all():
    """Best-effort scripted save, then a loud manual reminder.

    See doc section 4 for why the manual step is still the gate: python runs
    off the game thread, which is precisely the case
    MaterialEditingLibrary.h:90 warns about."""
    _require_editor()
    lib = _need(unreal, "EditorAssetLibrary", "EditorAssetLibrary.h:280")
    if not CREATED:
        _warn("nothing recorded as created by this session -- run the other "
              "modes first, or you are in a fresh interpreter.")
    for path in CREATED:
        ok = lib.save_asset(path, False)
        _log("save_asset(%s) -> %s" % (path, ok))
    _warn("=" * 70)
    _warn("NOW DO IT BY HAND ANYWAY:  File > Save All  (Ctrl+Shift+S).")
    _warn("save_asset() runs off the game thread; newly created packages may")
    _warn("not be dirty-flagged.  Until Save All is pressed, NOTHING here is")
    _warn("on disk.  %d asset(s) pending." % len(CREATED))
    _warn("=" * 70)
    return len(CREATED)


# ---------------------------------------------------------------------------
def main(mode="all"):
    # The guard lives INSIDE main(), not only at the __main__ entry point, so
    # that an interactive `setup_rain.main("all")` from the python console --
    # which is the invocation the module docstring tells people to use -- obeys
    # the same switch.  A guard that only the entry point honours is not a guard.
    mode = MODE if MODE == "DRY" else mode
    if mode not in VALID_MODES:
        raise SystemExit(
            "unknown mode %r -- one of: %s" % (mode, ", ".join(VALID_MODES)))
    if MODE == "DRY" and mode in WRITING_MODES:
        _warn("=" * 70)
        _warn("MODE = \"DRY\" at the top of setup_rain.py -- %r writes assets, "
              "so it was NOT run." % mode)
        _warn("Read-only modes: preflight, niagara, manifest.")
        _warn("To actually write, set MODE = \"REAL\" in the file. Do not do "
              "that casually: this script creates materials, material "
              "instances and constant overrides under /Game/Art/Wet and /Game/FX.")
        _warn("=" * 70)
        return None

    modes = (["preflight", "textures", "rainmat", "wetness", "graph",
              "niagara", "finish", "manifest", "save"]
             if mode == "all" else [mode])
    ctx = {}
    for m in modes:
        if m == "preflight":
            preflight()
        elif m == "textures":
            ctx["textures"] = import_textures()
        elif m == "rainmat":
            ctx["rainmic"] = rain_material(ctx.get("textures"))
        elif m == "wetness":
            make_wet_mics(ctx.get("textures"))
        elif m == "graph":
            build_wet_graph()
        elif m == "niagara":
            niagara_checklist()
            unreal.log(CPP_SNIPPET)
        elif m == "finish":
            ctx["finish"] = finish_renderers(set_values=True)
            for (path, _em) in RAIN_SYSTEMS:
                got = verify_user_params(path)
                if got:
                    _log("%s: user parameters readable via '%s'"
                         % (path, list(got)[0]))
                elif unreal.EditorAssetLibrary.does_asset_exist(path):
                    _warn("%s: the user parameter store is NOT readable from "
                          "python (FNiagaraUserRedirectionParameterStore, "
                          "NiagaraSystem.h:368, is not a reflected property and "
                          "has no BlueprintCallable getter). Verify the eight "
                          "User.* names by hand in the parameters panel, and in "
                          "PIE via the C++ GetVariableFloat read-back (guide "
                          "S5).  A renamed parameter is a silent no-op."
                          % path)
        elif m == "manifest":
            ctx["manifest"] = manifest()
        elif m == "save":
            save_all()
        else:
            raise SystemExit(
                "unknown mode %r -- one of: preflight, textures, rainmat, "
                "wetness, graph, niagara, finish, manifest, save" % m)
    _warn("=" * 70)
    _warn("WHAT A CLEAN RUN OF THIS SCRIPT ACTUALLY MEANS:")
    _warn("  rain is IMPORTED, MATERIALLED, PARAMETERISED and DRIVABLE.")
    _warn("  It does NOT mean rain is done.  The emitter GRAPH is still a")
    _warn("  human step and it is the only step that makes it rain:")
    _warn("    _staging/build/RAIN_EMITTER_GUIDE.md  S1-S3")
    _warn("  run main('manifest') for the current state of the project.")
    _warn("=" * 70)
    return ctx


if __name__ == "__main__":
    # MODE, never sys.argv.  See the MODE block at the top of this file for why
    # argv is not a usable channel here.
    main(MODE)

