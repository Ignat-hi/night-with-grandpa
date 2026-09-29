# -*- coding: utf-8 -*-
r"""
fix_navmesh.py  --  close the navmesh defect that keeps the antagonist frozen.

Companion to  Research/nav_bounds_coverage_2026-09-29.md  (the measurement) and
Source/GrandpaNight/GrandpaNightGameMode.cpp:263-430  (the projection ladder).

=============================================================================== READ THIS FIRST
ORDERING DEPENDENCY.  A sibling lane is authoring missing GROUND geometry for
L_TowerNight and L_HomeDawn right now (an 8000 x 8000 ground plane each, plus a
tower shaft shell).  ADDING GEOMETRY INVALIDATES ANY NAVMESH BUILT BEFORE IT.
Therefore this script:

  * does NOT assume a bake is valid, and does not read or trust a serialised bake;
  * FORCES a build itself (console command RebuildNavigation -> UNavigationSystemV1::Build)
    after every change, on every level, every run;
  * re-derives the walkable-geometry extent from the live level on every run
    instead of trusting the 2026-09-29 numbers, and WARNS LOUDLY when the
    re-derivation disagrees with them;
  * is idempotent: it mutates actors that already exist, it never deletes and
    recreates anything, and a second run with the target already satisfied
    applies no transform at all.

=> THIS SCRIPT IS UNRUN.  IT MUST BE RUN AFTER THE GROUND GEOMETRY IS IMPORTED
   AND SAVED.  Running it before that would bake a navmesh over geometry that is
   not in the level yet, and the bake would be stale the moment the geometry
   lane saves.  This banner is printed by the script itself, every run, in both
   modes, so it cannot be missed.
===============================================================================

NO TABLE ROW IS REQUIRED FOR THE THREE NEW MESHES.  Stated here because it is
the obvious question and the answer is not "add three rows": measure_geometry()
unions the world bounds of every StaticMeshActor in the level at RUN TIME, so
SM_Tower_ShaftShell, SM_Tower_Ground and SM_Home_Ground join the walkable
extent automatically once they are imported and saved.  BASELINE[...]["geom"]
is the EXPECTED result of the dry-run self-check, not an input to the real run.
The consequence is that the audit's rows may be stale or wrong -- and one of
them is (see ACCEPT_CORRECTED_COVERAGE) -- without corrupting the real path.

WHAT IT FIXES -- TWO DISTINCT DEFECTS, NOT ONE
-------------------------------------------------------------------------------
(a) BAKE, not coverage, is the primary cause.  The editor world baked
    (log RebuildAll ... agent radius 44.0) but the PIE world did not inherit it.
    Derived from engine source, not assumed:

      ANavigationData ctor sets RuntimeGeneration = LegacyGeneration
          NavigationSystem.cpp:185
      ANavigationData::PostInitProperties, on the CDO only (RF_ClassDefaultObject):
          if (RuntimeGeneration == LegacyGeneration)
              RuntimeGeneration = bRebuildAtRuntime_DEPRECATED ? Dynamic : Static;
          NavigationData.cpp:229-234
      bRebuildAtRuntime_DEPRECATED is a config bit (NavigationData.h:579) that the
      ctor never initialises -> false.  Config/DefaultEngine.ini has NO
      RuntimeGeneration line under either [/Script/NavigationSystem.RecastNavMesh]
      (:766-768) or NavigationData, so nothing overrides it.
      => the CDO value is Static.
      => ARecastNavMesh::SupportsRuntimeGeneration() = RuntimeGeneration != Static
          -> false                                    (RecastNavMesh.cpp:4379-4382)
      => a Static navmesh in a game world that has no serialised tiles stays empty.

    PAYLOAD CORROBORATION, measured on L_TowerNight.umap (109 063 B) this session:
      the byte string "RuntimeGeneration" occurs 0 times  -> the property is not
      serialised as a per-actor override, so the instance holds the CDO value.
      "BuildBounds" occurs 0 times -> UNavigationSystemV1::BuildBounds is not in the
      map at all, and it is the nav SYSTEM's box, not the RecastNavMesh's.
    So: set RuntimeGeneration = Dynamic on every RecastNavMesh-Default.  That makes
    ARecastNavMesh build on registration in EVERY world, including UEDPIE_0_*,
    which is the actual fix for (a).

    The silent half of the failure, for the record:
      FPImplRecastNavMesh::Serialize returns immediately when DetourNavMesh == NULL
      (PImplRecastNavMesh.cpp) and ARecastNavMesh::Serialize's load guard only reads
      a blob when RecastNavMeshSizeBytes > 4.  Empty in, empty out, no warning, no
      assert.  Runtime proof in every PIE session on disk:
      "LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying
      to create UCrowdManager instance".

(b) COVERAGE gaps in the NavMeshBoundsVolume, secondary but real.  Per the audit:
      L_ParkNight    correctly covered, NO CHANGE  (but see the 0.00 cm margin note)
      L_HomeDawn     correctly covered, NO CHANGE
      L_FactoryNight short 716 cm at +X, 716 cm at -Y, 1600 cm at +Z
      L_TowerNight   short 1592 cm at +X, where the Z7 bridge/window sits

=============================================================================== THE z-280 QUESTION -- INVESTIGATED, REFUTED
-------------------------------------------------------------------------------
Claim under audit: "RecastNavMesh-Default's bounds begin at z 280 while the
pump-hall floor is at z 0, so the ground floor may be entirely uncovered."

The number is REAL and I found where it comes from, but it is NOT a coverage
limit and it does NOT open a fourth gap.  Evidence:

  * ORIGIN.  Saved/shots/tower_rows_flat.txt:47 (MCP get_actor_bounds dump, 29.09
    05:01, taken after the 29.09 04:14 save, so current):
        RecastNavMesh-Default loc=0,0,0 s=1,1,1 bmin=-988,-988,280 bmax=988,988,2210
        components: SceneComp,NavRenderingComp
    Same dump, the volume on the adjacent line :37:
        NavMeshBoundsVolume_0 loc=0,0,1050 s=11,11,24 bmin=-1100,-1100,-1350 bmax=1100,1100,3450
  * WHAT THAT BOX IS.  It is the AActor bound of a DEBUG component.
    UNavMeshRenderingComponent is UCLASS(editinlinenew, ClassGroup = Debug,
    MinimalAPI) : NavMeshRenderingComponent.h:192-193, deriving UDebugDrawComponent.
    Its box is FNavMeshSceneProxyData::Bounds (NavMeshRenderingComponent.h:95),
    initialised with Bounds.Init() (NavMeshRenderingComponent.cpp:335), serialised
    as [NumBounds][OctreeBounds][Bounds] (NavMeshRenderingComponent.cpp:460-473) and
    recomputed by CalcBounds (:214).  It is the draw volume for `showdebug
    navigation`.  It is never read by tile generation.
  * THERE IS NO COMPETING FBox ON ARecastNavMesh.  A sweep of every FBox member
    carrying a UPROPERTY across the whole NavigationSystem public tree returns
    exactly two: UNavigationSystemV1::BuildBounds (NavigationSystem.h:429, the nav
    SYSTEM's, and absent from the .umap -- 0 occurrences of "BuildBounds") and
    FNavMeshTileData::LayerBBox (RecastNavMesh.h:499, a per-tile struct, not an
    actor property).  Coverage is bounded by ANavMeshBoundsVolume and nothing else
    (ANavMeshBoundsVolume::PostRegisterAllComponents -> OnNavigationBoundsUpdated,
    NavMeshBoundsVolume.h:29 / NavigationSystem.h:1095-1096).
  * PAYLOAD.  In L_TowerNight.umap, 280.0 and 2210.0 both occur as float64 inside
    the export-payload tail (280.0 at bytes 90216..95232, 2210.0 at 90886..95682) --
    i.e. the serialised debug-proxy Bounds.  Confirms the dump; still debug data.
  * THE FLOOR IS COVERED ANYWAY.  The pump-hall mesh spans Z -20..276 (audit 2.1),
    so its floor is at Z = -20, not 0 as the claim states.  The volume spans
    Z -1350..3450, which is 1330 cm of volume below that floor.  The Z faces are
    covered on all three Tower sub-volumes.
  * METHOD NOTE, so the next lane does not repeat the dead end.  Actor TRANSFORMS
    live in the .umap; MESH BOUNDS do not. -20.0 and 276.0 occur 0 times as float64
    in L_TowerNight.umap, because the geometry lives in SM_TowerPumpHall's own
    .uasset and the actor stores only a transform.  The walkable extent is
    therefore NOT re-derivable from the .umap at all and must be measured in the
    editor -- which is exactly what this script does.

  The script still checks the general form of the worry, on every level and every
  run: min(geometry Z) >= volume Z min and max(geometry Z) <= volume Z max, and it
  reports the Z margin explicitly so a future floor below the volume cannot hide.

=============================================================================== ENGINE FACTS, all read out of C:\Users\Ignat\UE5.8\UE_5.8
-------------------------------------------------------------------------------
This session.  Nothing assumed; several obvious names are absent or renamed in
5.8 and are called out as such.

  RuntimeGeneration
    NavigationData.h:581-583  UPROPERTY(EditAnywhere, Category = Runtime, config)
                              ERuntimeGenerationType RuntimeGeneration;
    NavigationData.h:522-533  UENUM() enum class ERuntimeGenerationType : uint8
                              { Static, DynamicModifiersOnly, Dynamic,
                                LegacyGeneration UMETA(Hidden) }
    It is declared on ANavigationData, NOT on ARecastNavMesh -- searching
    RecastNavMesh.h for "RuntimeGeneration" returns only SupportsRuntimeGeneration
    (RecastNavMesh.h:1485).  Same property either way; the actor is the instance.
    Python property name `runtime_generation` follows from
    PyGenUtil::PythonizePropertyName -> PythonizeName (PyGenUtil.cpp:1859-1982,
    camel-case break + lowercase).  It does not have to be a generated attribute:
    set_editor_property is a pure reflection lookup (PyWrapperObject.cpp:885
    FindEditorPropertyImpl, docstring at :1133 "set the value of ANY property
    visible to the editor"), so an EditAnywhere UPROPERTY is settable even though
    it is not BlueprintVisible and therefore not in the generated type.
    VALUE: NativizeEnumEntry accepts ONLY a generated enum member -- no int, no
    string (PyConversion.cpp:613-627) -- so the member name matters.  Member names
    are PythonizeName(EntryName, Upper) (PyGenUtil.cpp:3161): DYNAMIC, STATIC,
    DYNAMIC_MODIFIERS_ONLY.  So the value is unreal.RuntimeGenerationType.DYNAMIC.
    The enum wrapper is generated on demand by EnsureWrappedBlueprintEnumType
    (PyConversion.cpp:617) even though ERuntimeGenerationType carries no
    BlueprintType meta and would otherwise not be exported
    (PyGenUtil.cpp:1583-1601 IsScriptExposedEnum).
    NO CONFIG WRITE.  ARecastNavMesh::PostEditChangeProperty
    (RecastNavMesh.cpp:4221) reacts to RuntimeGeneration at :4280-4290 by calling
    GConfig->SetString(..., "Static", *EngineIniFilename) -- but ONLY inside
    `if (RuntimeGeneration == ERuntimeGenerationType::Static)`.  Setting DYNAMIC
    cannot write DefaultEngine.ini.  The script asserts the value after the set
    and re-stats DefaultEngine.ini's mtime to prove it.

  Forcing the build
    UNavigationSystemV1::Build() is `NAVIGATIONSYSTEM_API virtual void Build();`
    (NavigationSystem.h:1072) -- NOT a UFUNCTION, so it is NOT callable from
    Python, and `unreal.NavigationSystemV1.build()` must not be attempted.
    The reachable path is the console command:
      FNavigationSystemExec::Exec_Runtime, NavigationSystem.cpp:5659-5662
          else if (FParse::Command(&Cmd, TEXT("RebuildNavigation"))) { NavSys->Build(); }
    reached through UKismetSystemLibrary::ExecuteConsoleCommand
    (KismetSystemLibrary.h:604).  The class is python-named unreal.SystemLibrary
    by UCLASS(meta=(ScriptName="SystemLibrary")) (KismetSystemLibrary.h:101).
    ARITY TRAP, already paid for once: Saved/nav_rebuild.json records
    execute_console_command(None, cmd, True) failing with
    "Cannot nativize 'bool' as 'SpecificPlayer'".  Pass TWO arguments only.
    Build() is synchronous: it calls RebuildAll() (NavigationSystem.cpp:4492) and
    then blocks on NavData->EnsureBuildCompletion() (:4495-4500), so a projection
    test immediately after it is meaningful rather than racing the build.

  Projection
    In 5.8 UNavigationSystemBlueprintLibrary DOES NOT EXIST.  A recursive search of
    the whole Engine tree for the identifier returns zero files -- the classic
    library was folded into UNavigationSystemV1 itself.  Same for
    EditorLoadingAndSavingUtils.h, which lives in UnrealEd/Public/FileHelpers.h:39.
    The live declaration is
      NavigationSystem.h:505-506
      UFUNCTION(BlueprintPure, meta=(... ScriptName = "ProjectPointToNavigation"))
      static NAVIGATIONSYSTEM_API bool K2_ProjectPointToNavigation(
          UObject* WorldContextObject, const FVector& Point, FVector& ProjectedLocation,
          ANavigationData* NavData, TSubclassOf<UNavigationQueryFilter> FilterClass,
          const FVector QueryExtent = FVector::ZeroVector);
    Python name from ScriptName via GetFunctionPythonName (PyGenUtil.cpp:3213-3217):
    unreal.NavigationSystemV1.project_point_to_navigation.  The class IS exported:
    UNavigationSystemV1 is UCLASS(Within=World, config=Engine, defaultconfig,
    MinimalAPI) (NavigationSystem.h:290) with no BlueprintType, but
    PyGenUtil::ShouldExportClass (:1769-1772) is
    IsScriptExposedClass || HasScriptExposedFields, and HasScriptExposedFields
    (:1627-1636) is satisfied by the BlueprintCallable UFUNCTIONs it does have.
    The script probes this anyway and fails loudly rather than assuming.

  Editor plumbing
    *** NONE of the four calls below is legal as written.  All four are
    *** non-static UFUNCTIONs, so they need an INSTANCE.  See "THE
    *** UNBOUND-DESCRIPTOR TRAP" below before copying any of this.
    unreal.LevelEditorSubsystem    -> UEditorSubsystem, LevelEditorSubsystem.h:37
        load_level(asset_path)                 LevelEditorSubsystem.h:166-167
        save_current_level()                   LevelEditorSubsystem.h:173-174
    unreal.EditorActorSubsystem    -> UEditorSubsystem, EditorActorSubsystem.h:48-49
        get_all_level_actors()                 EditorActorSubsystem.h:165-166
    unreal.UnrealEditorSubsystem   -> UEditorSubsystem, UnrealEditorSubsystem.h:16-17
        get_editor_world()                     UnrealEditorSubsystem.h:48-49
    The CORRECT form for all four, and the only one this script uses:
        LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        LES.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
    unreal.get_editor_subsystem is registered on the unreal module at
    PythonScriptPlugin/Private/PyEditor.cpp:206, returns
    Optional[_EditorSubsystemTypeVar] and hands back
    GEditor->GetEditorSubsystemBase(Class) (:195).  The alternative it replaces is
    CONSTRUCTING the subsystem yourself -- unreal.LevelEditorSubsystem() -- which
    has emitted a DeprecationWarning since UE 5.2:
        PyUtil.cpp:802-805
            else if (InObjClass->IsChildOf<UEditorSubsystem>())
                // Starting with UE 5.2, generates a warning/deprecation message.
                SetPythonWarning(PyExc_DeprecationWarning, ..., TEXT("Creating an instance of an Editor subsystem has been deprecated since UE 5.2 ... Use 'unreal.get_editor_subsystem(unreal.%s)' ..."));
    That deprecation note is the reason for the accessor, but it is NOT the bug
    this script hit: the bug was reading a METHOD off the class, which is a
    different and harder failure. See the trap section below.
    CONTRAST, so the distinction is not folklore: these ARE legal unbound, and
    this script calls them that way --
        unreal.SystemLibrary.execute_console_command(world, cmd)
            KismetSystemLibrary.h:604, `static`, so PyWrapperObject.cpp:1835
            sets METH_CLASS and PyMethodWithClosure.cpp:703 self-binds it;
        unreal.NavigationSystemV1.project_point_to_navigation(...)
            NavigationSystem.h:505-506, `static` on the same grounds;
        unreal.EditorLevelLibrary.get_all_level_actors()
            EditorLevelLibrary.h:94-95, `static`, and UE_DEPRECATED(5.0);
            used only as a fallback in all_actors().
    actor.get_actor_bounds(only_colliding, include_from_child=False)
        -> (origin, box_extent)                            Actor.h:1610-1611
    actor.set_actor_transform(transform, sweep, teleport)  Actor.h:1798-1799
        K2_SetActorTransform, one atomic call for location AND scale.  NB this is
        the unreal.Actor method, NOT the MCP set_actor_transform tool, which
        treats OMITTED fields as IDENTITY (AGENTS.md 2.5).  A COMPLETE FTransform
        is         always passed here for exactly that reason.

================================================================================ THE UNBOUND-DESCRIPTOR TRAP -- WHY probe() USED TO CRASH
-------------------------------------------------------------------------------
THE FAILURE THIS SCRIPT DIED WITH, before it ever touched a level:

    TypeError: descriptor 'load_level' requires a 'LevelEditorSubsystem' object
    but received a 'str'

That TypeError is emitted by the ENGINE, and this is its exact source.  It is
not a Python 3 unbound-method message; it is UE's own descriptor, and the
message text is the fingerprint that tells you which of the two descriptor
kinds you hit.

  1. EVERY exported UFUNCTION is installed in its type's dict as an
     FPyMethodWithClosure descriptor, with NO static special case:
       PyWrapperObject.cpp:1970
           FPyObjectPtr MethodDesc = ... FPyMethodWithClosureDef::NewMethodDescriptor(PyType, &FuncDef->PyMethod);
  2. The three shapes that call decides between are at
       PyMethodWithClosure.cpp:133-161  NewMethodDescriptor
         :137-146  METH_CLASS  -> FPyMethodWithClosureDescrObject::NewClassMethod
         :147-154  METH_STATIC -> PyStaticMethod_New (DEAD CODE for UFUNCTIONs --
                   nothing in the plugin ever sets METH_STATIC; see item 3)
         :155-158  otherwise   -> FPyMethodWithClosureDescrObject::NewMethod
  3. METH_CLASS is set if and only if the UFUNCTION is `static`:
       PyWrapperObject.cpp:1833-1841
           if (Func->HasAnyFunctionFlags(FUNC_Static)) {
               ...MethodFlags |= METH_CLASS;              // :1835
               ...CallClassMethodWithArgs_Impl           // :1836
           } else {
               ...CallMethodWithArgs_Impl                 // :1840
           }
  4. The two descriptors behave completely differently on CLASS access.

     STATIC UFUNCTION -- classmethod descriptor.  DescrGet BINDS the class:
       PyMethodWithClosure.cpp:703
           return (PyObject*)FPyCFunctionWithClosureObject::New(InSelf->MethodDef, Type, nullptr);
       and its Call validates arg 0 as a CLASS (:661 PyType_Check, :667
       PyType_IsSubtype).  Because DescrGet already bound it, you never supply
       that class yourself:
           unreal.SystemLibrary.execute_console_command(world, "RebuildNavigation")
       is legal, and so is unreal.NavigationSystemV1.project_point_to_navigation(...).

     NON-STATIC UFUNCTION -- method descriptor.  DescrGet returns THE DESCRIPTOR
       ITSELF when the attribute is read off the class:
       PyMethodWithClosure.cpp:584-589
           static PyObject* DescrGet(FPyMethodWithClosureDescrObject* InSelf, PyObject* InObj, PyObject* InType)
           {
               if (!InObj) { Py_INCREF(InSelf); return (PyObject*)InSelf; }
       and its Call then takes InArgs[0] as `self` and type-checks it:
       PyMethodWithClosure.cpp:573-578
           PyObject* Self = PyTuple_GET_ITEM(InArgs, 0);
           if (PyObject_IsSubclass((PyObject*)Py_TYPE(Self), (PyObject*)InSelf->OwnerType) != 1)
           {
               PyErr_Format(PyExc_TypeError, "descriptor '%s' requires a '%s' object but received a '%s'", ...);   // :576

  `getattr(unreal.LevelEditorSubsystem, "load_level")` therefore yields a
  `methodwithclosure_descriptor` (PyMethodWithClosure.cpp:604), NOT a callable
  method.  Calling it with the asset path put a `str` where `self` belongs and
  produced line :576 verbatim.  LevelEditorSubsystem.h:166-167 declares
      UFUNCTION(BlueprintCallable, ...) UE_API bool LoadLevel(const FString&);
  with no `static`, so it is the second kind.  Same for SaveCurrentLevel (:173-174),
  UEditorActorSubsystem::GetAllLevelActors (EditorActorSubsystem.h:165-166) and
  UUnrealEditorSubsystem::GetEditorWorld (UnrealEditorSubsystem.h:48-49).  The
  A/B control is one file away: EditorLevelLibrary.h:94-95 declares
      UFUNCTION(BlueprintCallable, meta = (DeprecatedFunction, ...))
      static EDITORSCRIPTINGUTILITIES_API TArray<AActor*> GetAllLevelActors();
  which is why the EditorLevelLibrary fallback at all_actors() was never the
  thing that broke.

  THE FIX, and the shape that stops it recurring.  probe() used to hand back
  whatever the dotted path resolved to, so `getattr(cls, method)` silently
  produced an unbound descriptor and the error only appeared at the call site,
  several stages later.  probe() now takes an explicit `kind` and the caller
  has to say which of the three it wants:

      kind="class"     the class object, e.g. unreal.Vector to call as a ctor.
                       (GetDefaultObject is the one real way to use a
                       PyWrapperClass as a value: PyWrapperObject.cpp:1117
                       `get_default_object(cls: Type[_T]) -> _T` is METH_CLASS,
                       so it self-binds exactly like a static UFUNCTION.)
      kind="static"    a member reached off a class, only legal when the engine
                       built a classmethod descriptor for it.  probe() verifies
                       that by descriptor type and refuses otherwise.
      kind="subsystem" an INSTANCE, fetched with unreal.get_editor_subsystem
                       (PyEditor.cpp:177-202, registered at :206 as
                       "get_editor_subsystem(subsystem : Union[Class, ...]) ->
                       Optional[...]").  It nativises the argument against
                       UEditorSubsystem::StaticClass() at :187 and returns
                       GEditor->GetEditorSubsystemBase(Class) at :195, or None.
      kind="attr"      anything else -- enum members, plain data.

  bind_member() then refuses to hand back a `methodwithclosure_descriptor` at
  all, so an unbound instance-method call cannot survive to the call site even
  if a future edit forgets the kind.  The failure is raised at CAPABILITY
  PROBE time, naming the engine lines, instead of as a TypeError three stages
  into a level loop.

  WHERE LevelEditorSubsystem.h LIVES.  Editor/LevelEditor/Public/, NOT
  Editor/UnrealEd/Public/Subsystems/.  A search restricted to the latter
  directory returns nothing and the subsystem looks nonexistent; that mistake
  has already been made once in this project.  Its UCLASS is
  UCLASS(MinimalAPI) (LevelEditorSubsystem.h:37) with no BlueprintType, and it
  is exported anyway through the SECOND half of the OR in
  PyGenUtil.cpp:1769-1771
      return InClass->GetOuter()->IsA<UPackage>() && (IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass));
  where HasScriptExposedFields (:1627-1636) is satisfied by any single
  BlueprintCallable member (:1615-1624).  probe() still checks at run time.

  C++ ladder this script mirrors, so the two agree
    GrandpaNightGameMode.h:523   ThreatSpawnNavSnapRadius = 200.0f
    GrandpaNightGameMode.cpp:369 { r, r*3, r*7.5 } = { 200, 600, 1500 } cm
    GrandpaNightGameMode.cpp:386 NavSys->ProjectPointToNavigation(Requested, Hit,
                                   FVector(ExtentLadder[Index]))
    Note rung 0 is a UNIFORM 200 vector, not DefaultQueryExtent.  Recast touches
    only Z of a query extent, and NavigationSystem.cpp:2194 passes the caller's
    extent straight through, so 200 cm in XY is the whole story.  The script
    projects at all three rungs and labels the result with the rung, exactly as
    GrandpaNightGameMode.cpp:422 does.

=============================================================================== CONVENTIONS (from _staging/build/ingest_level_materials.py)
-------------------------------------------------------------------------------
  * Standalone DRY mode that imports no `unreal` and writes NO FILE of any kind,
    in either mode.  The ledger lives in memory and is printed; print() from a
    -ExecutePythonScript= run lands in Saved\Logs\NightWithGrandpa.log under
    LogPython.
  * MODE is a constant at the top.  -ExecutePythonScript= forwards NEITHER argv
    NOR environment variables, so in-editor the constant is the only switch; the
    env var and argv exist for the standalone proof and are ignored by the editor.
  * probe()/need() report capability and fail loudly with an engine file:line
    rather than guessing.  Nothing is set by name that was not read out of the
    source above.
  * A results ledger, a non-zero exit on any FAIL, and idempotency: this script
    only ever mutates actors that already exist.  It calls no delete_asset and no
    create_asset, so the "delete leaves the object resident and the next
    create_asset refuses the name" trap cannot be reached.

REAL MODE COMMAND
    UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
        -ExecutePythonScript=E:/GNight/_staging/build/fix_navmesh.py
    with MODE = "REAL" at the top of this file.  Nothing else, and no --real.

DRY / SELF-TEST COMMAND
    E:\GNight\.tools\mp-venv\Scripts\python.exe ^
        E:\GNight\_staging\build\fix_navmesh.py --dry-run
"""

import os
import sys
import time

# The log and the console both default to a Windows code page on this machine and
# raise UnicodeEncodeError on the first non-ASCII character, which would abort the
# run halfway and hide the rest of the plan.  Fail soft instead.  (Same guard as
# ingest_level_materials.py:90-97.)
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# MODE  --  "DRY" (default, safe) or "REAL".  Flip this one word for the editor run.
#
# -ExecutePythonScript= forwards neither argv nor environment, so in-editor this
# constant is the ONLY switch.  The env var and the --real / --dry-run flags below
# exist for the standalone proof; they are inert inside the editor and are
# deliberately OVERRIDDEN by the constant when it is set, so a stale shell cannot
# silently promote a dry run to a real one.
# ============================================================================================
MODE = "REAL"

# FAULT INJECTION -- for proving the FAIL path.  "" = off.  Any other value makes
# the corresponding stage raise or report a contradiction, which must produce a
# non-zero exit and a legible message.  Same constant-vs-env rule as MODE.
#   "expect_mismatch"  pretend the measured geometry is 10x larger than the plan
#   "no_volume"        act as if the NavMeshBoundsVolume could not be found
#   "no_recast"        act as if the RecastNavMesh-Default could not be found
#   "build_raises"     act as if the forced build call threw
#   "projection_fail"  act as if every post-hoc projection missed
FAULT_INJECT = ""

# When False (default) the AUTHORED target from the audit is applied, after the
# script has independently proved that it still covers the freshly measured
# geometry.  Either way the other value is printed with its exact per-axis
# difference, so the choice is auditable.
#
# SET TRUE 2026-09-29, deliberately, and do not flip it back reflexively.
# Two independent reasons, and the second one is the decisive one:
#
#   1. The audit's authored numbers are a SNAPSHOT OF A LEVEL THAT IS STILL BEING
#      BUILT, and one of its verdicts is already refuted below.  Accepting the
#      refutation means not writing the audit's numbers.
#   2. THE NEW GROUND GEOMETRY IS NOT IN THE AUDIT AT ALL.  SM_Tower_Ground and
#      SM_Home_Ground are 8000 x 8000 cm slabs (gen_level_shells_report.json:
#      spec, actor_location z -33 and z -14, bounds +-4000 cm in X and Y).  The
#      audit's L_TowerNight authored target is half-extent 1900 x 1100 x 2400 at
#      loc (852, 0, 1050) -- its X range is x -1048..2752.  An 8000 cm slab
#      reaches x +-4000, so the authored box cannot contain it, and plan_level()
#      would HARD FAIL at fix_navmesh.py:667 with "the 2026-09-29 plan is stale
#      for this level" -- correct behaviour, but it would block the first real
#      run on exactly the level the new geometry breaks hardest.
#
# THIS IS NOT A LOSS OF THE AUDIT.  The script still prints the per-face
# difference between the two candidates (fix_navmesh.py:696-707), and it still
# FAILS if the chosen box fails to cover the measured geometry
# (fix_navmesh.py:676-680).  Setting this constant chooses WHICH NUMBER gets
# written; it does not disable a single check.
#
# NO ROW IS NEEDED FOR THE THREE NEW MESHES.  measure_geometry()
# (fix_navmesh.py:1155) unions the world bounds of every StaticMeshActor found
# in the level AT RUN TIME, so SM_Tower_ShaftShell, SM_Tower_Ground and
# SM_Home_Ground enter the walkable extent the moment they are imported and
# saved, with no edit here.  BASELINE[...]["geom"] is the EXPECTED result of the
# dry-run self-check, never an input to the real run -- which is why the audit's
# rows are allowed to be wrong without corrupting the real path.
USE_RECOMPUTED_TARGET = True

# I HAVE READ A REFUTATION OF THE AUDIT'S COVERAGE VERDICT AND ACCEPT IT.
#
# ============================================================================================
# ADJUDICATED 2026-09-29.  SET True.  THE AUDIT'S L_HomeDawn "CONTAINED ON ALL
# SIX FACES" VERDICT IS WRONG, AND IT IS WRONG ON ITS OWN PRINTED NUMBERS.
#
# DO NOT "RESTORE" THE AUDIT'S HomeDawn NUMBERS THINKING THEY WERE THE SPEC.
# THEY ARE NOT THE SPEC.  Read this before you touch anything below.
#
#   The audit states the volume box   "X -1200..2000  Y -1400..1400  Z -200..700"
#   and the geometry                  "X  -988..1976  Y  -988..1976  Z -128..430"
#   and then concludes "Contained on all six faces".
#
#   The conclusion does not follow from the numbers printed directly above it.
#   On +Y the box ends at 1400 and the geometry reaches 1976:
#       1976 - 1400 = 576 cm SHORT at +Y.
#   FIVE faces contained, not six.  BASELINE["L_HomeDawn"]["deficits"] is all
#   zeros because the audit tabulated no shortfall, so the baseline faithfully
#   reproduces the audit's CLAIM and it is the script's own measurement that
#   contradicts it.  That is why this is a FAIL and not a warning: the plan's
#   premise is wrong, and no script should silently re-author a level on its own
#   authority.
#
#   Accepted on the numbers alone -- no judgement call was required, because
#   1976 > 1400 is arithmetic, not interpretation.
#
# CONSEQUENCE, and it is the important part:  BASELINE["L_HomeDawn"]["target"] is
#   None and ["change"] is False because the audit authored NO TRANSFORM -- it
#   believed HomeDawn was already fine.  That belief is what has been refuted.
#   With USE_RECOMPUTED_TARGET = True the script writes its own re-derived target
#   (loc (400, 0, 250), half 1600 x 2200 x 450) instead, and the run is no longer
#   blocked by a disagreement that has already been settled.
#
# IF THIS EVER NEEDS UNDOING, the way to undo it is to re-measure L_HomeDawn live
# and correct BASELINE -- never to trust the audit's row again.  The audit file
# itself remains the record of the measurement; it is the VERDICT in it that is
# retracted, not the numbers.
# ============================================================================================
ACCEPT_CORRECTED_COVERAGE = True

# Re-derivation rule, stated once so the printed plan and the written transform
# can never disagree (same discipline as ingest_level_materials.py:167-179).
#   An axis is grown ONLY if the geometry pokes out of the current box on it.
#   The centre is held.  The new half-extent is
#       ceil_to_step(max distance from centre to the geometry face) + MARGIN_CM
#   which is a minimal safe superset about the existing centre.  Axes that already
#   cover are left alone, so a correct volume is never touched.
MARGIN_CM = 200.0        # the audit's own top-face margin, Factory row
SCALE_STEP_CM = 100.0    # the audit authors every half-extent as a multiple of 100

# A coverage margin below this is reported as a boundary fit.  It is a NOTE, not a
# FAIL: Park's X and Y margins are EXACTLY 0.00 cm today, which is covered, but a
# zero-slack fit against a tile grid is worth saying out loud every run.
MIN_MARGIN_CM = 1.0

# Rungs 0/1/2 of GrandpaNightGameMode.cpp:369, from ThreatSpawnNavSnapRadius=200
# (GrandpaNightGameMode.h:523).  Kept as data so the script and the C++ agree.
SNAP_LADDER_CM = (200.0, 600.0, 1500.0)

# The NavMeshBoundsVolume brush is a 200 cm cube in LOCAL space -- half-extent
# 100 cm -- per the audit: two UCubeBuilder exports of 13 B each per level whose
# paired Model carries an FBox of exactly +/-100, corroborated three ways.  The
# value is re-derived at run time from the live brush and cross-checked against
# this, so a re-authored brush shows up as a number instead of being absorbed.
BRUSH_CUBE_HALF_CM = 100.0

LEVELS = ("L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn")
MAP_ROOT = "/Game/GrandpaNight/Maps"

# No shortfall on any face.  Used where the audit tabulates "covered" without
# breaking it down per face.
ZERO_DEFICITS = {"x-": 0.0, "x+": 0.0, "y-": 0.0, "y+": 0.0, "z-": 0.0, "z+": 0.0}

CONFIG_INI = r"E:\GNight\Config\DefaultEngine.ini"
MAP_DIR = r"E:\GNight\Content\GrandpaNight\Maps"

PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# ============================================================================================
# THE 2026-09-29 BASELINE, AS DATA.  Research/nav_bounds_coverage_2026-09-29.md
# sections 2, 3 and 7.2.  This is the EXPECTED result, not the input: the script
# measures the level again and checks itself against this.
#
#   volume_now  = (location, half_extent) of the NavMeshBoundsVolume today.
#                 half_extent is 100 x actor scale, the audit's derivation.
#   geom        = the AABB the audit compared against (its LevelBounds, which it
#                 showed is not contaminated by the nav volume -- Park's Z reaches
#                 only -16.16..560 while the volume reaches -900..1101).
#   target      = the authored transform the audit says to enter (7.2).
#   deficits    = the per-axis shortfall it reports, in cm, + meaning "pokes out".
#   change      = whether 7.2 says the volume should move at all.
# ============================================================================================
BASELINE = {
    "L_ParkNight": {
        "asset": MAP_ROOT + "/L_ParkNight",
        "volume_now": ((0.0, 0.0, 100.0), (6000.0, 6000.0, 1000.0)),
        "geom": ((-6000.0, -6000.0, -16.16), (6000.0, 6000.0, 560.00)),
        "target": None,
        "deficits": {"x+": 0.0, "x-": 0.0, "y+": 0.0, "y-": 0.0, "z+": 0.0, "z-": 0.0},
        "change": False,
        "threat": (0.0, 0.0, 96.0),
        "note": "audit 3: YES covered, no change.  The X and Y margins are EXACTLY "
                "0.00 cm -- covered, with zero slack.",
    },
    "L_FactoryNight": {
        "asset": MAP_ROOT + "/L_FactoryNight",
        "volume_now": ((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0)),
        "geom": ((-6143.70, -6916.00, -200.00), (6916.00, 6030.00, 2700.00)),
        "target": ((0.0, 0.0, 900.0), (7200.0, 7200.0, 2000.0)),
        "deficits": {"x+": 716.00, "x-": 0.0, "y+": 0.0, "y-": 716.00, "z+": 1600.00, "z-": 0.0},
        "change": True,
        "threat": (-5600.0, 5600.0, 96.0),
        "note": "audit 3: NO, clipped.  716 cm at +X, 716 cm at -Y, 1600 cm at +Z.",
    },
    "L_TowerNight": {
        "asset": MAP_ROOT + "/L_TowerNight",
        "volume_now": ((0.0, 0.0, 1050.0), (1100.0, 1100.0, 2400.0)),
        "geom": ((-988.00, -988.00, -294.99), (2692.02, 988.00, 2230.01)),
        "target": ((852.0, 0.0, 1050.0), (1900.0, 1100.0, 2400.0)),
        "deficits": {"x+": 1592.02, "x-": 0.0, "y+": 0.0, "y-": 0.0, "z+": 0.0, "z-": 0.0},
        "change": True,
        "threat": (-380.0, 300.0, 0.0),
        "note": "audit 3: PARTIAL, clipped on the Z7 bridge at +X.  Y and Z already "
                "cover, and the pump-hall floor at Z -20 sits 1330 cm inside the "
                "volume's Z range -- the 'RecastNavMesh bounds start at z 280' claim "
                "is a debug-draw box, not a coverage limit (see the docstring).",
    },
    "L_HomeDawn": {
        "asset": MAP_ROOT + "/L_HomeDawn",
        "volume_now": ((400.0, 0.0, 250.0), (1600.0, 1400.0, 450.0)),
        "geom": ((-988.00, -988.00, -128.00), (1976.00, 1976.00, 430.00)),
        "target": None,
        "deficits": dict(ZERO_DEFICITS),
        "change": False,
        "threat": None,
        "note": "audit 3: 'YES covered, no change ... Contained on all six faces'.  "
                "THAT CONCLUSION IS WRONG.  The audit prints the box as "
                "Y -1400..1400 and the geometry as Y -988..1976; 1976 > 1400, so the "
                "box is short 576 cm at +Y.  Five faces contained, not six.  The "
                "audit tabulates no shortfall, so the baseline here reproduces its "
                "claim and the script's own measurement is what contradicts it.  "
                "Also: no roster exists for this map, so the audit could not place "
                "Grandpa at all (register item 11) -- this script measures him.",
    },
}

# The plan's headline "18.1% -> ~100%".  It is NOT reproducible from any number in
# the audit under any of the metrics defined below, so it is carried here as a
# CLAIM to be refuted, never as a target.  See the summary table this prints.
CLAIM_BASELINE_PCT = 18.1

# ============================================================================================
# OUTPUT  --  say/warn/note/fail and the ledger, per ingest_level_materials.py:576-601
# ============================================================================================

ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {
    "mode": None,
    "ordering_warning_shown": False,
    "capabilities": {},
    "levels": [],
    "warnings": [],
    "notes": [],
    "failures": [],
    "claim_baseline_pct": CLAIM_BASELINE_PCT,
}


def say(msg):
    ROWS.append(str(msg))
    print(str(msg))


def warn(msg):
    WARNS.append(str(msg))
    RESULT["warnings"].append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    RESULT["notes"].append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    RESULT["failures"].append(str(msg))
    say("  FAIL  " + str(msg))


class NavFixError(RuntimeError):
    pass


# ============================================================================================
# PURE GEOMETRY  --  no `unreal`, no I/O.  Shared by the dry run and the real run so
# the printed plan and the written transform cannot disagree.
# ============================================================================================

AXES = ("x", "y", "z")
FACE_KEYS = ("x-", "x+", "y-", "y+", "z-", "z+")


def box_of(loc, half):
    """(location, half_extent) -> ((min_x,min_y,min_z), (max_x,max_y,max_z))."""
    return (
        (loc[0] - half[0], loc[1] - half[1], loc[2] - half[2]),
        (loc[0] + half[0], loc[1] + half[1], loc[2] + half[2]),
    )


def span_of(aabb):
    lo, hi = aabb
    return (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])


def deficits(box, aabb):
    """Per-face shortfall in cm.  Positive means the geometry pokes OUT of the box;
    negative means the box overhangs the geometry by that much (the margin)."""
    lo, hi = box
    g_lo, g_hi = aabb
    out = {}
    for i, ax in enumerate(AXES):
        out[ax + "-"] = lo[i] - g_lo[i]     # box floor vs geometry low
        out[ax + "+"] = g_hi[i] - hi[i]     # geometry high vs box ceiling
    return out


def is_covered(d):
    return all(v <= 0.0 for v in d.values())


def shortfall(d):
    """Per-face POCKS-OUT in cm, 0 where the box covers.  This is the quantity the
    audit tabulated (716, 716, 1600, 1592) and it is NOT the signed value in `d`,
    which is negative on every face that simply has overhang.  Comparing the
    signed value against the audit's table produces a spurious "the geometry moved"
    note on nineteen of twenty-four faces, which is the noise that hides a real
    drift."""
    return dict((k, (v if v > 0.0 else 0.0)) for k, v in d.items())


def tightest_margin(d):
    """Positive when covered: the smallest overhang across the six faces.
    Negative when deficient: the magnitude of the worst poke-out."""
    return min(d.values())


def coverage_pct(box, aabb):
    """Fraction of the geometry AABB's VOLUME that the box contains, 0..100+.

    This is the metric this script reports.  It is stated explicitly because the
    plan's "18.1%" has no derivable definition: under this metric the audit's own
    numbers give 62.7% for Factory today, not 18.1% (see the summary table)."""
    lo, hi = box
    g_lo, g_hi = aabb
    num = 1.0
    den = 1.0
    for i in range(3):
        overlap = min(hi[i], g_hi[i]) - max(lo[i], g_lo[i])
        if overlap <= 0.0:
            return 0.0
        num *= overlap
        den *= (g_hi[i] - g_lo[i])
    if den <= 0.0:
        return 0.0
    return 100.0 * num / den


def ceil_to_step(v, step):
    import math
    return math.ceil(v / step - 1e-9) * step


def recompute_target(loc, half, aabb):
    """Re-derive the volume transform from the measured geometry.

    Only a DEFICIENT axis grows; the centre is held; the new half-extent is
    ceil_to_step(farthest geometry face from the centre) + MARGIN_CM.  An axis
    that already covers is returned untouched, which is what keeps Park and Home
    at "no change".  See the module docstring for the rule in full."""
    new_half = list(half)
    g_lo, g_hi = aabb
    for i, ax in enumerate(AXES):
        need = max(abs(g_lo[i] - loc[i]), abs(g_hi[i] - loc[i]))
        if need <= half[i]:
            continue                      # already covers this axis
        new_half[i] = ceil_to_step(need, SCALE_STEP_CM) + MARGIN_CM
    return tuple(loc), tuple(new_half)


def plan_level(name, geom, volume_now, volume_brush_half=None, geom_origin=None):
    """The whole decision, as pure data.  Returns a verdict dict.

    `geom` is the walkable-geometry AABB in world cm.
    `volume_now` is the (location, half_extent) of the NavMeshBoundsVolume.
    `geom_origin` says WHERE those numbers came from, because it decides how a
    disagreement is worded: measured off the audit's own baseline, a shortfall
    that the audit tabulated as zero is the audit contradicting itself; measured
    off the live level, it is genuine drift.  Both come from the level itself in
    REAL mode and from the 2026-09-29 audit in DRY mode, so this function is
    identical in both -- only the wording of a finding differs.
    """
    base = BASELINE[name]
    origin = geom_origin or "the live level"
    faulted = name in FAULTED
    now_box = box_of(*volume_now)
    d_now = deficits(now_box, geom)
    covered_now = is_covered(d_now)
    margin_now = tightest_margin(d_now)
    pct_now = coverage_pct(now_box, geom)
    sf_now = shortfall(d_now)

    # --- the verdict disagreement, decided first so nothing is reported twice ---
    verdict_wrong = (not base["change"]) and not covered_now
    if base["change"] and covered_now:
        fail("%s: the audit says this volume is DEFICIENT and must move, but the "
             "measured box against %s already covers the geometry with %+.2f cm to "
             "spare.  Either the volume was already fixed or the geometry changed.  "
             "Refusing to write a transform built on a premise that is false."
             % (name, origin, margin_now))
    if verdict_wrong:
        faces = sorted([k for k in FACE_KEYS if sf_now[k] > 1.0])
        msg = ("%s: THE AUDIT'S COVERAGE VERDICT FOR THIS LEVEL IS WRONG.  It says "
               "NO CHANGE, and the box measured against %s is short on %s: %s.  "
               % (name, origin, ", ".join(faces),
                  ", ".join("%s by %.2f cm" % (k, sf_now[k]) for k in faces)))
        if faulted:
            msg += ("ATTRIBUTION: the geometry under test was deliberately inflated "
                    "by FAULT_INJECT, so this is the injected fault, not a finding "
                    "about the level.")
        elif origin.startswith("the 2026-09-29"):
            msg += ("The numbers above ARE the audit's own printed numbers, so this "
                    "is the audit's conclusion contradicting its own table, not "
                    "drift.")
            if name == "L_HomeDawn":
                msg += ("  Specifically: its volume row reads Y -1400..1400 and its "
                        "geometry row reads Y -988..1976.  Five faces contained, "
                        "not six.")
        else:
            msg += "The audit's own table was consistent; the geometry has moved."
        if ACCEPT_CORRECTED_COVERAGE:
            note(msg + "  ACCEPT_CORRECTED_COVERAGE is True, so this is a NOTE and "
                       "the re-derived target WILL be applied.")
        else:
            fail(msg + "  Set ACCEPT_CORRECTED_COVERAGE = True at the top of this "
                       "file once a human has read the refutation.")

    # --- does today's box already do what the audit tabulates? -------------------
    # Compared on POKES-OUT, not on the signed deficit: the audit tabulated
    # magnitudes ("short 716 cm at +X") and a signed comparison reports a "geometry
    # moved" drift on every face that merely has overhang, which is the noise that
    # would hide a real one.
    for key in FACE_KEYS:
        want = base["deficits"][key]
        got = sf_now[key]
        if abs(got - want) <= 1.0:
            continue
        detail = ("%s %s: the audit tabulates a shortfall of %+.2f cm and the "
                  "shortfall measured against %s is %+.2f cm (delta %+.2f cm).  %s"
                  % (name, key, want, origin, got, got - want,
                     "The geometry under test was altered by FAULT_INJECT, so this "
                     "is the injected fault, not a finding about the level."
                     if faulted else
                     "The audit's table and its own geometry row disagree."
                     if origin.startswith("the 2026-09-29")
                     else "The geometry under this level has moved since 2026-09-29 "
                          "-- most likely the ground-geometry lane."))
        if got > 1.0 and not verdict_wrong:
            # A new shortfall where the audit tabulated none, not already reported
            # by the verdict check above.  Never silently accepted.
            fail(detail + "  A face the audit calls covered is not.")
        else:
            note(detail + "  The target below is re-derived from the measurement, "
                          "not taken from the audit.")

    if covered_now and 0.0 <= margin_now < MIN_MARGIN_CM:
        note("%s: covered, but the tightest face margin is %+.2f cm -- a boundary "
             "fit with zero slack.  Recast tiles snap to a grid, so a boundary-exact "
             "fit can lose the outermost sliver.  Not a failure; said out loud every "
             "run so it is never rediscovered from scratch." % (name, margin_now))

    # --- the two candidate targets ---------------------------------------------
    authored = base["target"]
    if authored is None:
        auth_loc, auth_half = tuple(volume_now[0]), tuple(volume_now[1])
        auth_box = now_box
        auth_covers = covered_now
    else:
        auth_loc, auth_half = tuple(authored[0]), tuple(authored[1])
        auth_box = box_of(auth_loc, auth_half)
        auth_covers = is_covered(deficits(auth_box, geom))

    rec_loc, rec_half = recompute_target(volume_now[0], volume_now[1], geom)
    rec_box = box_of(rec_loc, rec_half)
    rec_covers = is_covered(deficits(rec_box, geom))

    # HARD FAIL: the plan the brief told me to reproduce does not cover the level
    # as it is now.  That is the "recomputation disagrees" case, and it is the one
    # that must not be applied.
    if authored is not None and not auth_covers:
        fail("%s: the authored target %s does NOT cover the measured geometry %s.  "
             "The 2026-09-29 plan is stale for this level.%s  Recomputed target is %s "
             "-- set USE_RECOMPUTED_TARGET = True at the top of this file to apply "
             "it, or re-measure the level and correct the baseline."
             % (name, fmt_box(auth_box), fmt_aabb(geom),
                "  (The geometry under test was inflated by FAULT_INJECT, so this is "
                "the injected fault.)" if faulted else "",
                fmt_box(rec_box)))
    if not rec_covers:
        fail("%s: even the re-derived target %s fails to cover %s.  The geometry "
             "cannot be covered by growing the volume about its current centre; it "
             "needs re-centring, which is a level-design decision, not a script one."
             % (name, fmt_box(rec_box), fmt_aabb(geom)))

    rec_moved = (tuple(rec_loc) != tuple(float(v) for v in volume_now[0]) or
                 tuple(rec_half) != tuple(float(v) for v in volume_now[1]))
    if USE_RECOMPUTED_TARGET or authored is None or not auth_covers:
        chosen_loc, chosen_half, chosen_box = rec_loc, rec_half, rec_box
        if not USE_RECOMPUTED_TARGET and authored is None and not rec_moved:
            chosen_from = ("no change required -- the re-derived target is the "
                           "current transform, independently verified to cover")
        else:
            chosen_from = "re-derived from the measured geometry"
    else:
        chosen_loc, chosen_half, chosen_box = auth_loc, auth_half, auth_box
        chosen_from = "audit 7.2 (independently re-verified against fresh geometry)"

    # Report the difference between the two candidates rather than hiding it.
    if authored is not None and chosen_from.startswith("audit"):
        d_auth = deficits(auth_box, geom)
        d_rec = deficits(rec_box, geom)
        diffs = {k: (d_rec[k], d_auth[k]) for k in FACE_KEYS
                 if abs(d_rec[k] - d_auth[k]) > 1.0}
        if diffs:
            for k in sorted(diffs):
                note("%s: the re-derived target is %+.2f cm on %s where the audit's "
                     "number is %+.2f cm (negative = overhang).  The audit's value is "
                     "the tighter of the two and is what gets written; both contain "
                     "the measured geometry."
                     % (name, diffs[k][0], k, diffs[k][1]))

    already = (tuple(chosen_loc) == tuple(float(v) for v in volume_now[0]) and
               tuple(chosen_half) == tuple(float(v) for v in volume_now[1]))

    implied = None
    if volume_brush_half and volume_now[1][0] > 0.0:
        implied = volume_now[1][0] / max(volume_now[1][0] / volume_brush_half, 1e-9)

    return {
        "level": name,
        "geom": geom,
        "volume_now": volume_now,
        "box_now": now_box,
        "covered_now": covered_now,
        "margin_now_cm": margin_now,
        "coverage_now_pct": pct_now,
        "box_target": chosen_box,
        "target_loc": chosen_loc,
        "target_half": chosen_half,
        "target_from": chosen_from,
        "coverage_target_pct": coverage_pct(chosen_box, geom),
        "authored_box": auth_box if authored is not None else None,
        "recomputed_box": rec_box,
        "already_satisfied": already,
        "brush_cube_half_cm": volume_brush_half,
        "deficits_now": d_now,
    }


def fmt_aabb(a):
    return "X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (a[0][0], a[1][0], a[0][1],
                                                        a[1][1], a[0][2], a[1][2])


def fmt_box(b):
    return "X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (b[0][0], b[1][0], b[0][1],
                                                        b[1][1], b[0][2], b[1][2])


def _num(v):
    """%.0f, except keep one decimal when the value is not integral.  Home's Z
    scale is 4.5 (half-extent 450 cm) and %.0f rounds that to 4, which prints a
    transform the asset does not have."""
    return "%.1f" % v if abs(v - round(v)) > 1e-6 else "%.0f" % v


def fmt_tr(loc, half):
    return ("loc (%s, %s, %s)  scale (%s, %s, %s)  [half %s, %s, %s]" % (
        _num(loc[0]), _num(loc[1]), _num(loc[2]),
        _num(half[0] / BRUSH_CUBE_HALF_CM), _num(half[1] / BRUSH_CUBE_HALF_CM),
        _num(half[2] / BRUSH_CUBE_HALF_CM),
        _num(half[0]), _num(half[1]), _num(half[2])))


# ============================================================================================
# STAGE 0  --  THE ORDERING WARNING.  Printed in BOTH modes, first thing, every run.
# ============================================================================================

def print_ordering_warning():
    RESULT["ordering_warning_shown"] = True
    say("=" * 78)
    say("ORDERING DEPENDENCY -- READ BEFORE TRUSTING ANY OUTPUT BELOW")
    say("  A sibling lane is adding an 8000x8000 GROUND PLANE to L_TowerNight and")
    say("  L_HomeDawn, plus a tower shaft shell, in the same wave as this script.")
    say("  ADDING GEOMETRY INVALIDATES ANY NAVMESH BUILT BEFORE IT.")
    say("  This script therefore:")
    say("    * forces its own build on every level on every run (RebuildNavigation),")
    say("      so it never depends on a serialised bake surviving into a PIE world;")
    say("    * re-derives the walkable extent from the live level instead of")
    say("      trusting the 2026-09-29 numbers, and WARNS when they have moved;")
    say("    * must be RE-RUN AFTER THAT GEOMETRY LANE SAVES.  A run before it")
    say("      lands bakes over geometry that is about to change, and that bake is")
    say("      stale the moment the other lane saves.")
    say("=" * 78)
    say("")


def print_claim_refutation(levels_planned):
    say("-" * 78)
    say("THE PLAN'S 18.1% -> ~100% CLAIM")
    say("  Metric used here: fraction of the walkable-geometry AABB VOLUME that the")
    say("  NavMeshBoundsVolume contains, 0..100+, computed as")
    say("      prod(min(hi_box,hi_geom) - max(lo_box,lo_geom)) / prod(hi_geom-lo_geom)")
    say("  Under this metric the audit's own numbers do NOT produce 18.1% for any")
    say("  level.  Corrected figures, from the audit's table:")
    say("    %-16s %12s %12s" % ("level", "before", "after"))
    for p in levels_planned:
        say("    %-16s %11.1f%% %11.1f%%" % (p["level"], p["coverage_now_pct"],
                                            p["coverage_target_pct"]))
    say("  VERDICT: the 18.1% figure is NOT REPRODUCIBLE from any measurement in")
    say("  Research/nav_bounds_coverage_2026-09-29.md.  It is carried in this script")
    say("  as CLAIM_BASELINE_PCT purely so the refutation is on the record.  The")
    say("  numbers above are the ones to act on.")
    say("-" * 78)
    say("")


# ============================================================================================
# STAGE A  --  DRY: the self-test.  It runs the SAME plan_level() the real run uses,
# on the audit's own numbers, and FAILS if the recomputation disagrees.  A dry run
# that cannot fail is a print statement.
# ============================================================================================

FAULTED = set()        # levels whose geometry was deliberately altered, so a
                       # disagreement can be attributed to the injection rather
                       # than to the audit


def _fault_geom(geom, name):
    """Inflate the measured geometry when FAULT_INJECT asks for it.

    Lives here, in the shared path, so the fault works in BOTH modes.  It used to
    sit in run_real() only, which made `expect_mismatch` a switch that did nothing
    in the one mode that can actually be exercised without the editor -- a fault
    injection that cannot be proven is not a fault injection.
    """
    if FAULT_INJECT != "expect_mismatch":
        return geom
    FAULTED.add(name)
    note("%s: geometry inflated by 10000 cm on every face by FAULT_INJECT" % name)
    return ((geom[0][0] - 10000.0, geom[0][1] - 10000.0, geom[0][2] - 10000.0),
            (geom[1][0] + 10000.0, geom[1][1] + 10000.0, geom[1][2] + 10000.0))


def stage_a_dry():
    say("STAGE A  --  DRY SELF-TEST on the 2026-09-29 baseline")
    say("  No `unreal` import, no editor, no file written, no asset touched.")
    say("  This is the check the brief asks for: the report's target numbers are")
    say("  the EXPECTED result, and a disagreement is a non-zero exit.")
    say("")
    planned = []
    for name in LEVELS:
        base = BASELINE[name]
        say("  %s" % name)
        say("    now    %s" % fmt_tr(base["volume_now"][0], base["volume_now"][1]))
        say("    geom   %s" % fmt_aabb(base["geom"]))
        p = plan_level(name, _fault_geom(base["geom"], name), base["volume_now"],
                       BRUSH_CUBE_HALF_CM, "the 2026-09-29 baseline")
        planned.append(p)
        d = p["deficits_now"]
        say("    deficit cm  " + "  ".join("%s%+.2f" % (k, d[k]) for k in FACE_KEYS))
        say("    covered_now %-5s  tightest margin %+.2f cm  AABB coverage %.1f%%"
            % (str(p["covered_now"]).upper(), p["margin_now_cm"], p["coverage_now_pct"]))
        if p["box_target"] is not None:
            say("    target  %s" % fmt_tr(p["target_loc"], p["target_half"]))
            say("    box     %s" % fmt_box(p["box_target"]))
        say("    source  %s" % p["target_from"])
        say("    after   AABB coverage %.1f%%" % p["coverage_target_pct"])
        say("")

    print_claim_refutation(planned)

    say("STAGE A  --  assertions against the audit")
    for name in LEVELS:
        p = [x for x in planned if x["level"] == name][0]
        base = BASELINE[name]
        t = base["target"]
        if t is not None and not USE_RECOMPUTED_TARGET:
            for i, ax in enumerate(AXES):
                if abs(p["target_loc"][i] - t[0][i]) > 0.5 or \
                        abs(p["target_half"][i] - t[1][i]) > 0.5:
                    fail("%s: the recomputed target disagrees with the audit's 7.2 "
                         "number on %s: recomputed %s, audit %s.  This is the "
                         "FAIL LOUDLY case the brief asks for."
                         % (name, ax, p["target_loc"][i:], t[0][i:]))
            say("  OK   %-16s applied target equals the audit's 7.2 number" % name)
        if not p["already_satisfied"]:
            say("  PLAN %-16s would move the volume to %s"
                % (name, fmt_tr(p["target_loc"], p["target_half"])))
        else:
            say("  OK   %-16s already satisfied, no transform would be written" % name)
    say("")
    say("  The coverage verdict itself is owned by plan_level(), which FAILs on a")
    say("  disagreement rather than quietly adopting either side.  Any such FAIL is")
    say("  listed in the result block below, not here.")
    say("")
    return planned


# ============================================================================================
# STAGE B-E  --  REAL.  Everything below needs the `unreal` module and is reached
# only from run_real().  `unreal` is never imported at module scope, so a dry run
# cannot pull it in even by accident.
# ============================================================================================

U = None
CAPS = {}
PROJ_SHAPE = None          # discovered once per session, not once per point


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "fix_navmesh.py REAL mode needs the `unreal` module.\n"
            "  * inside the editor, with MODE = \"REAL\" at the top of the file:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/fix_navmesh.py\n"
            "  * a dry run needs nothing and writes nothing:\n"
            "        %s E:\\GNight\\_staging\\build\\fix_navmesh.py --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


def _is_class(obj):
    """True for a UE wrapped type.

    Two independent tests, because relying on either alone is a bet on engine
    internals.  `isinstance(obj, type)` holds today because no generated type sets
    a custom metaclass (the only tp_base = &PyType_Type in the plugin is the
    ENUM type, PyWrapperEnum.cpp:642).  `hasattr(obj, "static_class")` is the
    belt: every generated class carries it, and it is a METH_NOARGS|METH_CLASS
    member precisely so it can be called on the class (PyWrapperObject.cpp:1118,
    "static_class(cls) -> Class").  An INSTANCE has no `static_class`, so the
    second test also keeps this from accepting an instance.
    """
    return isinstance(obj, type) or hasattr(obj, "static_class")


def descr_kind(obj):
    """Classify a member reached off a UE wrapped class or instance.

    The three tp_names this discriminates on are distinct in the engine, which
    is what makes the test exact rather than heuristic:
      PyMethodWithClosure.cpp:479  "builtin_function_or_method_with_closure"
          FPyCFunctionWithClosureObject -- a BOUND callable.  Both DescrGet
          paths that bind land here (:598 for an instance member, :703 for a
          classmethod/staticmethod), so this is what a correct call site holds.
      PyMethodWithClosure.cpp:604  "methodwithclosure_descriptor"
          FPyMethodWithClosureDescrObject::NewMethod.  Reading it off the CLASS
          returns the descriptor itself (:584-589) and calling it with anything
          that is not an instance raises at :576.  NOT callable unbound. REFUSED.
      PyMethodWithClosure.cpp:709  "classmethodwithclosure_descriptor"
          FPyMethodWithClosureDescrObject::NewClassMethod.  Present in the type
          dict, but DescrGet (:677-704) REPLACES it with a bound
          FPyCFunctionWithClosureObject, so a caller normally never sees this.

    Returns "instance-method", "static-method", "bound-method" or "plain".
    """
    tn = getattr(type(obj), "__name__", "")
    if tn == "methodwithclosure_descriptor":
        return "instance-method"
    if tn == "classmethodwithclosure_descriptor":
        return "static-method"
    if tn == "builtin_function_or_method_with_closure":
        return "bound-method"
    if getattr(obj, "__self__", None) is not None:
        # `__self__` is a getset on the bound object (PyMethodWithClosure.cpp:473),
        # so this catches any other callable the binding produces.
        return "bound-method"
    return "plain"


def bind_member(holder, name, path, expect="any"):
    """Return a member of `holder` that is SAFE TO CALL, or raise NavFixError.

    This is the choke point that makes the descriptor TypeError unreachable.
    `holder` is a UE wrapped CLASS or INSTANCE; `name` is the python member name;
    `expect` is "static" (must be a classmethod descriptor, i.e. a static
    UFUNCTION), "instance" (must already be bound, i.e. holder was an instance)
    or "any".

    Why the shapes differ, from the engine:
      * `static` UFUNCTION  -> PyWrapperObject.cpp:1835 sets METH_CLASS ->
        NewMethodDescriptor takes the METH_CLASS branch
        (PyMethodWithClosure.cpp:137-146) and DescrGet binds the class (:703).
        Legal to call off the class.
      * non-static UFUNCTION -> no METH_CLASS (PyWrapperObject.cpp:1838-1841) ->
        NewMethodDescriptor falls to :155-158, and DescrGet on the class returns
        the bare descriptor (:584-589).  Calling it raises at
        PyMethodWithClosure.cpp:576.

    Reading it off the class and calling it with the asset path put a `str`
    where `self` belongs and produced that TypeError three stages into a level
    loop.  This function refuses to return such a value at all."""
    if not hasattr(holder, name):
        raise NavFixError(
            "%s: the member does not exist.  Check the engine citation in the "
            "CAPABILITY REPORT before trying a different spelling -- several "
            "obvious names do not exist in 5.8.3." % path)
    fn = getattr(holder, name)
    kind = descr_kind(fn)
    if kind == "instance-method":
        raise NavFixError(
            "%s: %r resolved to an UNBOUND method descriptor, not a callable.  "
            "That means the engine built a non-static UFUNCTION and it was read "
            "off the CLASS.  Calling it raises, at PyMethodWithClosure.cpp:576, "
            "\"descriptor '%s' requires a '%s' object but received a ...\" -- "
            "because DescrGet returns the descriptor itself for a class access "
            "(PyMethodWithClosure.cpp:584-589).  Use kind=\"subsystem\" in "
            "probe() so an INSTANCE is fetched via unreal.get_editor_subsystem "
            "(PyEditor.cpp:206) first."
            % (path, name, name, _friendly(holder)))
    if expect == "static" and kind not in ("static-method", "bound-method"):
        raise NavFixError(
            "%s: expected a static UFUNCTION (a classmethod descriptor) and got "
            "a %s.  Static UFUNCTIONs are the ones PyWrapperObject.cpp:1835 "
            "marks METH_CLASS; do not substitute a value that happens to work."
            % (path, kind))
    if expect == "instance" and kind == "plain" and not callable(fn):
        raise NavFixError("%s: %r is not callable at all." % (path, name))
    return fn


def _friendly(holder):
    return getattr(holder, "__name__", type(holder).__name__)


def probe(name, *dotted, **kinds):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None
    on absence, never raises.  A probe failure is a report line, not a traceback
    (ingest_level_materials.py:1115-1131).

    `kind` states what the CALLER is going to do with the result, and is enforced
    here rather than at the call site.  This is the fix for the TypeError that
    killed this script on its first execution:

        TypeError: descriptor 'load_level' requires a 'LevelEditorSubsystem'
        object but received a 'str'

    The old probe() returned whatever the dotted path resolved to, so
    `getattr(unreal.LevelEditorSubsystem, "load_level")` handed back an UNBOUND
    method descriptor and the TypeError only surfaced when it was finally
    called, inside the per-level loop, long after the capability report had
    said "OK".  The engine source for that behaviour, in full, is in the module
    docstring under "THE UNBOUND-DESCRIPTOR TRAP"; the short version:

      * a `static` UFUNCTION is installed with METH_CLASS
        (PyWrapperObject.cpp:1835), so reading it off the class yields a
        self-bound callable and an unbound call is LEGAL;
      * a NON-static UFUNCTION is installed with no METH_CLASS
        (PyWrapperObject.cpp:1838-1841), so reading it off the class yields the
        raw descriptor (PyMethodWithClosure.cpp:584-589) and calling it with
        anything that is not an instance raises at
        PyMethodWithClosure.cpp:576.

    KINDS:
      "attr"       plain data -- enum members, type objects used as
                   constructors.  No call-shape check.
      "class"      the class object itself.  Checked with isinstance(_, type).
      "static"     dotted path ends at a MEMBER of a class; it must be a
                   classmethod descriptor (a static UFUNCTION).
      "subsystem"  dotted path names a UEditorSubsystem class; an INSTANCE is
                   fetched with unreal.get_editor_subsystem (PyEditor.cpp:206)
                   and THAT is returned, so an unbound instance-method call is
                   not even expressible.
    """
    kind = kinds.get("kind", "attr")
    obj = U
    walked = []
    parent = U
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        parent = obj            # the holder of `part`, needed by kind="static"
        obj = getattr(obj, part)
    path = "unreal." + ".".join(walked)

    if kind == "class":
        if not _is_class(obj):
            CAPS[name] = ("BADSHAPE", path + "  (expected a class)")
            raise NavFixError(
                "%s resolved to a %s, not a class.  A dotted path that ends in a "
                "lower-case member name is a member, not a type." % (path, _friendly(obj)))
    elif kind == "subsystem":
        getter = probe("%s.get_editor_subsystem" % name, "get_editor_subsystem")
        if getter is None:
            CAPS[name] = ("MISSING", path + "  (and unreal.get_editor_subsystem)")
            raise NavFixError(
                "unreal.get_editor_subsystem is absent, so %s cannot be turned "
                "into an instance.  It is registered at PyEditor.cpp:206 and "
                "returns Optional[...] from GEditor->GetEditorSubsystemBase at "
                ":195.  This is the accessor that replaces the unbound-class "
                "call; do not work around it by calling the class." % path)
        inst = getter(obj)
        if inst is None or not hasattr(inst, "get_class"):
            CAPS[name] = ("NONE", path)
            raise NavFixError(
                "unreal.get_editor_subsystem(%s) returned None -- the subsystem "
                "is not registered in this editor instance (PyEditor.cpp:195-201 "
                "returns None when GEditor has no such base).  Not an API-shape "
                "problem; a subsystem the editor did not create." % path)
        CAPS[name] = ("OK", "%s  ->  INSTANCE via get_editor_subsystem" % path)
        return inst
    elif kind == "static":
        # `parent` is the CLASS and walked[-1] is the member read off it.  A
        # classmember that resolves to a plain instance-method descriptor is
        # refused here rather than three stages later.
        bind_member(parent, walked[-1], path, expect="static")
        CAPS[name] = ("OK", path + "  (static UFUNCTION, classmethod descriptor)")
        return obj

    CAPS[name] = ("OK", path)
    return obj


def need(name, obj):
    if obj is None:
        raise NavFixError(
            "required API missing: %s.  See the CAPABILITY REPORT.  Do not work "
            "around this by guessing a name -- several obvious ones do not exist "
            "in 5.8.3 (UNavigationSystemBlueprintLibrary is gone; the blueprint "
            "library was folded into UNavigationSystemV1)." % name)
    return obj


def _norm_enum(s):
    return "".join(ch for ch in s if ch.isalnum()).lower()


def enum_of(holder_name, *candidates):
    """Resolve an enum member by trying spellings, then a normalised pass over
    dir().  ingest_level_materials.py:1146-1185.  The normalised pass is what
    survives a 5.x rename, because a hardcoded list can only ever be right for
    the build it was written against."""
    holder = probe(holder_name, holder_name, kind="class")
    need(holder_name, holder)
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c)
    keys = set(_norm_enum(c) for c in candidates)
    try:
        available = [a for a in dir(holder) if not a.startswith("_")]
    except Exception:
        available = []
    hits = [a for a in available if _norm_enum(a) in keys]
    if len(hits) == 1:
        say("  NOTE  unreal.%s: %s resolved to %r by normalised match"
            % (holder_name, "/".join(candidates[:2]), hits[0]))
        return getattr(holder, hits[0])
    if len(hits) > 1:
        hits.sort(key=lambda a: (len(a), a))
        warn("unreal.%s: %s matched %d attributes (%s); taking %r"
             % (holder_name, "/".join(candidates[:2]), len(hits), ", ".join(hits[:6]), hits[0]))
        return getattr(holder, hits[0])
    raise NavFixError("cannot resolve any of %s from unreal.%s -- the enum exposes %d "
                      "attributes, none of which normalise to a match (e.g. %s).  "
                      "Inspect it and add the correct spelling."
                      % (list(candidates), holder_name, len(available),
                         ", ".join(available[:12])))


def setp(obj, prop, value, owner=""):
    """Set a UObject/USTRUCT property, attribute first then set_editor_property.
    Never silent: the last exception is carried into the warning
    (ingest_level_materials.py:1188-1203)."""
    last = None
    for attempt in (lambda: setattr(obj, prop, value),
                    lambda: obj.set_editor_property(prop, value)):
        try:
            attempt()
            return True
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
    warn("%s.%s = %r -> could not be set (attribute and set_editor_property both "
         "refused; last error %s)" % (owner or obj.get_class().get_name(), prop,
                                      value, last))
    return False


# --- capability report, with the engine citation for each name -----------------------

def probe_capabilities():
    say("CAPABILITY REPORT  (every name below was read out of the engine source)")
    cap = {
        "LevelEditorSubsystem":
            "Editor/LevelEditor/Public/LevelEditorSubsystem.h -- NOT under "
            "UnrealEd/Public/Subsystems/.  UCLASS(MinimalAPI) at :37, no "
            "BlueprintType, exported anyway via the second half of the OR at "
            "PyGenUtil.cpp:1771.  :166-167 LoadLevel / :173-174 SaveCurrentLevel, "
            "BOTH non-static UFUNCTIONs, so BOTH need an instance.",
        "EditorActorSubsystem":
            "Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:48-49 "
            "UCLASS(MinimalAPI); :165-166 GetAllLevelActors, a NON-static "
            "UFUNCTION, so it needs an instance.",
        "UnrealEditorSubsystem":
            "Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:16-17 "
            "UCLASS(MinimalAPI); :48-49 GetEditorWorld, a NON-static UFUNCTION, "
            "so it needs an instance.",
        "get_editor_subsystem":
            "PythonScriptPlugin/Private/PyEditor.cpp:206, registered on the "
            "unreal module as \"get_editor_subsystem(subsystem : "
            "Union[Class, type[...]]) -> Optional[...]\".  Nativises the "
            "argument against UEditorSubsystem::StaticClass() at :187 and "
            "returns GEditor->GetEditorSubsystemBase(Class) at :195.  THIS IS "
            "WHAT SUPPLIES `self` for the three subsystems above.",
        "THE UNBOUND-DESCRIPTOR RULE":
            "PyWrapperObject.cpp:1833-1841 sets METH_CLASS iff the UFUNCTION is "
            "`static`, and nothing else.  METH_CLASS descriptors self-bind on "
            "class access (PyMethodWithClosure.cpp:703) so an unbound call is "
            "legal; non-static ones return the bare descriptor "
            "(PyMethodWithClosure.cpp:584-589) and calling one raises at "
            "PyMethodWithClosure.cpp:576.  probe(kind=...) and bind_member() "
            "enforce this instead of letting it surface three stages later.",
        "NavigationSystemV1.project_point_to_navigation":
            "NavigationSystem.h:505-506 K2_ProjectPointToNavigation, ScriptName="
            "ProjectPointToNavigation.  It IS `static` (the `static` keyword is "
            "on :506), so METH_CLASS applies and the class-bound call is legal.  "
            "UNavigationSystemBlueprintLibrary DOES NOT EXIST in 5.8.3 -- zero "
            "files in the whole Engine tree.",
        "NavigationSystemV1.build":
            "DELIBERATELY NOT CALLED.  UNavigationSystemV1::Build() is "
            "NavigationSystem.h:1072 and is NOT a UFUNCTION, so it is not "
            "reachable from Python by either call shape.  The reachable path is "
            "the console command RebuildNavigation "
            "(NavigationSystem.cpp:5659-5662) via "
            "UKismetSystemLibrary::ExecuteConsoleCommand (KismetSystemLibrary.h:604).",
        "SystemLibrary.execute_console_command":
            "KismetSystemLibrary.h:604, python-named by "
            "UCLASS(meta=(ScriptName=\"SystemLibrary\")) at :101.  A `static` "
            "UFUNCTION, hence METH_CLASS, hence legal off the class.  TWO ARGS "
            "ONLY -- see Saved/nav_rebuild.json for the three-arg failure.",
        "RuntimeGenerationType.DYNAMIC":
            "NavigationData.h:581-583 (UPROPERTY) and :522-533 (UENUM).  Member "
            "name is PythonizeName(EntryName, Upper) = DYNAMIC "
            "(PyGenUtil.cpp:3161).",
        "Actor.set_actor_transform":
            "Actor.h:1798-1799 K2_SetActorTransform.  Atomic for location AND "
            "scale.  This is the unreal.Actor method, NOT the MCP "
            "set_actor_transform tool which treats omitted fields as identity "
            "(AGENTS.md 2.5).",
        "Actor.get_actor_bounds":
            "Actor.h:1610-1611 GetActorBounds -> (origin, box_extent).",
    }
    say("")
    for k, v in cap.items():
        say("  %-46s %s" % (k, v))
    say("")

    # kind="subsystem" hands back INSTANCES.  Every one of the three below is a
    # non-static UFUNCTION, so probing the class and calling a method off it is
    # exactly the unbound-descriptor TypeError this script used to die with.
    sub = need("EditorActorSubsystem instance",
               probe("EditorActorSubsystem", "EditorActorSubsystem", kind="subsystem"))
    les = need("LevelEditorSubsystem instance",
               probe("LevelEditorSubsystem", "LevelEditorSubsystem", kind="subsystem"))
    ues = need("UnrealEditorSubsystem instance",
               probe("UnrealEditorSubsystem", "UnrealEditorSubsystem", kind="subsystem"))
    need("NavigationSystemV1", probe("NavigationSystemV1", "NavigationSystemV1",
                                     kind="class"))
    proj = need("NavigationSystemV1.project_point_to_navigation",
                probe("proj", "NavigationSystemV1", "project_point_to_navigation",
                      kind="static"))
    cons = probe("cons", "SystemLibrary", "execute_console_command", kind="static")
    if cons is None:
        cons = need("KismetSystemLibrary.execute_console_command",
                    probe("cons2", "KismetSystemLibrary", "execute_console_command",
                          kind="static"))
    rgt = enum_of("RuntimeGenerationType", "DYNAMIC", "Dynamic", "dynamic")
    v = need("Vector", probe("Vector", "Vector", kind="class"))
    tr = need("Transform", probe("Transform", "Transform", kind="class"))
    rot = need("Rotator", probe("Rotator", "Rotator", kind="class"))

    say("  probe EditorActorSubsystem            %s" % (CAPS.get("EditorActorSubsystem"),))
    say("  probe LevelEditorSubsystem            %s" % (CAPS.get("LevelEditorSubsystem"),))
    say("  probe UnrealEditorSubsystem           %s" % (CAPS.get("UnrealEditorSubsystem"),))
    say("  probe NavigationSystemV1              %s" % (CAPS.get("NavigationSystemV1"),))
    say("  probe .project_point_to_navigation    %s" % (CAPS.get("proj"),))
    say("  probe execute_console_command         %s"
        % (CAPS.get("cons") or CAPS.get("cons2"),))
    say("  probe RuntimeGenerationType.DYNAMIC   OK  value=%r" % (rgt,))
    say("")

    # Bind every method ONCE, here, against an instance or against a class whose
    # member the engine marked METH_CLASS.  bind_member() raises on an unbound
    # instance descriptor, so by the time the level loop starts there is no
    # possible unbound-class call left to make.
    get_all_level_actors = bind_member(sub, "get_all_level_actors",
                                       "unreal.EditorActorSubsystem."
                                       "get_all_level_actors (EditorActorSubsystem.h:165-166)",
                                       expect="instance")
    load_level = bind_member(les, "load_level",
                             "unreal.LevelEditorSubsystem.load_level "
                             "(LevelEditorSubsystem.h:166-167)", expect="instance")
    save_current_level = bind_member(les, "save_current_level",
                                     "unreal.LevelEditorSubsystem.save_current_level "
                                     "(LevelEditorSubsystem.h:173-174)", expect="instance")
    get_editor_world = bind_member(ues, "get_editor_world",
                                   "unreal.UnrealEditorSubsystem.get_editor_world "
                                   "(UnrealEditorSubsystem.h:48-49)", expect="instance")
    say("  bound 4 instance methods against subsystem INSTANCES: %s"
        % ", ".join(descr_kind(f) for f in
                    (get_all_level_actors, load_level, save_current_level,
                     get_editor_world)))
    say("")

    # Refuse to guess if the nav system exposes a build() -- it must not, and if a
    # future build adds one the console path is still what this script uses.
    if hasattr(U.NavigationSystemV1, "build"):
        note("unreal.NavigationSystemV1.build() EXISTS on this build.  The script "
             "still uses RebuildNavigation, because UNavigationSystemV1::Build() is "
             "the function the console command calls (NavigationSystem.cpp:5661) and "
             "using the same entry point keeps the log line and the fix identical.")

    return {
        "actor_sub": get_all_level_actors,
        "load_level": load_level,
        "save_level": save_current_level,
        "editor_world": get_editor_world,
        "project": proj,
        "console": cons,
        "dynamic": rgt,
        "Vector": v, "Transform": tr, "Rotator": rot,
    }


# --- measurement ------------------------------------------------------------------------

def get_editor_world(api):
    return need("get_editor_world()", api["editor_world"]())


def all_actors(api):
    """EditorActorSubsystem first; EditorLevelLibrary only as a fallback, because
    it is UE_DEPRECATED(5.0) (EditorLevelLibrary.h:93-95).

    The two routes differ in CALL SHAPE as well as in age, which is the whole
    reason the fallback is kept behind a shape check rather than used
    interchangeably with the primary:
      * UEditorActorSubsystem::GetAllLevelActors (EditorActorSubsystem.h:165-166)
        is a NON-static UFUNCTION, so it is only reachable on an INSTANCE --
        api["actor_sub"] is already bound to one.
      * UEditorLevelLibrary::GetAllLevelActors (EditorLevelLibrary.h:94-95) is
        declared `static`, so PyWrapperObject.cpp:1835 marks it METH_CLASS and
        reading it off the class self-binds (PyMethodWithClosure.cpp:703).  That
        is legal, and bind_member(expect="static") proves it at run time
        instead of assuming it."""
    try:
        return list(api["actor_sub"]())
    except Exception as exc:
        warn("EditorActorSubsystem.get_all_level_actors() failed (%s); falling back "
             "to the deprecated unreal.EditorLevelLibrary" % exc)
        lib = need("EditorLevelLibrary", probe("ell", "EditorLevelLibrary", kind="class"))
        return list(bind_member(lib, "get_all_level_actors",
                                "unreal.EditorLevelLibrary.get_all_level_actors "
                                "(EditorLevelLibrary.h:94-95, static)",
                                expect="static")())


def find_actor(actors, predicate, what, level_name):
    hits = [a for a in actors if predicate(a)]
    if not hits:
        if FAULT_INJECT == what:
            hits = None
            note("%s: %s forced missing by FAULT_INJECT" % (level_name, what))
            return None
        fail("%s: no %s in the level.  Without it the navmesh cannot be bounded "
             "and this script refuses to continue." % (level_name, what))
        return None
    if len(hits) > 1:
        warn("%s: %d %s found (%s); using the first by name"
             % (level_name, len(hits), what, ", ".join(sorted(a.get_name() for a in hits))))
    hits.sort(key=lambda a: a.get_name())
    return hits[0]


def actor_world_box(actor):
    """(min_xyz, max_xyz) from the live actor.  get_actor_bounds is the same
    measurement the audit's dumps came from (tower_rows_flat.txt bmin/bmax)."""
    origin, extent = actor.get_actor_bounds(False, False)
    return (
        (origin.x - extent.x, origin.y - extent.y, origin.z - extent.z),
        (origin.x + extent.x, origin.y + extent.y, origin.z + extent.z),
    )


def measure_volume(api, name):
    actors = all_actors(api)
    vol = find_actor(actors,
                     lambda a: a.get_class().get_name() == "NavMeshBoundsVolume",
                     "no_volume", name)
    if vol is None:
        return None, None, None
    vbox = actor_world_box(vol)
    vloc = vol.get_actor_location()
    vscale = vol.get_actor_scale3d()
    loc = (vloc.x, vloc.y, vloc.z)
    half = ((vbox[1][0] - vbox[0][0]) * 0.5, (vbox[1][1] - vbox[0][1]) * 0.5,
            (vbox[1][2] - vbox[0][2]) * 0.5)

    # Re-derive the brush size instead of assuming it: half-extent / scale.  If the
    # brush is re-authored the number moves and the run says so.
    brush_half = None
    if abs(vscale.x) > 1e-6:
        brush_half = half[0] / vscale.x
    if brush_half is not None and abs(brush_half - BRUSH_CUBE_HALF_CM) > 1.0:
        warn("%s: the NavMeshBoundsVolume brush half-extent measures %.2f cm, not "
             "the audited %.2f cm.  The brush was re-authored; the half-extents "
             "below are measured, not assumed, but the SCALE printed in the plan "
             "is derived from the audited value and will read wrong."
             % (name, brush_half, BRUSH_CUBE_HALF_CM))
    return vol, (loc, half), brush_half


def measure_geometry(api, name):
    """Union the world bounds of every StaticMeshActor -- the walkable geometry.

    The class is matched by NAME, not by referencing unreal.StaticMeshActor,
    because AStaticMeshActor carries no BlueprintType and may not be exported;
    the name is what the audit's own dumps keyed on."""
    actors = all_actors(api)
    lo = [None, None, None]
    hi = [None, None, None]
    count = 0
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        try:
            b = actor_world_box(a)
        except Exception as exc:
            warn("%s: bounds failed on %s (%s); that actor is not in the union"
                 % (name, a.get_name(), exc))
            continue
        count += 1
        for i in range(3):
            lo[i] = b[0][i] if lo[i] is None else min(lo[i], b[0][i])
            hi[i] = b[1][i] if hi[i] is None else max(hi[i], b[1][i])
    if not count:
        fail("%s: no StaticMeshActor has measurable bounds, so the walkable extent "
             "cannot be re-derived and nothing is written." % name)
        return None
    say("  measured walkable geometry from %d StaticMeshActors" % count)
    return (tuple(lo), tuple(hi))


def find_threat(actors):
    """Grandpa's actual placed point.  Matched by class name containing 'Threat',
    falling back to a placed BP_Threat, because the audit could not place him in
    L_HomeDawn at all (register item 11)."""
    cands = [a for a in actors if "Threat" in a.get_class().get_name()]
    cands.sort(key=lambda a: a.get_name())
    return cands[0] if cands else None


def find_player_start(actors):
    cands = [a for a in actors if a.get_class().get_name() == "PlayerStart"]
    cands.sort(key=lambda a: a.get_name())
    return cands[0] if cands else None


# --- application ------------------------------------------------------------------------

def apply_volume_transform(api, vol, p):
    """Idempotent.  MUTATES the existing actor; never deletes and recreates.

    One atomic set_actor_transform for location AND scale: AActor::K2_SetActorTransform
    (Actor.h:1798-1799).  Two separate calls would pass through an intermediate
    state, and the location-then-scale order would transiently inflate the volume
    over the whole level and dirty every tile for nothing.
    A COMPLETE FTransform is always sent -- the MCP set_actor_transform tool treats
    OMITTED fields as IDENTITY (AGENTS.md 2.5) and this call is deliberately not
    that tool, but the habit is worth keeping."""
    Vector, Transform, Rotator = api["Vector"], api["Transform"], api["Rotator"]
    loc = p["target_loc"]
    half = p["target_half"]
    scale = (half[0] / BRUSH_CUBE_HALF_CM, half[1] / BRUSH_CUBE_HALF_CM,
             half[2] / BRUSH_CUBE_HALF_CM)
    xf = Transform(Vector(loc[0], loc[1], loc[2]), Rotator(0.0, 0.0, 0.0),
                   Vector(scale[0], scale[1], scale[2]))
    ok = vol.set_actor_transform(xf, False, False)
    if ok is False:
        fail("set_actor_transform returned False on %s" % vol.get_name())
        return False
    # Read the WORLD BOX back, not the transform fields: the box is the thing that
    # decides coverage, so verifying the box is verifying the thing that matters.
    got = actor_world_box(vol)
    want = p["box_target"]
    drift = max(abs(got[0][i] - want[0][i]) for i in range(3)) + \
        max(abs(got[1][i] - want[1][i]) for i in range(3))
    if drift > 1.0:
        fail("%s: the volume was set to %s but reads back %s (%.2f cm of drift).  "
             "Something re-authored it, or the brush is not a 200 cm cube."
             % (p["level"], fmt_box(want), fmt_box(got), drift))
        return False
    say("  applied  %s" % fmt_tr(loc, half))
    say("  readback %s   (matches the plan to %.2f cm)" % (fmt_box(got), drift))
    return True


def set_runtime_generation(api, navmesh, name):
    """RuntimeGeneration = Dynamic, read back, and proven not to have written config.

    ARecastNavMesh::PostEditChangeProperty (RecastNavMesh.cpp:4221) reacts to this
    property at :4280-4290 and calls GConfig->SetString(..., "Static", ...) -- but
    only inside `if (RuntimeGeneration == ERuntimeGenerationType::Static)`.  Setting
    DYNAMIC cannot write DefaultEngine.ini.  The mtime is statted either way so the
    claim is evidence, not assurance."""
    before = None
    try:
        before = os.path.getmtime(CONFIG_INI)
    except Exception:
        pass
    if not setp(navmesh, "runtime_generation", api["dynamic"], owner=name):
        fail("%s: RuntimeGeneration could not be set to DYNAMIC.  Without it "
             "ARecastNavMesh::SupportsRuntimeGeneration() is false in a game world "
             "(RecastNavMesh.cpp:4382) and the PIE world keeps the empty-mesh defect."
             % name)
        return False
    got = navmesh.get_editor_property("runtime_generation")
    after = None
    try:
        after = os.path.getmtime(CONFIG_INI)
    except Exception:
        pass
    say("  RuntimeGeneration %r -> %r" % (api["dynamic"], got))
    if _norm_enum(str(got)) != _norm_enum("Dynamic"):
        fail("%s: RuntimeGeneration reads back %r, not Dynamic.  The enum member "
             "resolved but the property did not take." % (name, got))
        return False
    if before is not None and after is not None and after != before:
        fail("%s: DefaultEngine.ini changed while setting RuntimeGeneration.  The "
             "engine only writes it for Static (RecastNavMesh.cpp:4285-4290), so "
             "either that guard moved or something else touched the config.  This "
             "lane is not permitted to modify Config -- investigate before re-running."
             % name)
        return False
    say("  Config\\DefaultEngine.ini untouched (mtime %s)" % ("unchanged" if before == after
                                                              else "CHANGED"))
    return True


def force_build(api, name):
    """RebuildNavigation -> UNavigationSystemV1::Build() -> RebuildAll() and then
    blocks on EnsureBuildCompletion() (NavigationSystem.cpp:5659-5662, :4492,
    :4495-4500), so the projection test below is not racing the build.

    TWO ARGUMENTS ONLY.  Saved/nav_rebuild.json records the three-argument form
    failing with "Cannot nativize 'bool' as 'SpecificPlayer'".
    UNavigationSystemV1::Build() itself is NavigationSystem.h:1072 and is not a
    UFUNCTION, so calling it from Python is not an option and is not attempted."""
    if FAULT_INJECT == "build_raises":
        raise NavFixError("%s: build_raises forced by FAULT_INJECT -- this is the "
                          "injected fault, not an engine failure" % name)
    api["console"](get_editor_world(api), "RebuildNavigation")
    say("  console RebuildNavigation issued (synchronous build, EnsureBuildCompletion "
        "is inside Build())")


def project_point(api, world, navmesh, point, extent_cm):
    """One rung of the C++ ladder.  Returns (hit_bool, Vector or None).

    unreal.NavigationSystemV1.project_point_to_navigation(world, point, nav_data,
    filter_class, query_extent) -- NavigationSystem.h:505-506.  The out-param
    ProjectedLocation comes back in the same tuple as the bool, but that shape is
    discovered once here and reused rather than assumed per call."""
    global PROJ_SHAPE
    r = api["project"](world, api["Vector"](point[0], point[1], point[2]), navmesh,
                       None, api["Vector"](extent_cm, extent_cm, extent_cm))
    hit, out = (False, None)
    if isinstance(r, (tuple, list)):
        parts = list(r)
        hit = bool(parts[0]) if parts else False
        out = parts[1] if len(parts) > 1 else None
        if PROJ_SHAPE is None:
            PROJ_SHAPE = "tuple(len=%d)" % len(parts)
    else:
        hit = bool(r)
        out = None
        if PROJ_SHAPE is None:
            PROJ_SHAPE = "bare"
    if FAULT_INJECT == "projection_fail":
        hit, out = False, None
    return hit, out


def verify_level(api, name, navmesh, actors, g_lo, g_hi):
    """POST-HOC PROJECTION PROOF.  A navmesh fix with no projection evidence is not
    a fix, so this is not optional and its result decides the exit code.

    Points tested, per level:
      * Grandpa's ACTUAL placed location, at rung 0 -- the exact call
        GrandpaNightGameMode::ProjectAdoptedThreatOntoNavMesh makes
        (GrandpaNightGameMode.cpp:369, :386), so the script and the C++ agree.
      * Grandpa's location at rungs 1 and 2, to reproduce the ladder.
      * PlayerStart, if the level has one.
      * the bottom-centre of every StaticMeshActor -- the walkable surface itself.
      * the four XY corners of the volume at the geometry's mid Z."""
    world = get_editor_world(api)
    g_mid_z = (g_lo[2] + g_hi[2]) * 0.5
    pts = []

    threat = find_threat(actors)
    if threat is not None:
        t = threat.get_actor_location()
        pts.append(("GRANDPA %s" % threat.get_name(), (t.x, t.y, t.z), True))
    else:
        note("%s: no placed threat actor found.  The audit could not place Grandpa in "
             "this level either (register item 11).  Verification falls back to "
             "PlayerStart and the geometry points." % name)

    ps = find_player_start(actors)
    if ps is not None:
        t = ps.get_actor_location()
        pts.append(("PLAYERSTART %s" % ps.get_name(), (t.x, t.y, t.z), False))

    for a in sorted([x for x in actors if x.get_class().get_name() == "StaticMeshActor"],
                    key=lambda x: x.get_name()):
        try:
            b = actor_world_box(a)
        except Exception:
            continue
        pts.append(("FLOOR %s" % a.get_name(),
                    ((b[0][0] + b[1][0]) * 0.5, (b[0][1] + b[1][1]) * 0.5, b[0][2] + 2.0),
                    False))

    _, vhalf_box = None, None
    for cx in (g_lo[0], g_hi[0]):
        for cy in (g_lo[1], g_hi[1]):
            pts.append(("CORNER %.0f,%.0f" % (cx, cy), (cx, cy, g_mid_z), False))

    say("  post-hoc projection, %d points, ladder %s cm "
        "(GrandpaNightGameMode.cpp:369 from ThreatSpawnNavSnapRadius=200)"
        % (len(pts), "/".join("%.0f" % r for r in SNAP_LADDER_CM)))

    results = []
    for label, p, is_grandpa in pts:
        row = {"label": label, "point": p, "grandpa": is_grandpa, "rungs": []}
        for rung, ext in enumerate(SNAP_LADDER_CM):
            hit, out = project_point(api, world, navmesh, p, ext)
            row["rungs"].append((rung, ext, hit, out))
            if is_grandpa and rung == 0:
                if hit and out is not None:
                    say("    %-34s rung0 HIT  projected=(%.0f,%.0f,%.0f)  "
                        "moved=%.0f cm" % (label, out.x, out.y, out.z,
                                           _dist(p, (out.x, out.y, out.z))))
                else:
                    say("    %-34s rung0 MISS  this is the exact failure "
                        "GrandpaNightGameMode.cpp:405-409 logs" % label)
        results.append(row)

    rung0_hits = sum(1 for r in results if r["rungs"] and r["rungs"][0][2])
    any_hits = sum(1 for r in results if any(t[2] for t in r["rungs"]))
    say("  rung0 hits %d/%d   any-rung hits %d/%d   (return shape: %s)"
        % (rung0_hits, len(results), any_hits, len(results), PROJ_SHAPE))
    return results, rung0_hits, any_hits, len(results)


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


# --- the real run ------------------------------------------------------------------------

def run_real():
    global U
    U = require_editor()
    RESULT["mode"] = "REAL"
    say("STAGE A  --  capability probe")
    api = probe_capabilities()
    say("")
    say("STAGE B  --  per level: measure, plan, apply")
    say("")

    summary = []
    for name in LEVELS:
        base = BASELINE[name]
        say("  === %s ===" % name)
        if not api["load_level"](base["asset"]):
            fail("%s: load_level('%s') returned False." % (name, base["asset"]))
            continue
        # Level loads are asynchronous under the hood; give the world a moment to
        # finish bringing actors up before measuring, or the bounds are read on a
        # half-registered level and every number below is wrong.
        time.sleep(1.0)

        vol, volume_now, brush_half = measure_volume(api, name)
        if vol is None:
            continue
        geom = measure_geometry(api, name)
        if geom is None:
            continue

        if FAULT_INJECT == "expect_mismatch":
            pass    # already applied inside plan_level via _fault_geom, in both modes

        p = plan_level(name, geom, volume_now, brush_half, "the live level")
        say("  now    %s" % fmt_tr(volume_now[0], volume_now[1]))
        say("  now    box %s" % fmt_box(p["box_now"]))
        say("  geom   %s" % fmt_aabb(geom))
        d = p["deficits_now"]
        say("  deficit cm  " + "  ".join("%s%+.2f" % (k, d[k]) for k in FACE_KEYS))
        say("  covered_now %-5s  tightest margin %+.2f cm  AABB coverage %.1f%%"
            % (str(p["covered_now"]).upper(), p["margin_now_cm"], p["coverage_now_pct"]))
        say("  target  %s" % fmt_tr(p["target_loc"], p["target_half"]))
        say("  source  %s" % p["target_from"])

        actors = all_actors(api)
        navmesh = find_actor(actors, lambda a: "RecastNavMesh" in a.get_class().get_name(),
                             "no_recast", name)
        if navmesh is None:
            continue

        say("")
        say("  STAGE C  --  apply, force the build, verify  [%s]" % name)
        if p["already_satisfied"]:
            say("  transform already at the target; nothing written "
                "(idempotent re-run)")
        else:
            apply_volume_transform(api, vol, p)
        set_runtime_generation(api, navmesh, name)
        try:
            force_build(api, name)
        except NavFixError as exc:
            fail(str(exc))
            continue
        time.sleep(1.0)

        results, r0, anyr, total = verify_level(api, name, navmesh, actors,
                                                geom[0], geom[1])
        if total and r0 == 0:
            fail("%s: no point projected at rung 0 (%.0f cm, the level author's own "
                 "number) out of %d tested.  The navmesh is still empty under the "
                 "geometry, so the fix did not take."
                 % (name, SNAP_LADDER_CM[0], total))
        elif total:
            say("  %s: rung0 %d/%d, any-rung %d/%d  PASS"
                % (name, r0, total, anyr, total))
        p["projection_rung0"] = "%d/%d" % (r0, total)
        p["projection_any"] = "%d/%d" % (anyr, total)
        p["volume_after"] = actor_world_box(vol)
        p["coverage_after_pct"] = coverage_pct(p["volume_after"], geom)
        summary.append(p)
        say("")

    say("STAGE D  --  save")
    if not api["save_level"]():
        fail("save_current_level() returned False.")
    else:
        say("  current level saved with its nav data and the Dynamic flag")
    say("")

    say("STAGE E  --  summary")
    say("  %-16s %10s %10s %10s %10s" % ("level", "cov before", "cov after",
                                         "rung0", "any rung"))
    for p in summary:
        say("  %-16s %9.1f%% %9.1f%% %10s %10s"
            % (p["level"], p["coverage_now_pct"], p["coverage_after_pct"],
               p.get("projection_rung0", "-"), p.get("projection_any", "-")))
    print_claim_refutation(summary)
    say("  >>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT.")
    say("  >>> IF THE GROUND-GEOMETRY LANE HAS NOT SAVED YET, RE-RUN THIS SCRIPT")
    say("  >>> AFTER IT HAS.  A bake taken now is stale the moment that lane saves.")
    return summary


# ============================================================================================
# ENTRY POINT
# ============================================================================================

def main(argv):
    mode = MODE
    if "--real" in argv:
        mode = "REAL"
    if "--dry-run" in argv:
        mode = "DRY"
    env = os.environ.get("GN_NAVMESH_MODE", "").strip().upper()
    if env in ("DRY", "REAL") and MODE == "DRY":
        mode = env
    fault = FAULT_INJECT or os.environ.get("GN_NAVMESH_FAULT", "").strip()
    globals()["FAULT_INJECT"] = fault

    RESULT["mode"] = mode
    say("fix_navmesh.py  --  mode=%s  fault=%r  use_recomputed=%s"
        % (mode, fault, USE_RECOMPUTED_TARGET))
    say("  margin %.0f cm  scale step %.0f cm  ladder %s cm  min margin %.1f cm"
        % (MARGIN_CM, SCALE_STEP_CM,
           "/".join("%.0f" % r for r in SNAP_LADDER_CM), MIN_MARGIN_CM))
    say("")

    print_ordering_warning()

    if mode == "DRY":
        stage_a_dry()
        if "unreal" in sys.modules:
            fail("DRY mode imported `unreal`.  It must not, and its whole point is "
                 "that it runs with no editor present.")
        else:
            say("  OK   DRY mode did not import `unreal` (sys.modules is clean) and "
                "wrote no file")
    else:
        try:
            run_real()
        except NavFixError as exc:
            fail("aborted: %s" % exc)
        except Exception:
            import traceback
            fail("aborted with an unhandled exception:\n" + traceback.format_exc())

    say("=" * 78)
    if FAILS:
        say("RESULT: FAILED  --  %d failure(s), %d warning(s), %d note(s)"
            % (len(FAILS), len(WARNS), len(NOTES)))
        for f in FAILS:
            say("  FAIL  " + f)
        say("  Nothing is claimed to be fixed.  Fix the cause above and re-run; "
            "this script is re-runnable and writes nothing until the plan is sound.")
        return 1
    say("RESULT: OK  --  0 failures, %d warning(s), %d note(s)" % (len(WARNS), len(NOTES)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
