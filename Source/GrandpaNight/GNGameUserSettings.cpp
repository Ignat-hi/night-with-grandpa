// Night with Grandpa — graphics settings implementation.
//
// ---------------------------------------------------------------------------
// VERIFICATION RULE FOR THIS FILE
// ---------------------------------------------------------------------------
// Every cvar written below was checked against the INSTALLED source tree — the
// 5.8.3 tree when most of this file was written, and the 5.9 Preview 2 tree
// (E:\fortnite\UE_5.9) for every citation touched by the 2026-12 migration —
// and the INSTALLED NVIDIA plugin source, by locating its REGISTRATION SITE
// and reading the declared type plus the last EConsoleVariableFlags argument.
// ⚠ An UNMARKED line number below is historical until it is re-read: two truth
// passes have now found wrong pointers that read exactly like evidence. Two
// oracles, and the first one is the only one that counts:
//
//  1. Registration site in Engine/Source/**\Private\*.cpp or
//     Plugins/<Name>/Source/**\Private\*.cpp. No hit = invented, and an
//     invented cvar is a silent no-op.
//
//  2. A LIVE registry query — EditorToolset.EditorAppToolset.SearchCVars, or
//     the editor console. This is the only oracle that can prove a cvar is
//     registered in THIS running process. Config/*.ini is not an oracle at
//     all: it only lists cvars Epic chose to write a value for, so absence
//     from it proves nothing.
//
// ⛔ A BOOT LOG IS NOT AN ORACLE, IN EITHER DIRECTION.
//   Research/FOR_RESEARCHER.md F1 / REFUTED-1 settled this from source:
//   `deferred - dummy variable created` (ConfigUtilities.cpp:424) means only
//   "not yet registered when the ini was parsed" — the value AND its SetBy
//   priority are held by a dummy and transferred at real registration
//   (ConsoleManager.cpp:3326-3346). And `Set CVar` is logged only ON CHANGE
//   (ConfigUtilities.cpp:388, gated on bChanged), so its absence means
//   nothing either. An earlier revision of this file drew its central
//   conclusion ("the DLSS plugin is not installed") from log scanning. It was
//   wrong, and it is the reason this section now exists.
//
// ---------------------------------------------------------------------------
// Enums referenced here, quoted from the installed headers
// ---------------------------------------------------------------------------
//   EDynamicGlobalIlluminationMethod  EngineTypes.h:450  {None=0,Lumen=1,ScreenSpace=2,Plugin=3}
//   EReflectionMethod                 EngineTypes.h:470  {None=0,Lumen=1,ScreenSpace=2}
//   EShadowMapMethod                  EngineTypes.h:487  {ShadowMaps=0,VirtualShadowMaps=1}
//   EAntiAliasingMethod               SceneUtils.h:45-53 {None=0,FXAA=1,TemporalAA=2,MSAA=3,TSR=4,SMAA=5}
// The first two carry the comment "Note: Must match r.<cvar>, this is used in
// URendererSettings" — the engine's own guarantee that the two must agree. Those
// three comments are at :450, :470 and :487, each immediately above its enum;
// they were quoted here as :452/:472/:489, which was off by two.
//
// ⚠ EAntiAliasingMethod has NO DLSS member in 5.8 or 5.9 — the enum was
// re-read this pass at the installed tree's SceneUtils.h:44-53. Nobody may
// ever write 6.
// Two independent confirmations, both opened 2026-09-26: the enum itself at
// Engine/Source/Runtime/Engine/Public/SceneUtils.h:45-53 (note this is the
// ENGINE module's Public folder, not the Renderer's), and the cvar's own help
// text at Runtime/Engine/Private/SceneView.cpp:239-245, which enumerates the
// accepted values verbatim and ends at "5: Subpixel Morphological Anti-Aliasing
// (SMAA)".
//   DLSS is an overlay that installs itself as the ViewFamily's
//   ITemporalUpscaler (DLSSUpscaler.cpp:1345-1347) and forces AAM_TSR onto the
//   view (DLSSUpscalerModularFeature.cpp:300-302, "The TSR is required for the
//   DLSS"), so the engine-side value is not the switch in either direction.
//
// ---------------------------------------------------------------------------
// ⚠ READ-ONLY CVARS — WHY FOUR WRITES WERE REMOVED, NOT FIXED
// ---------------------------------------------------------------------------
// These four are registered ECVF_ReadOnly. IConsoleManager refuses a read-only
// cvar in ProcessUserConsoleInput (ConsoleManager.cpp:3221-3224), so the
// previous GEngine->Exec writes were not "weak" — they were REFUSED, and the
// boot log carries four errors per apply:
//
//   Error: r.PathTracing is read only!
//   Error: r.RayTracing is read only!
//   Error: r.RayTracing.EnableOnDemand is read only!
//   Error: r.Nanite.ProjectEnabled is read only!
//
//   r.RayTracing                     DeferredShadingRenderer.cpp:278
//   r.PathTracing                    PathTracing.cpp:8
//   r.RayTracing.EnableOnDemand      RenderUtils.cpp:49
//   r.Nanite.ProjectEnabled          RenderUtils.cpp:33
//
// All four re-verified 2026-09-26 by opening the registration statements and
// reading the flags argument; the previous line numbers in this table were off
// by up to six. Research/FOR_RESEARCHER.md is explicit that a file:line in any
// project document is a hypothesis until the file is opened, so these are
// re-checked rather than inherited.
//
// They stay off. Writing them from C++ would "work" — CanChange only compares
// priority and never consults ECVF_ReadOnly — but that is exactly the untested
// path this project forbids, and r.Nanite.ProjectEnabled's own comment
// (RenderUtils.cpp:30) says changing it recompiles shader permutations. The
// only legitimate setter for all four is a boot-time source, i.e. an ini or a
// device profile, because the ini path calls IConsoleVariable::Set directly
// (ConfigUtilities.cpp:365) without the read-only test.
//
// CONSEQUENCE THE MENU MUST HONOUR: EGN_GIMode::PathTracing and EGN_QualityTier
// ::Ultra both request r.PathTracing=1 and cannot get it. IsPathTracingAvailable()
// exists so the menu can grey that row instead of lying about it.
//
// ---------------------------------------------------------------------------
// SET-BY PRECEDENCE — WHY WRITES GO IN AT ECVF_SetByGameSetting
// ---------------------------------------------------------------------------
// IConsoleManager.h:155-187, Epic's own comment at :152: "The ECVF_SetBy flags
// are sorted in override order (weak to strong)". Weak to strong:
//
//   Constructor 00 < Scalability 02 < GameSetting 03 < ProjectSetting 04
//   < SystemSettingsIni 05 < PluginLow 06 < DeviceProfile 07 < PluginHigh 08
//   < GameOverride 09 < ConsoleVariablesIni 0A < Hotfix 0B < Preview 0C
//   < Commandline 0D < Code 0E < Temp 0F < Console 10
//
// GEngine->Exec routes to ProcessUserConsoleInput (UnrealEngine.cpp:5724), which
// sets at ECVF_SetByConsole — 0x10, the STRONGEST value in the enum. That is
// the original bug: the first apply pinned the value and nothing, including the
// menu, could ever move it again. CanChange is ConsoleManager.cpp:275-312.
//
// This file writes at ECVF_SetByGameSetting (0x03) for everything except the
// AA/DLSS surface, and that surface escalates to ECVF_SetByCode (0x0E) once the
// player owns it. 0x03 is what the engine itself uses for a user preference —
// GameUserSettings.cpp:439 (frame rate mode), :529 (VSync), :810 (HDR output).
//
// ECVF_SetByGameOverride (0x09) would outrank the ini and a device profile too,
// and it is still rejected: a whole-source search of Engine/Source finds exactly
// ONE occurrence of that identifier — its own declaration at
// IConsoleManager.h:173 — and zero call sites. It is declared and never used, so
// building on it would be inventing a mechanism. 0x0E is not: it is the DEFAULT
// argument of IConsoleVariable::Set (IConsoleManager.h:766) and the engine's own
// label for "C++ decided this" (UnrealClient.cpp:1674, GameViewportClient.cpp:
// 1644), and Epic's own game-settings class escalates to it for exactly this
// reason, selecting by provenance at GameUserSettings.cpp:1174:
//   CVarHDROutputEnabled->Set(1, bFromUserSettings ? ECVF_SetByGameSetting
//                                                   : ECVF_SetByCode);
//
// ⚠ 0x03 LOSES to three things, and this project uses all three.
// That is the correct semantics for a preference — deleting a shipped ini line
// must reveal the player's choice again — but it means Config work is REQUIRED
// alongside this change, and until that work is done the affected toggles are
// dead, silently. Hence the read-back verification below, which turns a silent
// no-op into an observable one instead of pretending the write landed.
//
//   0x04  URendererSettings. RendererSettings.cpp:300 applies this class's config
//         properties with CVar->Set(..., ECVF_SetByProjectSetting), i.e. 0x04 —
//         STRONGER than the 0x03 used here. The five keys it used to pin in
//         Config/DefaultEngine.ini [/Script/Engine.RendererSettings] were all
//         REMOVED on 2026-09-26 and the removals are recorded in place there
//         (r.DynamicGlobalIlluminationMethod, r.ReflectionMethod,
//         r.MegaLights.EnableForProject, r.RayTracing.Shadows,
//         r.Shadow.Virtual.Enable), so this is no longer a live blocker for
//         them. The LAST survivor, r.Lumen.HardwareRayTracing.LightingMode=0,
//         was removed from that section on 2026-09-27 — the removal and its
//         proof are recorded in place at Config/DefaultEngine.ini:130-133 —
//         so ZERO 0x04 pins on a cvar this class owns remain. ⛔ The earlier
//         text here cited "DefaultEngine.ini:128" for that key, and :128 has
//         been the explanatory comment since the removal: a pointer that lands
//         on a comment reads as confirmation and is how this survived a round.
//
//   0x05  [SystemSettings] — the section header is DefaultEngine.ini:386 in the
//         current file. RESOLVED FOR THE AA/DLSS SURFACE on 2026-09-27; see the
//         DLSS PRECEDENCE block below. What the section still pins that this
//         class writes (re-measured 2026-12-07, every line opened, not inherited):
//           DefaultEngine.ini:387  r.AntiAliasingMethod=4
//           DefaultEngine.ini:480  r.NGX.DLSS.Enable=1
//           DefaultEngine.ini:490  r.NGX.DLSS.Preset=12
//           DefaultEngine.ini:495  r.NGX.DLSSRR.Preset=6
//           DefaultEngine.ini:497  r.NGX.DLSS.DenoiserMode=1
//           DefaultEngine.ini:498  r.NGX.DLSS.BuiltInDenoiserOverride=0
//         All of those are now written at 0x0E once the player owns them, and
//         left entirely alone until then. ⛔ The old list here was
//         :324/:418/:428/:433/:435/:436 — every one of them wrong, and :324 is
//         r.Substrate=True.
//
//   0x07  DefaultDeviceProfiles.ini [Windows_D3D12] pins r.RayTracing=1,
//         r.RayTracing.Shadows=1, r.Nanite.ProjectEnabled=1,
//         r.Shadow.Virtual.Enable=1, r.AntiAliasingMethod=4 (:296),
//         r.MSAACount=2. Research/FOR_RESEARCHER.md F23 confirms these are HARD
//         pins. Consequence worth stating: with r.AntiAliasingMethod pinned to 4,
//         the Off and TAA rows of the AA menu cannot take effect either — which
//         the 0x0E escalation above now fixes for the AA row, and which
//         SetGNCVarInt reports rather than swallows for everything else.
//
// ---------------------------------------------------------------------------
// DLSS PRECEDENCE — WHY THE ini VALUES STAY AND THE OVERRIDE MOVES
// ---------------------------------------------------------------------------
// The full audit, with the options evaluated and the PIE recipe, is
// _staging/build/DLSS_PRECEDENCE.md. The short version, because this file's
// whole doctrine is that a claim without a file:line is a hypothesis:
//
// THE MEASURED DEFECT. Config/DefaultEngine.ini expresses the project's shipped
// DLSS default in [SystemSettings], and SystemSettings.cpp:80 applies every key
// in that section at ECVF_SetBySystemSettingsIni (0x05). The class wrote at
// ECVF_SetByGameSetting (0x03). 0x03 < 0x05, so the menu lost every time. Not
// inferred — NightWithGrandpa.log:2525, from a session whose persisted config
// had AAMode=DLSSQuality:
//   GN settings: 'r.NGX.DLSS.Preset' did not take - requested 0, effective 12
//
// THE SECOND HALF, WHICH NO LOG LINE SHOWS. There was no code path anywhere in
// the project that wrote r.NGX.DLSS.Enable=0. TryApplyDLSSUpscaler returned false
// for a non-DLSS row and wrote nothing, so selecting TSR left DLSS running.
// Precedence was not even the binding constraint there; the missing write was.
//
// WHY THE ini VALUES ARE UNCHANGED. r.NGX.DLSS.Preset=12 (Ultra Performance),
// r.NGX.DLSSRR.Preset=6 (F / default RR2 model) and DenoiserMode=1 (DLSSRR) are
// the project's proven-good shipped default, and the task is explicit that a
// player who never opens the menu must keep getting exactly that. They are
// log-verified: NightWithGrandpa.log:647-654 records the ini pass setting all of
// them, and :2813 records "DLSS-SR=1 DLSS-RR=1" as the result. Moving the values
// into C++ would also have reversed this class's own argued position that
// r.NGX.DLSS.Preset should be 0 (the EDLSSPreset block below). That position
// has since been REFUTED and the value is now pinned to L(12) by the writer —
// see the EDLSSPreset block — so the two are no longer in tension. The values
// stay in the ini and only the OVERRIDE AUTHORITY moves.
//
// WHY THERE IS NO LOWER ini SECTION TO FALL BACK TO. The whole ladder is listed
// above. Below the game's 0x03 there is exactly one ini-reachable rung,
// ECVF_SetByScalability (0x02) via DefaultScalability.ini's [Group@N] sections,
// and ConfigUtilities.cpp:337-346 refuses any entry whose target cvar carries
// neither ECVF_Scalability nor ECVF_ScalabilityGroup:
//   ensureMsgf(false, "Scalability.ini can only set ECVF_Scalability console
//   variables ('%s'='%s' is ignored)")
// Not one DLSS cvar carries it. The flags are ECVF_RenderThreadSafe
// (r.NGX.DLSS.Enable :40-45, .DenoiserMode :135-141) or ECVF_Default
// (r.Streamline.DLSSG.Enable StreamlineCore/Private/StreamlineDLSSG.cpp:45-53) —
// re-read at the registration sites for this change, not inherited from
// DefaultDeviceProfiles.ini's audit table. So moving the lines to a weaker ini
// section is not a choice, it is impossible without editing the plugin.
//
// WHY r.Streamline.DLSSG.* IS NOT PART OF THIS. The audit flagged it as possibly
// affected and it is not. UStreamlineLibraryDLSSG::SetDLSSGMode writes those
// cvars with SetWithCurrentPriority (StreamlineLibraryDLSSG.cpp:281, :287), and
// SetWithCurrentPriority reads back the cvar's CURRENT priority and reuses it
// (IConsoleManager.h:772-787, FSetContext::EPriorityMode::ReplaceCurrent) with
// MaxPriority = ECVF_SetByConsole. So the FG path already wins at the ini's own
// 0x05 and no escalation is needed or wanted — the class owns the FG MODE, and
// DefaultEngine.ini:531/:538/:542 stay exactly as they are (re-measured
// 2026-12-07; the ":469/:476/:480" this cited are three unrelated lines).
//
// ---------------------------------------------------------------------------
// DIVISION OF LABOUR WITH DefaultScalability.ini / DefaultDeviceProfiles.ini
// ---------------------------------------------------------------------------
// The ini files own every cvar that lives inside an sg.* scalability group.
// This C++ only:
//
//   * SELECTS the group level via SetOverallScalabilityLevel() (the tier), and
//   * writes the cvars that are NOT sg-driven — the project-level feature
//     switches and the RT master flags:
//
//       r.AntiAliasingMethod                 <- C++ owned. sg.AntiAliasingQuality
//                                              only drives TSR/FXAA *internals*.
//       r.DynamicGlobalIlluminationMethod    <- C++ owned (project switch).
//       r.ReflectionMethod                   <- C++ owned (project switch).
//       r.Shadow.Virtual.Enable              <- C++ owned (project switch).
//       r.RayTracing.Shadows                 <- C++ owned.
//       r.MegaLights.EnableForProject, .HardwareRayTracing
//       r.Lumen.HardwareRayTracing, .LightingMode, .TraceMeshSDFs.Allow
//       r.Streaming.PoolSize (tier-sized only), r.Streaming.LimitPoolSizeToVRAM
//
//       5.9 removed r.MegaLights.SoftwareRayTracing.Allow and the per-feature
//       r.Lumen.Reflections.HardwareRayTracing — this class no longer writes
//       either, because writing an unregistered cvar is a silent refusal that
//       poisons DidLastApplyTakeEffect() for every commit.
//
//   r.Lumen.Reflections.Allow is written here too, but it is ECVF_Scalability
//   (LumenReflections.cpp:22), so the ini may also drive it; GameSetting 0x03
//   outranks Scalability 0x02 and the class wins, which is the intended order.
//
// Anything owned by sg.* must NOT be hardcoded here or the ini and the menu
// will fight each other. The ini agent owns, for example,
// r.Lumen.DiffuseIndirect.Allow and r.Lumen.FinalGatherMethod
// (sg.GlobalIlluminationQuality@N), and the VSM page/MegaLights sample counts
// (sg.ShadowQuality@N).
//
// ⚠ The sg.* interlock: ConfigUtilities.cpp:337-346 drops any scalability entry
// whose target cvar carries neither ECVF_Scalability nor ECVF_ScalabilityGroup.
// It is NOT silent, contrary to what this comment used to say — it emits
// ensureMsgf(false, "Scalability.ini can only set ECVF_Scalability console
// variables ('%s'='%s' is ignored)") plus a UE_LOGF(LogConfig, Log, ...) at
// :342-343. ensureMsgf compiles out when DO_CHECK=0, so the defect is loud in
// the editor and completely silent in Shipping, which is where it would hurt.
// Two facts from Research/FOR_RESEARCHER.md F18 / F19 / F17 bear directly on
// this class:
//   * F18: DefaultScalability.ini is CLEAN — 638/638 keys apply, 0 dropped.
//   * F19: the cvar registry is case-INSENSITIVE (TMap<FString,...> hashed with
//     FCrc::StrCrc32), so a spelling that differs only in case is not a dead
//     cvar. Every name in this file is exact-case regardless.
// GetAppliedScalabilityLevel() is the read-back that makes any future drop
// visible per tier instead of per boot.
//
// ---------------------------------------------------------------------------
// GTX 1080 / "Low" TIER
// ---------------------------------------------------------------------------
// ⚠ CORRECTION 2026-09-26. An earlier revision of this comment said "this project
// builds SM6 ONLY — DefaultEngine.ini:15 sets PCD3D_SM6 and :17 drops D3D11
// SM5, so a Pascal card cannot run this build". That was FALSE, and the way it
// was false is the interesting part. DefaultEngine.ini:15-19 actually reads:
//
//   15: -D3D12TargetedShaderFormats=PCD3D_SM5     <- removes SM5 ...
//   16: +D3D12TargetedShaderFormats=PCD3D_SM5     <- ... and adds it straight back
//   17: +D3D12TargetedShaderFormats=PCD3D_SM6
//   18: -D3D11TargetedShaderFormats=PCD3D_SM5
//
// The `-` on line 15 is a dead leftover, so the cook targets SM5 AND SM6 and
// DataDrivenPlatformInfo.ini:36-49 does still describe a live PCD3D_SM5
// platform (Nanite and hardware RT stripped, but present). Source:
// Research/FOR_RESEARCHER.md F24 and F3.
//
// This class does not change that — the cook is a Config-lane decision — but
// the "Low" tier must not be justified on a false premise. What is still true
// and still load-bearing: SM5 has no Nanite and no hardware RT
// (DataDrivenPlatformInfo.ini:42 and :44), so a Pascal card running the SM5
// path gets none of the RTX features regardless of what this class writes, and
// "Low" remains the floor for hardware that cannot do better.

#include "GNGameUserSettings.h"

// HDRHelper.h for RenderCore's free IsHDREnabled() — the one honest "is HDR
// actually on" predicate, declared at Runtime/RenderCore/Public/HDRHelper.h:8 and
// defined at RenderCore.cpp:433-436 as
//     GRHISupportsHDROutput && r.HDR.EnableHDROutput != 0
// No Build.cs change is needed for it: RenderCore is already a private dependency
// of this module (GrandpaNight.Build.cs:79-80) and GNNitCalibration.cpp:36 already
// includes this exact header, so the link path is proven rather than assumed.
#include "HDRHelper.h"

// RHI.h for GRHISupportsHDROutput — the raw DXGI verdict on the display, and the
// only half of IsHDRActive() that is meaningful BEFORE the switch is turned on.
// RHI.h:23 includes RHIGlobals.h, which declares the backing global at :805
// (`extern RHI_API FRHIGlobals GRHIGlobals`) and defines the macro at :932
// (`#define GRHISupportsHDROutput GRHIGlobals.SupportsHDROutput`). Same module
// dependency as HDRHelper.h above (GrandpaNight.Build.cs:79-80), so no Build.cs
// change and no new link risk.
#include "RHI.h"

// DataDrivenShaderPlatformInfo.h for FDataDrivenShaderPlatformInfo::IsValid /
// GetSupportsNanite, the probe behind IsNaniteHardwareAvailable().
//
// ⛔ THIS INCLUDE IS WHY THE RHI GATE IS NOT OPTIONAL. GetSupportsNanite opens
// with
//     check(IsValid(Platform));
// (DataDrivenShaderPlatformInfo.h:539) and indexes Infos[Platform] on the next
// line, so passing the pre-RHI value of GMaxRHIShaderPlatform - which is
// SP_NumPlatforms, one PAST the end of the array - is an out-of-bounds read that
// the check turns into an assert. IsValid() is the engine's own guard for
// exactly this case, and IsNaniteHardwareAvailable() calls it before the query.
//
// RenderCore is already a private dependency of this module
// (GrandpaNight.Build.cs:79-80), proven by HDRHelper.h above, so this adds no new
// link dependency - it is the same RenderCore public header directory.
#include "DataDrivenShaderPlatformInfo.h"

// GNAudioDirector.h for LogGNLog - the module's ONE receipt category, and the
// only reason this file uses it at all. Every other UE_LOG here is LogTemp,
// because SetGNCVarInt's two refusals predate the category and rewiring them
// would change log lines other lanes cite. The Nanite writes below are new, and
// they log a SETTING'S OBSERVABLE EFFECT, which is exactly what [GNLog] exists
// for: the project's rule is that a write nobody can see reported is a write
// nobody can verify. Same string shape as the menu row's own line
// ("[GNLog] menu nanite ..."), so one grep finds both halves of a toggle.
//
// No include cycle: GNAudioDirector.h pulls CoreMinimal, Subsystems,
// Tickable, GNGameTypes and its own generated header - it does NOT include this
// file, or GNGameUserSettings.h, so the pair is safe in either order.
#include "GNAudioDirector.h"

// AssetRegistry: the lossy-tier availability probe. Reachable WITHOUT touching
// GrandpaNight.Build.cs because Engine lists AssetRegistry as a PUBLIC dependency
// (Engine.Build.cs:98, with Epic's own comment "Here until we update all modules
// using AssetRegistry to add a dependency on it"), and this module lists Engine
// as a public dependency — so it is on both the include and the link path.
// AssetData.h is separate and required: ARFilter.h only forward-declares
// FAssetData, and TArray<FAssetData> is instantiated below.
#include "AssetRegistry/AssetData.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
// CoreGlobals.h, for GIsRunning — the "every module phase is done" boundary the
// D9 block uses to decide whether the DLSS probe is meaningful. It is NOT
// during the engine's own boot apply: the DLSS module registers r.NGX.DLSS.*
// at PostEngineInit, after GEngine->Init has already applied settings.
#include "CoreGlobals.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
// Misc/CoreDelegates.h, for OnFEngineLoopInitComplete — the post-module re-apply
// that honours a persisted AA/RR choice at launch (D9 requirement 2).
#include "Misc/CoreDelegates.h"
#include "Misc/PackageName.h"
#include "Scalability.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundWaveProcedural.h"
#include "StreamlineLibraryDLSSG.h"
// StreamlineLibraryReflex.h, for UStreamlineLibraryReflex — the ONLY writer of
// t.Streamline.Reflex.Mode / .Enable. Not optional: see the accessors' block
// comment in the header for why SetGNCVarInt cannot stand in for it.
#include "StreamlineLibraryReflex.h"
// UObject/Class.h, for StaticEnum<T>() — GNModeName below. Named explicitly
// rather than relied on transitively: the AA observability line is the only
// place in this file that needs the reflection lookup, and a PCH reshuffle
// must not be able to turn it into a link error.
#include "UObject/Class.h"

// ---------------------------------------------------------------------------
// Audio tier content roots.
//
// Defined here, next to the includes, rather than at the foot of the audio
// section with the code that reads them, so that no other translation unit can
// observe them uninitialised by calling the inline accessors from a static
// initialiser of its own.
//
// THE RULE IS "same package name, different root": /Game/Audio/SFX/foo and
// /Game/Audio_Lossy/SFX/foo are the two tiers of one cue. Both roots are named
// in exactly one place, so a rename is a one-line change rather than a
// convention that quietly stops matching its content.
//
// NEITHER ROOT IS ASSUMED TO EXIST. Content/ currently ships no audio folder at
// all, and the lossy set is being produced in parallel by another lane, so the
// lossy root is probed through the asset registry on every query and an absent
// root simply makes EGN_AudioQuality::Lossy unavailable. The class never assumes
// a specific path is present and never falls back to one.
// ---------------------------------------------------------------------------
const FName UGNGameUserSettings::LosslessAudioRoot(TEXT("/Game/Audio"));
const FName UGNGameUserSettings::LossyAudioRoot(TEXT("/Game/Audio_Lossy"));

// ---------------------------------------------------------------------------
// Runtime cvar probe and verified writer.
//
// FindGNConsoleVariable: a cvar that is not registered returns nullptr, which is
// how a plugin-backed feature reports itself unavailable instead of silently
// writing a dummy. Every candidate LIST below is a VERIFIED registration site,
// quoted in the comment above it.
//
// ⚠ THE REAL INVARIANT, stated precisely because the loose version of it was
// wrong: this is the only path for MULTI-CANDIDATE probes, and it adds exactly
// two things a raw lookup does not — the fallback name, and a preference for a
// writable var when several names resolve. It is NOT the only place
// IConsoleManager is touched, and it is not meant to be:
//   * SetGNCVarInt() below looks a name up directly, because it must Set() that
//     exact variable; it performs its own ECVF_ReadOnly test, which is the same
//     refusal this helper would have applied.
//   * IsPathTracingAvailable() and GetAppliedScalabilityLevel() read one exact,
//     already-verified name each, where a candidate list would be meaningless.
// The rule that actually matters is the narrower one, and it is the one that
// holds: no cvar name reaches this file without a registration site quoted
// beside it.
//
// SetGNCVarInt: the single write path for this file. It refuses to write a
// cvar that is ECVF_ReadOnly (the engine's own refusal, ConsoleManager.cpp:
// 3221-3224), writes at ECVF_SetByGameSetting, and then READS THE VALUE BACK,
// because a write can be silently outranked by [SystemSettings] or by a device
// profile and, when it is, the engine logs the refusal at VERBOSE only
// (ConsoleManager.cpp:293-297) — i.e. not at all in a normal log.
// ---------------------------------------------------------------------------
static IConsoleVariable* FindGNConsoleVariable(const TCHAR* const* CandidateNames, int32 NumCandidates)
{
	IConsoleVariable* Found = nullptr;
	for (int32 Index = 0; Index < NumCandidates; ++Index)
	{
		if (IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(CandidateNames[Index]))
		{
			// Prefer the first hit, but keep looking for a *writable* one.
			if (!Found)
			{
				Found = Var;
			}
			const EConsoleVariableFlags Flags = Var->GetFlags();
			if ((Flags & ECVF_ReadOnly) == 0 && (Flags & ECVF_Cheat) == 0)
			{
				return Var;
			}
		}
	}
	return Found;
}

// ---------------------------------------------------------------------------
// VERIFIED CANDIDATE NAMES. Every name here was located at its registration
// site in the installed source; none of them is a guess.
// ---------------------------------------------------------------------------

// Super Resolution: the enable switch, the neural-model override, and the
// denoiser switch. All three are TAutoConsoleVariable<int32>, all
// ECVF_RenderThreadSafe, and all three are answered by the live registry.
//   r.NGX.DLSS.Enable        DLSSUpscaler.cpp:41   0 = off, 1 = SR or RR
//   r.NGX.DLSS.Preset        DLSSUpscaler.cpp:49   0 = per-mode default, else A..O
//   r.NGX.DLSS.DenoiserMode  DLSSUpscaler.cpp:136  0 = SR (no denoise), 1 = RR
static const TCHAR* const G_DLSSEnableCVarNames[] = { TEXT("r.NGX.DLSS.Enable") };
static const int32 G_DLSSEnableCVarCount = UE_ARRAY_COUNT(G_DLSSEnableCVarNames);
static const TCHAR* const G_DLSSPresetCVarNames[] = { TEXT("r.NGX.DLSS.Preset") };
static const int32 G_DLSSPresetCVarCount = UE_ARRAY_COUNT(G_DLSSPresetCVarNames);
static const TCHAR* const G_DLSSDenoiserModeCVarNames[] = { TEXT("r.NGX.DLSS.DenoiserMode") };
static const int32 G_DLSSDenoiserModeCVarCount = UE_ARRAY_COUNT(G_DLSSDenoiserModeCVarNames);

// ⚠ THE NAMES THIS FILE PREVIOUSLY PROBED DO NOT EXIST. Confirmed by a
// whole-source grep of Plugins/DLSS/Source and by a live SearchCVars query,
// which returns none of them:
//   r.NGX.DLSSAA.Mode        — pre-install guess. Not in the plugin at all.
//   r.NGX.DLSS.Quality       — v2.x spelling. Gone in v8.8.0.
//   r.NGX.DLSSAA.DLAAEnable  — DLAA is not a flag in this generation; it is a
//                              quality mode resolved from the same preset cvar
//                              (DLSSSettings.h:37 puts F's tooltip as "Legacy
//                              preset for UltraPerformance/DLAA", and K's as
//                              "Default preset for DLAA/Balanced/Quality modes").
//   r.Streamline.DLSSRR.Enable — Streamline's own RR cvar; not in the DLSS plugin.

// Ray Reconstruction rides on the SAME enable switch as SR, with the denoiser
// mode selecting RR — there is no separate RR on/off cvar in DLSS 4.5. RR also
// has its own MODEL cvar, r.NGX.DLSSRR.Preset (DLSSUpscaler.cpp:70), but this
// class does not write it: the plugin's default (Default = let the SDK choose)
// is the right behaviour for a game that does not know the input signal, and
// guessing a model per tier would be inventing a value. See the EDLSSRRPreset
// note below the DLSS helper for why "preset F" is the RR default and NOT
// obsolete.

// r.PathTracing is ECVF_ReadOnly (PathTracing.cpp:7), so it is never written —
// it is probed only, to answer IsPathTracingAvailable().
static const TCHAR* const G_PathTracingCVarName = TEXT("r.PathTracing");

// FSR is a separate optional download and is likewise not present here. Names
// are UNVERIFIED and therefore only ever used behind the probe.
static const TCHAR* const G_FSRQualityCVarNames[] = { TEXT("r.FidelityFX.FSR3Quality"), TEXT("r.FidelityFX.FSRQuality"), TEXT("r.FSROptixQuality") };
static const int32 G_FSRQualityCVarCount = UE_ARRAY_COUNT(G_FSRQualityCVarNames);

// The names AA/RR fallbacks are reported under when no single cvar carries the
// refusal — the same convention as G_HDRDisplayUnsupportedName and the audio
// tier's G_AudioTierName. "This machine has no DLSS plugin" is not a cvar that
// failed to take; it is a request the class cannot honour at all, and naming a
// cvar here would produce a menu line about a variable that does not exist.
static const TCHAR* const G_DLSSRowRefusalName = TEXT("DLSS.SuperResolution");
static const TCHAR* const G_FSRRowRefusalName = TEXT("FSR.Upscaler");
static const TCHAR* const G_DLSSRRRefusalName = TEXT("DLSS.RayReconstruction");

// N1 — the three enum switches below have no write to name when a persisted
// value is OUT OF RANGE (a hand-edited ini, or an ordinal this build no longer
// defines). These names follow the same convention as the three above: a
// refusal that is not a cvar still has to be sayable, or the menu shows a
// setting that silently did nothing.
static const TCHAR* const G_GIModeRefusalName = TEXT("Graphics.GIMode");
static const TCHAR* const G_ReflectionsModeRefusalName = TEXT("Graphics.ReflectionsMode");
static const TCHAR* const G_ShadowsModeRefusalName = TEXT("Graphics.ShadowsMode");

// ---------------------------------------------------------------------------
// HDR display-output cvars. Three of them, and the three are the ones the
// ENGINE DOES NOT derive from user state — see the ApplyHDROutputCVars() block
// for the full ownership argument, and for the four it deliberately does NOT
// write. Every line below was opened at its registration site in the installed
// 5.8.3 tree; the type and the trailing EConsoleVariableFlags are quoted because
// this file's whole doctrine is that the type decides which writer is correct.
//
//   r.HDR.PaperWhite.Mode   int32  RenderCore.cpp:424-431  ECVF_RenderThreadSafe
//   r.HDR.UI.CompositeMode  int32  SlateRHIRenderer.cpp:132-138  ECVF_RenderThreadSafe
//   r.HDR.UI.Level          float  SlateRHIRenderer.cpp:81-85  ECVF_RenderThreadSafe
//
// ⚠ NONE OF THEM IS ECVF_ReadOnly, so SetGNCVarInt / SetGNCVarFloat will write
// them. r.AllowHDR — the one that WOULD be a gate rather than a knob — is
// ECVF_ReadOnly (RenderCore.cpp:321-327) and is never written from anywhere in
// this project, exactly as the READ-ONLY table above says.
// ---------------------------------------------------------------------------
static const TCHAR* const G_HDRPaperWhiteModeCVar = TEXT("r.HDR.PaperWhite.Mode");
static const TCHAR* const G_HDRUICompositeModeCVar = TEXT("r.HDR.UI.CompositeMode");
static const TCHAR* const G_HDRUILevelCVar = TEXT("r.HDR.UI.Level");

/**
 * The name HDR refusals are reported under when the display cannot do HDR.
 *
 * ⛔ NOT A CVAR, and the name says so — same convention and same reasoning as
 * G_AudioTierName further down this file. HDR refuses for a reason no cvar
 * carries: the panel never advertised DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020
 * (WindowsD3D12Device.cpp:594), so GRHISupportsHDROutput is false and the engine
 * hard-forces the switch off with "Tried to enable HDR display output but
 * unsupported or disallowed, forcing off." (GameUserSettings.cpp:1165-1169).
 * There is no cvar to name for that, and inventing one would produce a log line
 * about a variable that does not exist. The menu's existing "requested but not
 * applied" line renders this exactly as it renders a cvar a stronger source owns
 * and a frame-gen mode the GPU refused, so the player is told instead of the
 * setting being quietly inert.
 */
static const TCHAR* const G_HDRDisplayUnsupportedName = TEXT("HDR.DisplayOutputUnsupported");


// ---------------------------------------------------------------------------
// Apply-in-progress verification staging.
//
// SetGNCVarInt is a file-local free function, so it cannot touch the class's
// members directly. It records into these instead, and the apply passes drain
// them into the object when the OUTERMOST pass ends. This is the mechanism
// behind DidLastApplyTakeEffect() and GetUnappliedCVarNames(): a tier that
// promises "Ultra" and delivers Reference has to be *sayable*, or the menu is
// a lie the player cannot detect (Research/UI_SPEC.md §6.9).
//
// The depth counter is load-bearing, not decoration. ApplyQualityTier() calls
// ApplyGraphicsSettings() and ApplyFrameGenSettings(), so without it the nested
// passes would reset the array and the outer pass's findings — notably the
// sg.* level mismatch — would be discarded before anything could report them.
//
// ⚠ THIS BLOCK IS DECLARED BEFORE SetGNCVarInt ON PURPOSE. The writer records
// its own verification failures (see the mismatch branch there), so a caller no
// longer has to remember to check a return value in order for a dead toggle to
// become visible. Before 2026-09-26 only four of the ~20 writes checked the
// result, which meant the class could report DidLastApplyTakeEffect() == true
// while several of its own settings were inert.
// ---------------------------------------------------------------------------
static TArray<FString> G_GNUnappliedCVarNames;
static bool G_bGNApplyVerified = true;
static int32 G_GNApplyDepth = 0;

/**
 * Test-only refusals waiting to enter a pass. See QueueUnappliedCVarForTests in
 * the header for why this exists and why it is drained at EVERY depth rather than
 * only the outermost.
 *
 * ⚠ IT IS DRAINED OUTSIDE THE `if (G_GNApplyDepth++ == 0)` BLOCK ON PURPOSE.
 * Draining it only at depth 0 would put the refusal in the outermost pass, which
 * is exactly what the 2026-10-05 fix now preserves, so the test would pass on the
 * old code too and prove nothing. Draining at every depth is what lets the test
 * place the refusal INSIDE ApplyGraphicsSettings — pass A of five — which is the
 * only position the pre-fix code threw away.
 */
static TArray<FString> G_GNPendingTestRefusals;

/**
 * Refusals recorded OUTSIDE an apply pass — a menu setter, or the audio tier's
 * per-cue playback path.
 *
 * ⛔ WHY THIS EXISTS AT ALL. GNNoteUnapplied writes the PASS staging array, and
 * GNBeginApplyVerification resets that array at depth 0. A refusal recorded
 * between two passes was therefore wiped by the next pass before it could be
 * published, which is RV02-09: NoteAudioTierMiss promised the menu would show
 * the audio tier and it never could. The same loss applied to a setter refusal
 * (turning RR on where DLSS cannot run), because the setter runs immediately
 * before the apply that would have reported it.
 *
 * Entries here are seeded into the next apply's own array at depth 0 and then
 * cleared, so they are reported exactly once, by the apply that follows them.
 */
static TArray<FString> G_GNOutOfPassRefusals;

/** Record a refusal that happened outside an apply pass. Drained by the next one. */
static void GNNoteOutOfPassRefusal(const FString& Name)
{
	if (!Name.IsEmpty())
	{
		G_GNOutOfPassRefusals.AddUnique(Name);
	}
}

/** Records a cvar this class expected to change and could not confirm. */
static void GNNoteUnapplied(const FString& Name)
{
	G_bGNApplyVerified = false;
	G_GNUnappliedCVarNames.AddUnique(Name);
}

/** Call once at the top of an apply pass. Safe to nest. */
static void GNBeginApplyVerification()
{
	const bool bOutermost = (G_GNApplyDepth++ == 0);
	if (bOutermost)
	{
		G_GNUnappliedCVarNames.Reset();
		G_bGNApplyVerified = true;

		// Out-of-pass refusals (setters, playback) are published by this pass.
		// Outermost only: a nested pass must not clear the list before the
		// pass that actually reports has seen it.
		for (const FString& Name : G_GNOutOfPassRefusals)
		{
			G_bGNApplyVerified = false;
			G_GNUnappliedCVarNames.AddUnique(Name);
		}
		G_GNOutOfPassRefusals.Reset();
	}

	// Queued test refusals enter here, at every depth — see the note on
	// G_GNPendingTestRefusals. Empty in a run that contains no test, so this is
	// one branch on an empty array per apply pass.
	for (const FString& Name : G_GNPendingTestRefusals)
	{
		GNNoteUnapplied(Name);
	}
	G_GNPendingTestRefusals.Reset();
}

/** Call once at the bottom of an apply pass. Only the outermost one reports. */
static void GNEndApplyVerification(UGNGameUserSettings& Settings)
{
	if (--G_GNApplyDepth > 0)
	{
		return;
	}
	G_GNApplyDepth = 0;

	Settings.UnappliedCVarNames = MoveTemp(G_GNUnappliedCVarNames);
	Settings.bLastApplyVerified = G_bGNApplyVerified;
	G_GNUnappliedCVarNames.Reset();
}

/**
 * The single write path for every cvar this class owns.
 *
 * @param Name          registered cvar name.
 * @param Value         value to request.
 * @param bVerify       read the value back and report a mismatch.
 * @param Priority      ECVF_SetBy* to write at. Every call site uses the default
 *                      0x03; the AA/DLSS surface passes 0x0E once the player owns
 *                      it — see the escalation note in the SET-BY PRECEDENCE
 *                      block above and _staging/build/DLSS_PRECEDENCE.md.
 * @return true when the cvar exists, is not read-only, and (if bVerify) now
 *         holds Value. False in every other case, and the reason is logged at
 *         Warning — which the engine does not do for us, see the header.
 *
 * ⚠ A FALSE RETURN IS NOT OPTIONAL INFORMATION. On a mismatch this records the
 * name into the verification staging as well as logging it, so a setting that
 * a stronger source owns is reported to the menu rather than silently inert.
 * That matters because this project's Config/DefaultEngine.ini pins several of
 * the very cvars this class owns — see the URendererSettings note in the
 * SET-BY PRECEDENCE block above.
 */
static bool SetGNCVarInt(const TCHAR* Name, int32 Value, bool bVerify = true, EConsoleVariableFlags Priority = ECVF_SetByGameSetting)
{
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name);
	if (!Var)
	{
		UE_LOG(LogTemp, Warning, TEXT("GN settings: '%s' is not registered in this build — write skipped."), Name);
		GNNoteUnapplied(Name);
		return false;
	}

	if (Var->TestFlags(ECVF_ReadOnly))
	{
		// Same refusal the console would give (ConsoleManager.cpp:3221-3224).
		// Writing it anyway from C++ is possible but is an untested path and
		// these flags are deliberate; see the READ-ONLY table in the header.
		UE_LOG(LogTemp, Warning, TEXT("GN settings: '%s' is ECVF_ReadOnly — write skipped. Set it from an ini or a device profile instead."), Name);
		GNNoteUnapplied(Name);
		return false;
	}

	Var->Set(Value, Priority);

	if (!bVerify)
	{
		return true;
	}

	const int32 Effective = Var->GetInt();
	if (Effective != Value)
	{
		// CanChange refused the write: something stronger owns this cvar. The
		// full ladder is in the SET-BY PRECEDENCE block above; the two that
		// actually beat the default 0x03 write in the shipped config are
		// URendererSettings (0x04) and [SystemSettings] (0x05).
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: '%s' did not take — requested %d, effective %d. A stronger source owns it: ")
			TEXT("ECVF_SetByGameSetting is 0x03, URendererSettings is 0x04, [SystemSettings] is 0x05 and a device profile is 0x07."),
			Name, Value, Effective);
		GNNoteUnapplied(Name);
		return false;
	}
	return true;
}

/**
 * The float sibling of SetGNCVarInt, with the identical contract.
 *
 * ⚠ IT EXISTS BECAUSE r.HDR.PaperWhite AND r.HDR.UI.Level ARE BOTH FLOATS
 * (RenderCore.cpp:417-422 and SlateRHIRenderer.cpp:81-85), and this file already
 * had exactly this problem once: writing a float cvar through the int path
 * truncates, so 1.5 becomes 1 and 203.0 happens to survive while a UI level of
 * 1.5 quietly becomes Epic's washed-out default. So it is a sibling rather than a
 * refactor of SetGNCVarInt — a shared template would have meant editing the
 * verified int write path, and this file's rule is to extend, never to rewrite a
 * path that is already proven.
 *
 * The comparison is an exact one on purpose, for the same reason the int writer's
 * is: the value was just written at ECVF_SetByGameSetting and a mismatch means
 * CanChange refused it (ConsoleManager.cpp:275-312), which is a reportable fact,
 * not float noise. The 1e-4f tolerance covers the float round-trip of a literal
 * and nothing wider.
 *
 * @see SetGNCVarInt for the parameter meanings and the ECVF_ReadOnly rationale.
 */
static bool SetGNCVarFloat(const TCHAR* Name, float Value, bool bVerify = true, EConsoleVariableFlags Priority = ECVF_SetByGameSetting)
{
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name);
	if (!Var)
	{
		UE_LOG(LogTemp, Warning, TEXT("GN settings: '%s' is not registered in this build — write skipped."), Name);
		GNNoteUnapplied(Name);
		return false;
	}

	if (Var->TestFlags(ECVF_ReadOnly))
	{
		UE_LOG(LogTemp, Warning, TEXT("GN settings: '%s' is ECVF_ReadOnly — write skipped. Set it from an ini or a device profile instead."), Name);
		GNNoteUnapplied(Name);
		return false;
	}

	Var->Set(Value, Priority);

	if (!bVerify)
	{
		return true;
	}

	const float Effective = Var->GetFloat();
	if (!FMath::IsNearlyEqual(Effective, Value, 1.e-4f))
	{
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: '%s' did not take — requested %f, effective %f. A stronger source owns it: ")
			TEXT("ECVF_SetByGameSetting is 0x03, URendererSettings is 0x04, [SystemSettings] is 0x05 and a device profile is 0x07."),
			Name, Value, Effective);
		GNNoteUnapplied(Name);
		return false;
	}
	return true;
}


/** See the header. One line, and it is deliberately NOT one that writes. */
void UGNGameUserSettings::QueueUnappliedCVarForTests(const FString& Name)
{
	if (!Name.IsEmpty())
	{
		G_GNPendingTestRefusals.AddUnique(Name);
	}
}


UGNGameUserSettings* UGNGameUserSettings::GetGNSettings()
{
	// ⛔ THE GEngine GUARD IS NEW AND IT IS NOT PADDING. UGameUserSettings::
	// GetGameUserSettings() dereferences GEngine unconditionally
	// (GameUserSettings.cpp:1123-1126, `return GEngine->GetGameUserSettings();`),
	// so a caller that reached this before an engine existed crashed rather than
	// getting the documented null. The difficulty consumer (AGNThreat::
	// ApplyDifficultyProfile) is exactly such a caller — it runs from BeginPlay
	// in every headless fixture — and the function's own contract, quoted at
	// UGNMenuSystem::ResolveSettings, is "a Cast and CAN return null".
	if (GEngine == nullptr)
	{
		return nullptr;
	}
	return Cast<UGNGameUserSettings>(UGameUserSettings::GetGameUserSettings());
}

void UGNGameUserSettings::PostInitProperties()
{
	Super::PostInitProperties();

	// ⛔ D9 REQUIREMENT 2 — WHY A SECOND APPLY EXISTS AT ALL, measured, not
	// assumed. UGameEngine::Init calls GetGameUserSettings()->LoadSettings()
	// and ApplyNonResolutionSettings() at GameEngine.cpp:1252-1253, inside
	// GEngine->Init (LaunchEngineLoop.cpp:4970). The PostEngineInit module
	// phase — which is where Plugins/DLSS's "DLSS" module loads
	// (DLSS.uplugin:31) and registers r.NGX.DLSS.Enable / .Preset /
	// .DenoiserMode — runs afterwards, at LaunchEngineLoop.cpp:5005. So the
	// engine's only boot apply literally cannot see or write a persisted AA/RR
	// choice: the cvars do not exist yet. GIsRunning is set at :5068, after
	// every module phase, and OnFEngineLoopInitComplete fires at :5093 — this
	// delegate. One re-apply here is what makes "runtime cvars equal the
	// persisted fields at launch" true; without it the choice would sit
	// unapplied until the player's first settings commit.
	if (!HasAnyFlags(RF_ClassDefaultObject) && !EngineLoopInitCompleteHandle.IsValid())
	{
		EngineLoopInitCompleteHandle = FCoreDelegates::OnFEngineLoopInitComplete.AddUObject(
			this, &UGNGameUserSettings::HandleEngineLoopInitComplete);
	}
}

void UGNGameUserSettings::HandleEngineLoopInitComplete()
{
	// ⛔ R1 — ONLY THE ACTIVE SETTINGS OBJECT MAY APPLY. AddUObject keeps the
	// binding alive for the lifetime of the process (the class has no
	// destructor or BeginDestroy to unbind from), and more than one instance
	// exists in a long-lived process: an editor game engine created for PIE,
	// and every settings object a test constructs. Without this guard such an
	// instance would run ITS persisted fields over the real game's cvars and
	// then SaveConfig them. GetGameUserSettings() is the engine's own pointer,
	// so identity is the correct test.
	if (this != UGameUserSettings::GetGameUserSettings())
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings engine-loop-init apply SKIPPED: this instance is not the active GameUserSettings"));
		return;
	}

	// GIsRunning is true here and was false during the engine's own boot apply,
	// and that is exactly the boundary the D9 block in ApplyGraphicsSettings
	// tests before trusting the DLSS probe. All modules are loaded by now, so
	// this pass can honour the persisted surface on a capable machine, record
	// the refusal it cannot honour on another, and reconcile a config-owned
	// profile's fields from the cvars the ini actually delivered.
	ApplyNonResolutionSettings();
}

// ---------------------------------------------------------------------------
// Anti-aliasing row membership.
//
// These two predicates are the single definition of "this row is a DLSS Super
// Resolution row" and "this row is an FSR row", and they are the anti-drift
// mechanism for the whole AA surface. EGN_AAMode carries twelve rows for
// ordinal compatibility with configs already on player disks, but only three
// behaviours exist: engine-native AA, "Super Resolution on, model and quality
// mode chosen by the plugin", and the same for FSR. The row list, the
// availability probe and the writer all read these, so the menu cannot drift
// from what the class actually do — which is the entire point of the class.
//
// They live here, ahead of the first member that uses them, because the AA
// capability probes sit above the writer block further down. The long
// derivation of what r.NGX.DLSS.Preset actually selects is at the writer, not
// here; nothing about the preset ladder is needed to answer "is this a DLSS
// row".
// ---------------------------------------------------------------------------
namespace
{
	bool IsGNDLSSRow(EGN_AAMode Mode)
	{
		switch (Mode)
		{
		case EGN_AAMode::DLSSQuality:
		case EGN_AAMode::DLSSBalanced:
		case EGN_AAMode::DLSSPerformance:
		case EGN_AAMode::DLSSUltraPerf:
		case EGN_AAMode::DLSSUltraQuality:
		case EGN_AAMode::DLSSDLAA:
			return true;
		default:
			return false;
		}
	}

	bool IsGNFSRRow(EGN_AAMode Mode)
	{
		switch (Mode)
		{
		case EGN_AAMode::FSRQuality:
		case EGN_AAMode::FSRBalanced:
		case EGN_AAMode::FSRPerformance:
			return true;
		default:
			return false;
		}
	}

	/** The one DLSS row a menu should show: the lowest DLSS ordinal, so a
	 *  config that already stores 3 keeps working with no migration. */
	constexpr EGN_AAMode GNRepresentativeDLSSRow = EGN_AAMode::DLSSQuality;

	/** The enum member's own name, for the launch/apply observability line.
	 *  Falls back to the ordinal so a hand-edited out-of-range value still
	 *  prints something a reader can match against the enum. */
	FString GNModeName(EGN_AAMode Mode)
	{
		if (const UEnum* const Enum = StaticEnum<EGN_AAMode>())
		{
			return Enum->GetNameStringByValue(static_cast<int64>(Mode));
		}
		return FString::FromInt(static_cast<int32>(Mode));
	}

	/**
	 * The AA/RR state the RUNTIME holds, read from the cvar registry rather
	 * than from this class's fields.
	 *
	 * ⛔ THIS IS D9's EVIDENCE FUNCTION. Two callers need the same answer and
	 * neither may invent its own:
	 *   * ApplyGraphicsSettings reads it while the project config owns the
	 *     surface — that is what makes a fresh profile's fields follow the ini
	 *     (DLSS SR + RR) instead of the class's old TSR default, and what makes
	 *     the same profile on a machine without the plugin read TSR.
	 *   * GetAAMode()/IsRayReconstructionEnabled() read it whenever the config
	 *     owns the surface, so a menu can never display a mode the cvars do not
	 *     hold — including in the window before the first apply and after a
	 *     hand-edited ini.
	 *
	 * The DLSS answer is taken from the plugin's own shared enable switch, not
	 * from r.AntiAliasingMethod: the engine-side method is TSR for a DLSS frame
	 * too, because the plugin installs itself as the ViewFamily's
	 * ITemporalUpscaler and requires AAM_TSR on the view (the long note at the
	 * AA block in ApplyGraphicsSettings). `Enable != 0` is therefore the only
	 * cvar that says "Super Resolution is what upscales this frame".
	 *
	 * The mapping for the native rows is the inverse of the AA switch's own:
	 * 0 -> Off, 2 -> TAA, everything else -> TSR, which is also where the
	 * switch sends every unseen value.
	 */
	void ReadLiveAAState(EGN_AAMode& OutAA, bool& bOutRR)
	{
		bOutRR = false;
		OutAA = EGN_AAMode::TSR;

		const IConsoleVariable* const Enable =
			FindGNConsoleVariable(G_DLSSEnableCVarNames, G_DLSSEnableCVarCount);
		if (Enable != nullptr && Enable->GetInt() != 0)
		{
			OutAA = GNRepresentativeDLSSRow;
			const IConsoleVariable* const Denoiser =
				FindGNConsoleVariable(G_DLSSDenoiserModeCVarNames, G_DLSSDenoiserModeCVarCount);
			bOutRR = (Denoiser != nullptr) && (Denoiser->GetInt() != 0);
			return;
		}

		const IConsoleVariable* const Method =
			IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
		const int32 Value = (Method != nullptr) ? Method->GetInt() : 4;
		switch (Value)
		{
		case 0:  OutAA = EGN_AAMode::Off; break;
		case 2:  OutAA = EGN_AAMode::TAA; break;
		default: OutAA = EGN_AAMode::TSR; break;
		}
	}
}

// ---------------------------------------------------------------------------
// Capability probes
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::IsDLSSAvailable() const
{
	// All three names are verified registration sites in the INSTALLED plugin
	// (Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:41, :49, :136) and all
	// three answer a live SearchCVars query on this build. The previous probe
	// asked for r.NGX.DLSSAA.Mode and r.NGX.DLSS.Quality, neither of which
	// exists in the plugin, so the && failed and every DLSS row went grey on a
	// machine where DLSS was running.
	//
	// FAILS OPEN: an unregistered cvar yields nullptr, which reports
	// unavailable. It can never crash and it can never claim availability.
	return FindGNConsoleVariable(G_DLSSEnableCVarNames, G_DLSSEnableCVarCount) != nullptr
		&& FindGNConsoleVariable(G_DLSSPresetCVarNames, G_DLSSPresetCVarCount) != nullptr
		&& FindGNConsoleVariable(G_DLSSDenoiserModeCVarNames, G_DLSSDenoiserModeCVarCount) != nullptr;
}

bool UGNGameUserSettings::IsFSRAvailable() const
{
	return FindGNConsoleVariable(G_FSRQualityCVarNames, G_FSRQualityCVarCount) != nullptr;
}

bool UGNGameUserSettings::IsSelectedAAModeAvailable() const
{
	// No switch of its own: every branch of the old version of this function was
	// "is this a DLSS row / an FSR row / neither", which is precisely
	// IsAAModeSelectable(). Keeping both would be two places to forget.
	return IsAAModeSelectable(AAMode);
}

bool UGNGameUserSettings::IsAAModeSelectable(EGN_AAMode Mode) const
{
	if (IsGNDLSSRow(Mode))
	{
		return IsDLSSAvailable();
	}
	if (IsGNFSRRow(Mode))
	{
		return IsFSRAvailable();
	}
	// Off / TAA / TSR are engine-native and always present. This is also where an
	// unrecognised value from a hand-edited config lands, and reporting it
	// available is correct rather than optimistic: ApplyGraphicsSettings maps
	// every non-native row onto TSR (the `default:` arm of its AAMethod switch),
	// and TSR is available, so "selectable" is the truth about what the player
	// would get.
	return true;
}

TArray<EGN_AAMode> UGNGameUserSettings::GetSelectableAAModes() const
{
	// Ordered as the menu should read, and de-duplicated by DELIVERED BEHAVIOUR
	// rather than by name: the six DLSS rows all write the same cvar pair, so
	// offering all six would be six dropdown entries that do one thing. The
	// representative is the lowest ordinal of each family, so a config that
	// already stores one of them keeps working with no migration. Both plugin
	// rows are probe-gated and absent on this build (no FSR plugin is installed),
	// which is why the list is three rows here and four on a machine with DLSS.
	//
	// ⚠ "Keeps working" is about APPLYING, and it was silently false about
	// NAMING: nothing outside this function could turn a stored alias into the
	// row that represents it, so the menu asked for the raw ordinal, found
	// nothing, and printed "not set" over a live DLSS mode. GetRepresentativeAAMode
	// is that missing half, and both arms below now read it so there is still
	// exactly one definition of the collapse.
	TArray<EGN_AAMode> Rows;
	Rows.Reserve(5);
	Rows.Add(EGN_AAMode::Off);
	Rows.Add(EGN_AAMode::TAA);
	Rows.Add(EGN_AAMode::TSR);
	if (IsDLSSAvailable())
	{
		Rows.Add(GetRepresentativeAAMode(EGN_AAMode::DLSSQuality));
	}
	if (IsFSRAvailable())
	{
		Rows.Add(GetRepresentativeAAMode(EGN_AAMode::FSRQuality));
	}
	return Rows;
}

EGN_AAMode UGNGameUserSettings::GetRepresentativeAAMode(EGN_AAMode Mode) const
{
	if (IsGNDLSSRow(Mode))
	{
		return GNRepresentativeDLSSRow;
	}
	if (IsGNFSRRow(Mode))
	{
		return EGN_AAMode::FSRQuality;
	}
	// Native rows, and ordinals that name no row at all. Returning those
	// unchanged is the point: the caller's "not set" placeholder is the honest
	// answer for a garbage value, and mapping it onto a real row would claim the
	// machine is doing something it was never asked to do.
	return Mode;
}

bool UGNGameUserSettings::IsAAModeResolutionDriven() const
{
	// Only a plugin row has its quality decided by the render resolution. For
	// engine-native rows the class sets the method outright, so the menu has
	// nothing to explain and must not imply otherwise.
	//
	// GetAAMode(), not the raw field, for D9's reason: while the config owns the
	// surface the field is only as fresh as the last apply, and this answer is
	// rendered next to a row that already reads the live state.
	const EGN_AAMode Effective = GetAAMode();
	return IsGNDLSSRow(Effective) || IsGNFSRRow(Effective);
}

bool UGNGameUserSettings::IsRayReconstructionAvailable() const
{
	// Two independent conditions, and the second is the one that was broken.
	//
	// 1. Something ray-traced must actually be in use. RR is a denoiser for
	//    ray-traced signals; with Lumen software tracing + SSR + CSM there is
	//    no RT noise to rebuild. ⚠ This justification is NOT a verified fact:
	//    Research/FOR_RESEARCHER.md open item O2 records "DLSS RR requires an
	//    RT input signal" as still unsourced from primary after three passes.
	//    The behaviour is conservative and cheap; the claim is not established.
	//    Do not restate it as one.
	// 2. The plugin must have registered the denoiser switch. That cvar is
	//    r.NGX.DLSS.DenoiserMode (DLSSUpscaler.cpp:136). The name this used to
	//    probe, r.Streamline.DLSSRR.Enable, exists in neither the DLSS nor the
	//    Streamline plugin, so this probe returned false unconditionally and
	//    greyed the row on a build with DLSS-RR live.
	const bool bHardwareRTInUse = (GIMode == EGN_GIMode::LumenHW || GIMode == EGN_GIMode::PathTracing)
		|| ReflectionsMode == EGN_Reflections::RayTraced
		|| ShadowsMode == EGN_Shadows::RayTraced;
	return bHardwareRTInUse
		&& FindGNConsoleVariable(G_DLSSDenoiserModeCVarNames, G_DLSSDenoiserModeCVarCount) != nullptr;
}

bool UGNGameUserSettings::IsPathTracingAvailable() const
{
	// Present but unwritable: r.PathTracing is ECVF_ReadOnly
	// (PathTracing.cpp:7), so no menu can turn it on. It can only be on if a
	// boot-time source (ini / device profile) set r.PathTracing=1, and this
	// probe reports that case honestly.
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(G_PathTracingCVarName);
	return Var != nullptr && Var->GetInt() != 0;
}

int32 UGNGameUserSettings::GetAppliedScalabilityLevel() const
{
	// Read the level back from the LIVE registry rather than reporting what was
	// requested — this is the method Research/FOR_RESEARCHER.md REFUTED-1
	// prescribes, and it is the only one that can see the sg.* interlock at
	// ConfigUtilities.cpp:337-346 actually drop a key.
	//
	// sg.ViewDistanceQuality is the probe group: it is a plain int32 sg cvar
	// registered ECVF_ScalabilityGroup | ECVF_Preview
	// (Runtime/Engine/Private/Scalability.cpp:48), it is one of the ten
	// `sg.*` groups in DefaultScalability.ini, and nothing in this class writes
	// it. The parent's own accessor
	// (UGameUserSettings::GetOverallScalabilityLevel, GameUserSettings.cpp:971)
	// returns a cached copy of ScalabilityQuality, which is only as fresh as the
	// last OnQualityLevelsChanged — so the registry is the authority and the
	// accessor is the fallback for a build where the cvar is somehow absent.
	//
	// Reading the registry is also the only way to see a device profile that
	// pins the level directly: DeviceProfileManager.cpp:350 documents that a DP
	// entry of sg.ViewDistanceQuality=3 is expanded from [ViewDistanceQuality@3]
	// and applied in the profile's own right, which is exactly the case where the
	// cached accessor would disagree with reality. A disagreement here is
	// reported by ApplyQualityTier(), not swallowed.
	if (const IConsoleVariable* ViewDistance = IConsoleManager::Get().FindConsoleVariable(TEXT("sg.ViewDistanceQuality")))
	{
		return FMath::Clamp(ViewDistance->GetInt(), 0, 3);
	}
	return FMath::Clamp(GetOverallScalabilityLevel(), 0, 3);
}

// ---------------------------------------------------------------------------
// Anti-aliasing
// ---------------------------------------------------------------------------
namespace
{
	// -------------------------------------------------------------------------
	// EDLSSPreset — the enum behind r.NGX.DLSS.Preset.
	// Declared `enum class EDLSSPreset : uint8` at
	// Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h:29, so it is UNSIGNED:
	//
	//   Default=0  A=1 B=2 C=3 D=4 E=5 F=6 G=7 H=8 I=9 J=10 K=11 L=12 M=13
	//   N=14 O=15  MAX=16
	//
	// GetDLSSPresetFromCVarValue (DLSSUpscaler.cpp:248-256) accepts only
	// 0 <= v < MAX and logs "Invalid r.NGX.DLSS.DLSSPreset value %d" otherwise,
	// falling back to Default. So the -1 / -2 this file used to write were not
	// merely wrong, they were out of range and silently downgraded to Default.
	//
	// Cvar NAME lines — the numbers to grep for, as opposed to the help-text
	// spans a reader may quote instead: r.NGX.DLSS.Enable at :41,
	// r.NGX.DLSS.Preset at :49, r.NGX.DLSSRR.Preset at :70,
	// r.NGX.DLSS.DenoiserMode at :136. (Research/FOR_RESEARCHER.md F22 quotes
	// 66-85 / 87 / 139-146 for the last three; those are the help-text spans and
	// :139 is a help line, not the name.)
	//
	// The usable band is J..O. A-D are "Deprecated, use preset J or K", G-I and
	// N-O are "Do not use - reverts to default behavior", and F is "Legacy
	// preset for UltraPerformance/DLAA. Recommended not to use"
	// (DLSSSettings.h:32-46, the enum's own tooltips). Independently confirmed
	// by NVIDIA's Streamline guide v2.14.1 — the same generation as the
	// installed plugin, per Research/FOR_RESEARCHER.md F14:
	//   "sl::DLSSPreset::ePresetA to ePresetD are no longer available ...
	//    ePresetE and ePresetF are legacy presets. Support for these has been
	//    deprecated."  with the worked example
	//   dlaaPreset/qualityPreset/balancedPreset = ePresetK,
	//   performancePreset = ePresetM, ultraPerformancePreset = ePresetL.
	// The two sources agree value for value, so these are not guesses.
	//
	// ⚠ WHY L IS PINNED, AND WHY THE PREVIOUS "0 IS CORRECT" ARGUMENT WAS WRONG.
	// UDLSSSettings already stores a per-mode preset — DLAA, Quality, Balanced,
	// Performance and UltraPerformance each have their own EDLSSPreset property
	// (DLSSSettings.h:165-186) — and r.NGX.DLSS.Preset is an OVERRIDE on top of
	// whichever mode the render resolution selected (DLSSUpscaler.cpp:409-413).
	// The previous revision wrote 0 (Default) on the stated grounds that "since
	// this class cannot know which mode will be selected, forcing any one value
	// is a coin toss". That premise is FALSE and is refuted by this file: the
	// mode is an explicit parameter of TryApplyDLSSUpscaler
	// (TryApplyDLSSUpscaler(const UGNGameUserSettings&, EGN_AAMode Mode, ...))
	// and IsGNDLSSRow already enumerates all six DLSS rows
	// (DLSSQuality / DLSSBalanced / DLSSPerformance / DLSSUltraPerf /
	// DLSSUltraQuality / DLSSDLAA). The class knows the row. The earlier
	// revision that wrote M "on the Performance row" was wrong for the opposite
	// reason - it pinned a model to a name instead of to the row it was given.
	//
	// AND WRITING 0 WAS MEASURED, NOT ASSUMED. Across 14 preserved logs, 38
	// observations of this cvar read NGXDLSSPreset=Default(0) and ZERO ever read
	// Preset L(12) - because DefaultEngine.ini:490 correctly pins
	// r.NGX.DLSS.Preset=12 and the engine does apply it at boot
	// ("Set CVar [[r.NGX.DLSS.Preset:12]]"), and then the menu's own write at
	// 0x0E lands on top of it and silently replaces 12 with 0. So the ini value
	// the project calls its target (":490 L = 12 Ultra Performance <- the
	// project's target preset") was dead on every single run. A cvar that is
	// written 0 by the menu is not an override that "hands the choice back to
	// the plugin" in any observable sense - it is a silent downgrade from the
	// shipped default, which is exactly what the log count shows.
	//
	// L is also not an arbitrary pick. DLSSSettings.h:43 - "Force preset L,
	// Default preset for UltraPerformance mode. Delivers a sharper, more stable
	// image with less ghosting than Preset J, K but are more expensive
	// performance wise. Preset L is peak performant on RTX 40 series GPUs and
	// above." It is the plugin's own documented default for the mode the project
	// targets, and it is what the ini already asked for.
	//
	// ⚠ WHAT THE NEXT AUTHOR MUST NOT BREAK. Three things, in order of how
	// quietly they break:
	//  1. DO NOT DELETE THIS WRITE. Restoring 0 here looks like a simplification
	//     and is a silent regression back to 38-for-38 Default(0). The write is
	//     what makes the menu's DLSS row mean a specific, named model instead of
	//     an inherited one.
	//  2. DO NOT RE-USE THE 0x0E PRIORITY FOR ANYTHING ELSE. Priority is handed
	//     over only when the player takes ownership of the DLSS surface
	//     (bGNDLSSSurfaceOwned, GNGameUserSettings.h:2079). At 0x03 this write
	//     correctly LOSES to DefaultEngine.ini's 0x05, which is what leaves a
	//     player who never opens the menu on the ini's 12.
	//  3. DO NOT CONSTANT-FOLD THE OFF PATH. The r.NGX.DLSS.Enable=0 write for a
	//     non-DLSS row is a different cvar on a different code path just below,
	//     and it is the only place in the project that can turn DLSS off.
	constexpr int32 GN_DLSSPresetSR_L = 12;
	// -------------------------------------------------------------------------
	// "RR preset F" IS VALID — and it is not the same enum, which is the whole
	// source of the confusion. The plugin declares TWO:
	//
	//   EDLSSPreset    (DLSS-SR)  DLSSSettings.h:29-50
	//   EDLSSRRPreset  (DLSS-RR)  DLSSSettings.h:53-74
	//
	// In EDLSSPreset, F=6 is "Legacy preset for UltraPerformance/DLAA.
	// Recommended not to use" and is consistent with NVIDIA's Streamline guide
	// calling E and F legacy/deprecated. In EDLSSRRPreset, F=6 is
	// "Force preset F, Default model RR2" — it carries a DisplayName, it is
	// NOT Hidden, and it is the DEFAULT RR model. E=5 there is "Latest
	// transformer model (must use if DoF guide is needed)". G through O in the
	// RR enum are all "Do not use - reverts to default behavior" and Hidden.
	//
	// So the researcher's E/F deprecation (FOR_RESEARCHER.md F14, quoting
	// sl::DLSSPreset in the Streamline guide) is correct for SUPER RESOLUTION
	// and does not apply to Ray Reconstruction. Using F for RR is right; using
	// it for SR would be wrong.
	// -------------------------------------------------------------------------
	/**
	 * Writes the plugin upscaler for the selected row, INCLUDING turning it off.
	 *
	 * Returns true when DLSS-SR is the thing now in force. False means the frame
	 * is running engine-native AA, which is a working frame, not a failure.
	 *
	 * ⚠ THE OFF PATH IS THE POINT OF THIS FUNCTION, and it did not exist before
	 * 2026-09-27. The previous version returned false for a non-DLSS row and
	 * wrote nothing at all, so there was no code path in the entire project that
	 * could set r.NGX.DLSS.Enable=0. Selecting TSR therefore left DLSS running,
	 * and the menu's TSR row was a lie in both directions. It is now explicit.
	 *
	 * ⚠ WHAT THIS DOES AND DOES NOT CONTROL. It turns Super Resolution ON or OFF
	 * and clears any inherited model override. It does NOT and cannot select a
	 * quality mode: there is no cvar for one. DLSSUpscaler.cpp:409-413 reads
	 * r.NGX.DLSS.Preset as an override on top of whatever mode the engine picked,
	 * and the mode is chosen from the render resolution fraction
	 * (DLSSUpscaler.cpp:1284-1343 and GetAutoQualityModeFromPixels at
	 * :1356-1372), because the plugin's own modular-feature default is
	 * Quality = Auto, "Use Auto to select best quality setting for a given
	 * resolution" (DLSSUpscalerModularFeature.h:59) and GetCustomSettings
	 * returns null for any view the game has not configured
	 * (DLSSUpscalerModularFeature.cpp:265-278). Writing 0 therefore hands the
	 * choice back to the plugin, which pairs each mode with the model NVIDIA
	 * documents for it — see the EDLSSPreset block above for the full argument
	 * on which value the SR preset carries and why. (The Enable OFF path still
	 * writes 0, as it always has: that is a different cvar and a different
	 * question.)
	 *
	 * ⚠ r.NGX.DLSS.Enable IS WRITTEN ONLY WHEN IT IS NEEDED. A DLSS row with the
	 * plugin missing would write 0, and that is a cvar that does not exist in
	 * that build — SetGNCVarInt would log a spurious "not registered" warning
	 * and report a phantom unapplied cvar. The existing probe answers that case
	 * first, so the only writes that happen are ones whose cvar provably exists.
	 *
	 * @param Priority  0x03 while the project config owns the DLSS surface,
	 *                  0x0E once the player does. See bGNDLSSSurfaceOwned.
	 */
	bool TryApplyDLSSUpscaler(UGNGameUserSettings& Settings, EGN_AAMode Mode, EConsoleVariableFlags Priority)
	{
		// No plugin, no cvars. Nothing to write and nothing to report — writing
		// would produce a "not registered" warning per apply for a build where the
		// feature does not exist, which is noise, not information.
		if (!Settings.IsDLSSAvailable())
		{
			return false;
		}

		if (!IsGNDLSSRow(Mode))
		{
			// ⛔ THE TURN-OFF. This is the write that did not exist anywhere in the
			// project before 2026-09-27 and the one the settings audit was about.
			// Written unverified on purpose, matching the denoiser-mode off path
			// below: 0 is the plugin's own default, so a refusal here is not a
			// discrepancy worth putting in front of the player.
			//
			// It is reached only while the player owns the DLSS surface, so this
			// can never fight Config/DefaultEngine.ini r.NGX.DLSS.Enable=1 at
			// 0x05 — see the Priority parameter and bGNDLSSSurfaceOwned.
			SetGNCVarInt(G_DLSSEnableCVarNames[0], 0, false, Priority);
			return false;
		}

		if (!SetGNCVarInt(G_DLSSEnableCVarNames[0], 1, true, Priority))
		{
			return false;
		}
		// 12 = EDLSSPreset::L, the plugin's documented default for
		// UltraPerformance (DLSSSettings.h:43) and the value
		// Config/DefaultEngine.ini:490 already asks for. See the EDLSSPreset block
		// above for the full argument, including why the previous revision's
		// "write 0 and let the plugin decide" position was refuted by this very
		// function's own signature.
		//
		// It is still written even though the ini already sets 12, because the
		// whole point of the handover is that "the player picked the DLSS row" has
		// to mean a specific model rather than an inherited one - and because
		// writing 0 here was measured to win over the ini's 12 and produce 38
		// observations of Default(0) and none of Preset L(12). At 0x03 this write
		// loses to the ini's 0x05 and the ini's 12 stands for a player who never
		// opens the menu; at 0x0E (bGNDLSSSurfaceOwned) it is the authority.
		// SetGNCVarInt records its own failure, so there is nothing to add here.
		//
		// ⚠ DO NOT REVERT THIS TO 0. See "WHAT THE NEXT AUTHOR MUST NOT BREAK"
		// in the EDLSSPreset block above; item 1 is this line.
		if (!SetGNCVarInt(G_DLSSPresetCVarNames[0], GN_DLSSPresetSR_L, true, Priority))
		{
			return false;
		}
		return true;
	}

	/** Same contract as TryApplyDLSSUpscaler, for the FSR plugin. */
	bool TryApplyFSRUpscaler(const UGNGameUserSettings& Settings, EGN_AAMode Mode)
	{
		if (!IsGNFSRRow(Mode) || !Settings.IsFSRAvailable())
		{
			return false;
		}
		IConsoleVariable* Quality = FindGNConsoleVariable(G_FSRQualityCVarNames, G_FSRQualityCVarCount);
		if (!Quality)
		{
			return false;
		}
		// ⚠ Same honesty rule as the DLSS rows: the first FSR row is the one a
		// menu shows, and the plugin is left to resolve the quality itself. The
		// 0/1/2 ordering below is what UE's FSR plugin is documented to use, but
		// it is UNVERIFIED here because the plugin is not installed — this only
		// ever runs behind the probe above, and it is written as one value rather
		// than three promises the class cannot keep.
		Quality->Set(0, ECVF_SetByGameSetting);
		if (Quality->GetInt() != 0)
		{
			// Report the name that actually resolved, not the first candidate:
			// the whole point of the candidate list is that it may not be [0].
			GNNoteUnapplied(IConsoleManager::Get().FindConsoleObjectName(Quality));
			return false;
		}
		return true;
	}
}


void UGNGameUserSettings::ApplyGraphicsSettings()
{
	if (!GEngine)
	{
		return;
	}

	// ⛔ PROVENANCE IS PART OF OWNERSHIP, and this is where a pre-fix profile is
	// demoted. bGNDLSSSurfaceOwned is persisted, but the build that shipped
	// before this fix wrote `true` from SetToDefaults on every boot, so a
	// persisted true without a current GNDLSSOwnershipSchema proves nothing (see
	// the header). Clearing it here — before any branch below reads it — is what
	// keeps the owner path from applying a stale AA row; the SaveConfig at the
	// end of this function then rewrites the section, so the disk agrees with
	// the runtime afterwards. The line logs only when it actually demotes, so a
	// genuinely config-owned profile stays quiet.
	if (bGNDLSSSurfaceOwned && !IsDLSSSurfaceOwnedByPlayer())
	{
		bGNDLSSSurfaceOwned = false;
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings DLSS ownership cleared persisted=1 schema=%d reason=no-player-action-recorded-under-the-current-schema profile=config-owned"),
			GNDLSSOwnershipSchema);
	}

	GNBeginApplyVerification();

	// -----------------------------------------------------------------------
	// The AA / DLSS write priority, and the one condition this whole function
	// hangs on.
	//
	// ⚠ WHY 0x0E AND NOT 0x03. 0x03 (ECVF_SetByGameSetting) is right for a user
	// preference and is what the engine itself uses for one
	// (GameUserSettings.cpp:439, :529, :810) — but it LOSES to
	// Config/DefaultEngine.ini [SystemSettings], which lands at 0x05
	// (SystemSettings.cpp:80) and pins r.AntiAliasingMethod (DefaultEngine.ini
	// :387), r.NGX.DLSS.Enable (:480) and r.NGX.DLSS.Preset (:490). Measured,
	// not assumed: NightWithGrandpa.log:2525 records the class requesting
	// preset 0 and getting 12, because the ini outranked it. A device profile
	// outranks both (DefaultDeviceProfiles.ini:296 pins r.AntiAliasingMethod=4
	// at 0x07).
	//
	// 0x0E is ECVF_SetByCode, the DEFAULT argument of IConsoleVariable::Set
	// (IConsoleManager.h:766) and the engine's own label for "C++ decided this"
	// — UnrealClient.cpp:1674, GameViewportClient.cpp:1644 and others. Epic's
	// own game-settings class escalates to it for exactly this reason, choosing
	// between the two by provenance at GameUserSettings.cpp:1174:
	//   CVarHDROutputEnabled->Set(1, bFromUserSettings ? ECVF_SetByGameSetting
	//                                                   : ECVF_SetByCode);
	// That call site is the precedent this change is built on. It is NOT
	// ECVF_SetByGameOverride (0x09), which would also outrank the ini: a
	// whole-source search of Engine/Source finds exactly one occurrence of that
	// identifier — its own declaration at IConsoleManager.h:173 — and zero call
	// sites, so building on it would be inventing a mechanism.
	//
	// 0x0E still loses only to ECVF_SetByTemp (0x0F) and ECVF_SetByConsole
	// (0x10), i.e. to a manual console command. That is deliberate: the project's
	// own audit workflow is SearchCVars plus a typed override, and a debug
	// override that a menu could outrank would be useless.
	//
	// ⚠ AND ONLY WHEN THE PLAYER OWNS IT. bGNDLSSSurfaceOwned is now persisted
	// (header), so "false" means no player choice is recorded for this profile —
	// none was made, OR the persisted flag predates GNDLSSOwnershipSchema and was
	// written by the pre-fix boot (the normalisation at the top of this function
	// has already demoted that case). Either way this function writes NONE of
	// r.AntiAliasingMethod / r.NGX.DLSS.Enable / .Preset / .DenoiserMode: the
	// project config is left in sole charge and a player who never opens the
	// menu gets the shipped default (log:647-654, log:2813 DLSS-SR=1 DLSS-RR=1)
	// byte for byte. When the player does own it, every one of those writes
	// escalates to ECVF_SetByCode, where the ini's 0x05 cannot outrank it.
	const EConsoleVariableFlags AAWritePriority = ECVF_SetByCode;

	// -----------------------------------------------------------------------
	// THE 5.9 SHARED LUMEN BACKEND, reconciled before anything reads it.
	//
	// UE 5.9 registers ONE r.Lumen.HardwareRayTracing for GI and reflections
	// (LumenHardwareRayTracingCommon.cpp:18-31), so software GI together with
	// Ray Traced reflections is not representable. Both switches used to write
	// the shared cvar and the later arm silently won; the persisted GIMode
	// could then say LumenSW while the cvar held 1, which is the row-is-a-lie
	// defect D9 names. The rule now: the row the player touched most recently
	// wins and the other field is reconciled here, logged, and saved with the
	// rest of the apply. At boot nobody has touched either row
	// (bGILumenBackendChosen is false), so the documented resolution holds —
	// hardware whenever any row asks for it.
	// -----------------------------------------------------------------------
	if (GIMode == EGN_GIMode::LumenSW && ReflectionsMode == EGN_Reflections::RayTraced)
	{
		if (bGILumenBackendChosen)
		{
			ReflectionsMode = EGN_Reflections::Lumen;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] settings reflections coerced requested=RayTraced applied=Lumen ")
				TEXT("reason=software-GI-owns-the-shared-lumen-backend"));
		}
		else
		{
			GIMode = EGN_GIMode::LumenHW;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] settings GI coerced requested=LumenSW applied=LumenHW ")
				TEXT("reason=ray-traced-reflections-need-the-shared-hardware-backend"));
		}
	}

	// -----------------------------------------------------------------------
	// Anti-aliasing
	//
	// EAntiAliasingMethod (SceneUtils.h:44): None=0 FXAA=1 TemporalAA=2 MSAA=3
	// TSR=4 SMAA=5. There is NO DLSS member in UE 5.9 either — re-read this
	// pass in the installed tree at SceneUtils.h:44-53 — and nobody may write
	// 6. (The "5.8" this sentence used to end at was the tree the rest of the
	// block was measured in; the enum itself is unchanged.)
	//
	// The previous revision forced `r.AntiAliasingMethod 0` on the plugin path
	// "so the plugin's upscaler is the only thing sampling the frame". That is
	// contradicted by the installed plugin: DLSS registers itself as the
	// ViewFamily's ITemporalUpscaler (DLSSUpscaler.cpp:1345-1347), which is what
	// actually takes over the upsample, and its modular-feature setup puts
	// AAM_TSR on the view with the comment "The TSR is required for the DLSS"
	// (DLSSUpscalerModularFeature.cpp:300-302). AAM_None would contradict the
	// plugin's own requirement, and 4 is also what
	// Config/DefaultEngine.ini:387 ([SystemSettings]) already ships, so leaving
	// TSR in place is both correct and the lower-risk choice. (The citation was
	// ":324", which is r.Substrate=True in the current file — re-measured this
	// pass, together with :480 Enable, :490 Preset, :497 DenoiserMode.)
	//
	// ⚠ r.TemporalAA.Upscaler IS the switch that lets a third-party plugin take
	// the upscaler slot, and this class deliberately does NOT write it.
	// Registered at Runtime/Renderer/Private/PostProcess/TemporalAA.cpp:62
	// (int32, default 1, ECVF_RenderThreadSafe), help verbatim:
	//   "0: Forces the default temporal upscaler of the renderer;
	//    1: GTemporalUpscaler which may be overridden by a third party plugin
	//       (default)."
	// ⚠ This comment previously gave the path as Runtime/Engine/Private/
	// TemporalAA.cpp, which does not exist. The whole-file doctrine is that a
	// registration site is the only acceptable evidence for a cvar, so a wrong
	// path in that role is a defect, not a typo.
	// It is 1 on this build (live registry), which is what allows DLSS to
	// override. Writing 0 here would explicitly switch DLSS OFF. DLSS is
	// therefore reached by r.TemporalAA.Upscaler=1 + r.NGX.DLSS.Enable=1, not
	// by any r.AntiAliasingMethod value — see Research/FOR_RESEARCHER.md F22.
	// -----------------------------------------------------------------------
	// ⛔ D9 — THE LAUNCH-APPLY CONTRACT, decided before the row is mapped.
	//
	// Requested* is what this apply found persisted. AAMode / bRayReconstruction
	// are then rewritten to what this machine can actually deliver, so the field
	// and the cvars agree at the end of every apply and at every launch. This is
	// also D10's invariant re-checked at the boundary rather than trusted from a
	// setter: a persisted RR=true riding on a non-DLSS AA row must not survive
	// into a DenoiserMode write.
	//
	// Owner=false (no player has chosen an AA/RR row in this profile): the
	// project config is authoritative, so nothing is written here and the fields
	// are reconciled FROM the live cvars. That is what makes a fresh profile
	// show the shipped DLSS default instead of a TSR field, and a machine
	// without the plugin show TSR instead of a DLSS field. A request this
	// machine cannot deliver is RECORDED (D9 requirement 3), not swallowed.
	//
	// Owner=true: the persisted rows are the request and the writes below are
	// escalated to ECVF_SetByCode. Every coercion is recorded through
	// GNNoteUnapplied, so no row is left claiming a mode the apply is about to
	// contradict.
	// -----------------------------------------------------------------------
	const EGN_AAMode RequestedAA = AAMode;
	const bool bRequestedRR = bRayReconstruction;
	const bool bDLSSAvailableNow = IsDLSSAvailable();

	// ⛔ AND THE PROBE IS ONLY VALID AFTER THE MODULE PHASE. The DLSS module
	// loads at PostEngineInit (LaunchEngineLoop.cpp:5005), which is AFTER the
	// engine's boot apply inside GEngine->Init (:4970). During that apply
	// IsDLSSAvailable() is false on EVERY machine — capable or not — and
	// ReadLiveAAState sees only r.AntiAliasingMethod because r.NGX.DLSS.* do
	// not exist yet. Trusting either there would coerce the shipped DLSS
	// default to TSR (and latch it) on a capable machine, and would overwrite
	// the loaded fields from a state that does not yet contain DLSS. GIsRunning
	// is set at :5068, after every module phase, so it is the exact boundary:
	// false means leave the surface untouched and let the post-init re-apply
	// (HandleEngineLoopInitComplete) do this work with a meaningful probe.
	const bool bDLSSProbeTrustworthy = GIsRunning;

	if (bGNDLSSSurfaceOwned && bDLSSProbeTrustworthy)
	{
		if (IsGNDLSSRow(AAMode) && !bDLSSAvailableNow)
		{
			AAMode = EGN_AAMode::TSR;
			GNNoteUnapplied(G_DLSSRowRefusalName);
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] settings AA coerced requested=%s applied=TSR reason=this-build-has-no-DLSS-plugin"),
				*GNModeName(RequestedAA));
		}
		else if (IsGNFSRRow(AAMode) && !IsFSRAvailable())
		{
			AAMode = EGN_AAMode::TSR;
			GNNoteUnapplied(G_FSRRowRefusalName);
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] settings AA coerced requested=%s applied=TSR reason=this-build-has-no-FSR-plugin"),
				*GNModeName(RequestedAA));
		}

		if (bRayReconstruction)
		{
			// D10, direction 2 re-checked. Two independent ways RR cannot run:
			// no DLSS upscaling underneath it, or no ray-traced signal for the
			// denoiser to rebuild.
			if (!IsGNDLSSRow(AAMode))
			{
				bRayReconstruction = false;
				GNNoteUnapplied(G_DLSSRRRefusalName);
				UE_LOG(LogGNLog, Log,
					TEXT("[GNLog] settings RR coerced requested=1 applied=0 reason=the-AA-row-is-not-DLSS applied_AA=%s"),
					*GNModeName(AAMode));
			}
			else if (!IsRayReconstructionAvailable())
			{
				bRayReconstruction = false;
				GNNoteUnapplied(G_DLSSRRRefusalName);
				UE_LOG(LogGNLog, Log,
					TEXT("[GNLog] settings RR coerced requested=1 applied=0 reason=no-ray-traced-signal-on-this-machine"));
			}
		}
	}
	else if (bDLSSProbeTrustworthy)
	{
		EGN_AAMode LiveAA = EGN_AAMode::TSR;
		bool bLiveRR = false;
		ReadLiveAAState(LiveAA, bLiveRR);
		AAMode = LiveAA;
		bRayReconstruction = bLiveRR;

		// The persisted/default request named something this machine cannot
		// deliver. The fields above already tell the truth; this is the record
		// that the truth was not the request.
		if (IsGNDLSSRow(RequestedAA) && !bDLSSAvailableNow)
		{
			GNNoteUnapplied(G_DLSSRowRefusalName);
		}
		if (bRequestedRR && !bLiveRR && !bDLSSAvailableNow)
		{
			GNNoteUnapplied(G_DLSSRRRefusalName);
		}
	}

	// ⛔ NOTHING IS WRITTEN WHILE THE PROJECT CONFIG OWNS THE SURFACE. That is
	// the other half of the D9 contract above: config ownership means the ini's
	// AA/DLSS block IS the runtime state, so the only correct action is the
	// read-back below. Writing it at 0x03 would be refused by the ini's 0x05 and
	// read back as matching — a no-op that looks like a successful write — and
	// writing 0 or 2 for a player who never chose anything would be a refusal
	// the player must be told about.
	//
	// The return values are deliberately NOT inspected. SetGNCVarInt records its
	// own verification failure, so a stronger source is already in the staging
	// array; checking the bool here as well would be a second, redundant path to
	// one outcome.
	bool bDLSSModeSelected = false;
	if (bGNDLSSSurfaceOwned && bDLSSProbeTrustworthy)
	{
		// D5 — computed HERE, where it is used, instead of above the guard. It
		// is read by this branch only: the config-owned path writes no
		// r.AntiAliasingMethod at all, which is the paragraph above.
		//
		// 4 (TSR) is also the fallback for every plugin row, so a request for an
		// absent upscaler degrades to a working frame rather than to nothing.
		// The plugin does not own r.AntiAliasingMethod, it owns the
		// temporal-upscaler slot.
		int32 AAMethod = 4;
		switch (AAMode)
		{
		case EGN_AAMode::Off:		AAMethod = 0; break;
		case EGN_AAMode::TAA:		AAMethod = 2; break;
		case EGN_AAMode::TSR:		AAMethod = 4; break;
		default:					AAMethod = 4; break; // plugin modes fall back to TSR
		}

		SetGNCVarInt(TEXT("r.AntiAliasingMethod"), AAMethod, true, AAWritePriority);

		// One call, one result — the Ray Reconstruction write immediately below
		// needs to know whether DLSS is actually running before it touches the
		// denoiser mode.
		bDLSSModeSelected = TryApplyDLSSUpscaler(*this, AAMode, AAWritePriority);
		if (!bDLSSModeSelected && !TryApplyFSRUpscaler(*this, AAMode))
		{
			UE_LOG(LogTemp, Verbose, TEXT("GN settings: no plugin upscaler for the selected mode; running engine-native AA %d."), AAMethod);
		}

		// -------------------------------------------------------------------
		// DLSS Ray Reconstruction — the denoiser half of the same decision.
		//
		// RR is selected by the DENOISER MODE on the shared enable switch, not
		// by an RR-specific switch: r.NGX.DLSS.DenoiserMode 0 = SR, 1 = RR
		// (DLSSUpscaler.cpp:135; the plugin's help text says "1: Enable
		// DLSS-SR or DLSS-RR. Use r.NGX.DLSS.DenoiserMode to switch between").
		// The cvar this used to write, r.Streamline.DLSSRR.Enable, exists in
		// neither the installed plugin nor Streamline.
		//
		// ⛔ IT LIVES HERE, NOT AFTER THE SHADOWS BLOCK, because it is one
		// decision with the AA row and because the read-back below has to see
		// the write to report requested vs applied honestly. The block that
		// used to sit below asked "is DLSS live?" and applied RR on top of an
		// AA row that said TSR; this version takes the answer from the owner of
		// the surface instead.
		// -------------------------------------------------------------------
		// D4 — NO SECOND IsRayReconstructionAvailable() PROBE HERE. The owner
		// block above already coerced bRayReconstruction to false when this
		// machine has no ray-traced signal (its `else if` arm), and this code
		// runs in the same pass, so a true bRayReconstruction at this point is
		// already known deliverable. Re-probing would be a second source of
		// truth for one fact.
		const bool bDLSSRROn = bRayReconstruction && bDLSSModeSelected;
		// Turning it off is written without verification: 0 is the plugin's own
		// default, so a refusal there is not a discrepancy worth reporting. Only
		// the turn-ON is verified, and a failure there is recorded by
		// SetGNCVarInt itself.
		//
		// ⛔ AND THE WRITE ONLY HAPPENS WHERE THE CVAR EXISTS. IsDLSSAvailable()
		// is precisely "the plugin registered Enable, Preset AND DenoiserMode"
		// (see its definition), so this skips on a machine without the plugin.
		// Without the guard, the latch a mid-session Restore Defaults takes on
		// such a machine would write a missing cvar on every apply, and
		// SetGNCVarInt records a
		// missing cvar as an unapplied refusal — a phantom that would pin
		// DidLastApplyTakeEffect() to false on exactly the machine D9's
		// requirement 3 is about. Nothing is being refused here: the AA row is
		// TSR and no DLSS was requested.
		if (IsDLSSAvailable())
		{
			SetGNCVarInt(G_DLSSDenoiserModeCVarNames[0], bDLSSRROn ? 1 : 0, bDLSSRROn, AAWritePriority);
		}
	}

	// D9 requirement 4 — every outcome is observable, and the numbers are the
	// REGISTRY's, not this class's intentions. In player ownership a refused
	// write therefore shows up as applied != requested, next to the refusal
	// SetGNCVarInt already staged; in config ownership `applied` is what the
	// project config actually delivered.
	if (bDLSSProbeTrustworthy)
	{
		EGN_AAMode AppliedAA = AAMode;
		bool bAppliedRR = bRayReconstruction;
		ReadLiveAAState(AppliedAA, bAppliedRR);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings AA requested=%s applied=%s rr_requested=%d rr_applied=%d owner=%s"),
			*GNModeName(RequestedAA), *GNModeName(AppliedAA),
			bRequestedRR ? 1 : 0, bAppliedRR ? 1 : 0,
			bGNDLSSSurfaceOwned ? TEXT("player") : TEXT("config"));
	}
	else
	{
		// D9 requirement 4 applies at boot too: say the surface could not be
		// measured yet, rather than printing an `applied` value read from a
		// registry that does not contain DLSS at that moment.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings AA deferred requested=%s rr_requested=%d reason=the-DLSS-module-loads-after-the-engine-boot-apply"),
			*GNModeName(RequestedAA), bRequestedRR ? 1 : 0);
	}

	// -----------------------------------------------------------------------
	// Global Illumination
	// EDynamicGlobalIlluminationMethod: None=0, Lumen=1, ScreenSpace=2, Plugin=3.
	// Lumen stays the GI method in every mode below; the hardware flag only
	// switches the tracing backend, and the path tracer is a ray-trace BACKEND
	// for the Lumen integrator, not a replacement GI method. (The previous code
	// set r.DynamicGlobalIlluminationMethod 0 — i.e. None — for PathTracing,
	// which switched dynamic GI off entirely while claiming to enable it.)
	//
	// r.PathTracing is NOT written: it is ECVF_ReadOnly (PathTracing.cpp:7) and
	// the write was refused with "Error: r.PathTracing is read only!" on every
	// apply. IsPathTracingAvailable() reports the boot-time truth instead.
	// -----------------------------------------------------------------------
	switch (GIMode)
	{
	case EGN_GIMode::LumenSW:
		SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
		SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing"), 0);
		SetGNCVarInt(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 1);
		break;

	case EGN_GIMode::LumenHW:
		SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
		SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing"), 1);
		SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing.LightingMode"), 0);
		SetGNCVarInt(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 1);
		break;

	case EGN_GIMode::PathTracing:
		SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
		SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing"), 1);
		SetGNCVarInt(TEXT("r.Lumen.HardwareRayTracing.LightingMode"), 0);
		// Mesh SDF tracing is a software-tracing refinement; the path tracer
		// replaces the gather, so it is off in this mode.
		SetGNCVarInt(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 0);
		// r.PathTracing cannot be set from here — see the note above.
		if (!IsPathTracingAvailable())
		{
			GNNoteUnapplied(G_PathTracingCVarName);
		}
		break;

	default:
		// N1 — a persisted value outside EGN_GIMode is a recorded no-write,
		// not silence. Nothing below an out-of-range enum can be trusted, so
		// no GI cvar is touched: writing a guess would select a renderer the
		// player never asked for. The refusal is named so the menu's
		// "requested but not applied" line can show it.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] settings GI refused persisted=%d applied=none reason=the-persisted-value-is-not-an-EGN_GIMode"),
			static_cast<int32>(GIMode));
		GNNoteUnapplied(G_GIModeRefusalName);
		break;
	}

	// -----------------------------------------------------------------------
	// Reflections
	// EReflectionMethod: None=0, Lumen=1, ScreenSpace=2.
	// (The previous code set 0 for ScreenSpace, which is None — i.e. it
	// DISABLED reflections instead of selecting screen-space ones.)
	//
	// ⛔ 5.8 -> 5.9 SEMANTIC COLLAPSE — the per-reflection hardware toggle is
	// GONE, and this is a documented consequence rather than an oversight.
	// 5.8 registered r.Lumen.Reflections.HardwareRayTracing as its own switch.
	// 5.9 registers no such base cvar — only sub-cvars: .Bias/.NormalBias/
	// .BucketMaterials/.HitLighting/.FarField at
	// LumenReflectionHardwareRayTracing.cpp:25,:32,:39,:46,:53, plus
	// .Translucent.MaxRefractionBounces and .FirstPersonMinimumHitDistance at
	// LumenReflectionTracing.cpp:196 and :203 — so a write to
	// the base name is an unregistered-cvar refusal, which SetGNCVarInt records
	// via GNNoteUnapplied and which then poisons DidLastApplyTakeEffect() for
	// every commit, even ones whose writable cvars all landed.
	//
	// In 5.9 the Lumen tracing backend is ONE shared switch,
	// r.Lumen.HardwareRayTracing (registered LumenHardwareRayTracingCommon.cpp:18-31,
	// default 1, ECVF_Scalability; read by Lumen::UseHardwareRayTracing at
	// :171-177), and reflections gate their hardware path on it exactly as GI
	// does (LumenReflectionTracing.cpp:340, :1351). CONSEQUENCE: a mixed
	// configuration — software GI with hardware reflections, or the reverse —
	// is no longer representable. The class resolves toward hardware whenever
	// ANY row requests it (the bNeedsHW rule below), and the GI row
	// owns the global on every apply. The Lumen arm therefore must NOT write 0
	// here: that would work only by also downgrading GI, silently overriding
	// the GI row's backend choice.
	// -----------------------------------------------------------------------
	switch (ReflectionsMode)
	{
	case EGN_Reflections::ScreenSpace:
		// SSR does not touch Lumen tracing at all, so no backend switch is
		// written: r.ReflectionMethod=2 alone selects the path.
		SetGNCVarInt(TEXT("r.ReflectionMethod"), 2);
		SetGNCVarInt(TEXT("r.Lumen.Reflections.Allow"), 0);
		break;

	case EGN_Reflections::Lumen:
		// Lumen reflections with a backend inherited from the shared Lumen
		// switch — software unless hardware is selected by the GI row, or by the
		// reconciliation when this row was touched last. See the block comment
		// above for why this arm cannot pin software on its own in 5.9.
		SetGNCVarInt(TEXT("r.ReflectionMethod"), 1);
		SetGNCVarInt(TEXT("r.Lumen.Reflections.Allow"), 1);
		break;

	case EGN_Reflections::RayTraced:
		// The row's own label is "Ray Traced (HW)", and in 5.9 that is delivered
		// by the SHARED r.Lumen.HardwareRayTracing switch — which this arm does
		// NOT write. D3: the write that used to sit here duplicated the GI arm's
		// and was guaranteed redundant by the reconciliation at the top of this
		// function. RayTraced + LumenSW cannot reach this switch: it is resolved
		// before any of them runs (GI coerced to LumenHW when the GI row was
		// touched last, this row coerced to Lumen when it was), so a RayTraced
		// arm here implies GIMode is LumenHW or PathTracing and the GI arm has
		// already written 1. The one exception is an out-of-range persisted
		// GIMode: the GI switch refuses that (the N1 default writes nothing),
		// and this arm then writes no backend either — a corrupted profile must
		// not be "repaired" by a side effect of the reflections row. A second
		// writer here is how the two arms could disagree again — the exact
		// defect the bGILumenBackendChosen reconciliation exists to end.
		SetGNCVarInt(TEXT("r.ReflectionMethod"), 1);
		SetGNCVarInt(TEXT("r.Lumen.Reflections.Allow"), 1);
		break;

	default:
		// N1 — same rule as the GI switch: an out-of-range persisted value is
		// a recorded no-write. r.ReflectionMethod and the Lumen allow switch
		// are left exactly as the ini delivered them.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] settings reflections refused persisted=%d applied=none reason=the-persisted-value-is-not-an-EGN_Reflections"),
			static_cast<int32>(ReflectionsMode));
		GNNoteUnapplied(G_ReflectionsModeRefusalName);
		break;
	}

	// -----------------------------------------------------------------------
	// Shadows
	// EShadowMapMethod: ShadowMaps=0, VirtualShadowMaps=1, must match
	// r.Shadow.Virtual.Enable. VSM requires Nanite-class hardware, so the Low
	// tier coerces the choice to CSM.
	// -----------------------------------------------------------------------
	const bool bNaniteAvailable = GetQualityTier() != EGN_QualityTier::Low;

	// -----------------------------------------------------------------------
	// Nanite geometry
	//
	// ⛔ THIS IS THE ONE ROW THAT WRITES ITS OWN FEATURE cvAR, and it is worth
	// being explicit about why that is not an inconsistency. Every other row here
	// is either a view-layer switch (GI method, reflection method, VSM) or a
	// plugin-owned surface (DLSS, Reflex, FG) that this class may not write
	// directly. r.Nanite is neither: it is a plain registered cvar, writable, at
	// StaticMeshSceneProxy.cpp:109-118
	//     TAutoConsoleVariable<int32> CVarRenderNaniteMeshes(
	//         TEXT("r.Nanite"), 1,
	//         TEXT("Render static meshes using Nanite."),
	//         FConsoleVariableDelegate::CreateLambda([](IConsoleVariable*)
	//             { FGlobalComponentRecreateRenderStateContext Context; }),
	//         ECVF_Scalability | ECVF_RenderThreadSafe);
	// so SetGNCVarInt is the correct and sufficient writer. SetGNCVarInt also
	// READS IT BACK, which is what turns "the menu accepted the click" into "the
	// renderer now sees the value" - the receipt no row in this project had
	// before.
	//
	// NOTE THE TWO NAMES ARE DIFFERENT THINGS and must not be conflated: the
	// local bNaniteAvailable above is the QUALITY TIER's documented meaning
	// ("this tier asks for Nanite-class hardware", and it gates VSM at the
	// EffectiveShadows coercion below),
	// while bNaniteEnabled is the PLAYER'S CHOICE. This block writes the player's
	// choice; the line above is left exactly as it was.
	//
	// The write is skipped when the platform cannot do Nanite at all, rather than
	// writing a 1 the renderer would ignore - and the gate is the same one the
	// menu greys the row with, so the two can never disagree.
	if (IsNaniteHardwareAvailable())
	{
		SetGNCVarInt(TEXT("r.Nanite"), bNaniteEnabled ? 1 : 0, true,
			bGNNaniteSurfaceOwned ? ECVF_SetByCode : ECVF_SetByGameSetting);
	}
	else
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings nanite SKIPPED: platform has no Nanite support, r.Nanite left at engine default"));
	}

	EGN_Shadows EffectiveShadows = ShadowsMode;
	if (!bNaniteAvailable && EffectiveShadows == EGN_Shadows::VSM)
	{
		EffectiveShadows = EGN_Shadows::CSM;
	}
	switch (EffectiveShadows)
	{
	case EGN_Shadows::CSM:
		SetGNCVarInt(TEXT("r.Shadow.Virtual.Enable"), 0);
		SetGNCVarInt(TEXT("r.RayTracing.Shadows"), 0);
		break;

	case EGN_Shadows::VSM:
		SetGNCVarInt(TEXT("r.Shadow.Virtual.Enable"), 1);
		SetGNCVarInt(TEXT("r.RayTracing.Shadows"), 0);
		break;

	case EGN_Shadows::RayTraced:
		SetGNCVarInt(TEXT("r.Shadow.Virtual.Enable"), 0);
		SetGNCVarInt(TEXT("r.RayTracing.Shadows"), 1);
		break;

	default:
		// N1 — the third switch gets the same rule. The VSM->CSM substitution
		// above can only rewrite a value that IS VSM, so an out-of-range
		// persisted value reaches here unchanged; no shadow cvar is written and
		// the refusal is named.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] settings shadows refused persisted=%d applied=none reason=the-persisted-value-is-not-an-EGN_Shadows"),
			static_cast<int32>(EffectiveShadows));
		GNNoteUnapplied(G_ShadowsModeRefusalName);
		break;
	}

	// -----------------------------------------------------------------------
	// DLSS Ray Reconstruction is written in the AA section above, as one
	// decision with the AA row (D9/D10). It is deliberately NOT re-derived
	// here: the two writers that used to exist were how a TSR row could leave
	// r.NGX.DLSS.DenoiserMode=1 behind it for a whole session.
	// -----------------------------------------------------------------------


	// -----------------------------------------------------------------------
	// Hardware RT master switch and Nanite — NOT written, and this is the fix
	// rather than a gap. Both are ECVF_ReadOnly:
	//   r.RayTracing                DeferredShadingRenderer.cpp:277
	//   r.RayTracing.EnableOnDemand  RenderUtils.cpp:55
	//   r.Nanite.ProjectEnabled      RenderUtils.cpp:36
	// and the previous GEngine->Exec writes were refused outright, logging
	// "Error: r.RayTracing is read only!" and two siblings on every apply.
	//
	// The RT master stays on because boot-time config already asks for it:
	// Config/DefaultEngine.ini [SystemSettings] r.RayTracing=True and
	// DefaultDeviceProfiles.ini [Windows_D3D12 DeviceProfile] +CVars=r.RayTracing=1.
	// The ini path calls IConsoleVariable::Set directly (ConfigUtilities.cpp:365)
	// and does not consult the read-only flag, which is why config works and the
	// menu never could. Per-feature control still comes from the three writable
	// switches above (Lumen HW RT, Lumen reflections HW RT, r.RayTracing.Shadows),
	// which is what actually decides whether any RT pass is scheduled.
	// -----------------------------------------------------------------------
	const bool bNeedsHW = (GIMode == EGN_GIMode::LumenHW || GIMode == EGN_GIMode::PathTracing)
		|| ReflectionsMode == EGN_Reflections::RayTraced
		|| EffectiveShadows == EGN_Shadows::RayTraced;

	// --- MegaLights ---
	// ⛔ 5.9 removed MegaLights software tracing. r.MegaLights.SoftwareRayTracing.Allow
	// does not exist in this engine version (zero registrations across
	// Renderer\Private), and the only tracing switch is
	// r.MegaLights.HardwareRayTracing (registered MegaLights\MegaLightsRayTracing.cpp:148-153,
	// default 1), which IsHardwareRayTracingSupported at :347-357 requires to be
	// nonzero. So with the switch at 0 MegaLights cannot render AT ALL — there is
	// no software path to fall back to. This write is the single owner of the
	// backend; EnableForProject alone no longer selects one.
	SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), bNaniteAvailable ? 1 : 0);
	SetGNCVarInt(TEXT("r.MegaLights.HardwareRayTracing"), bNeedsHW ? 1 : 0);

	// -----------------------------------------------------------------------
	// RT scene construction - r.RayTracing.Scene.BuildMode
	//
	// ⛔ THIS IS THE SETTING THAT DECIDES WHETHER "RAY TRACING IS ON" IS TRUE.
	// Everything above it selects WHICH ray-traced effects are wanted.
	// BuildMode is what makes the renderer build an RT scene AT ALL, and without
	// a scene every one of those effects silently does nothing.
	//
	// WHY IT WAS 0 IN THE ARM-1 SOAK, measured this session:
	//   Config/DefaultScalability.ini:256 sets r.RayTracing.Scene.BuildMode=0
	//   inside [GlobalIlluminationQuality@2] (that section starts at :211), and
	//   ApplyQualityTier maps EGN_QualityTier::Reference -> OverallLevel = 2
	//   (its switch, and that mapping predates this block).
	// So the shipped quality tier applied a scalability level whose whole purpose
	// is to say "do not build an RT scene", while the boot log cheerfully printed
	// "Ray tracing is enabled (dynamic)". RenderUtils.cpp:1032 prints neither
	// BuildMode nor whether a scene exists, so that line was never evidence of
	// anything - it reports the requested mode, not the built scene.
	// The other three levels are consistent with each other: @0 -> 0 (:164/:170),
	// @1 -> 0 (:206), @3 -> 1 (:305). Only @2 disagreed with its own tier.
	//
	// WHY bNeedsHW AND NOT bNaniteAvailable. BuildMode is the RENDERER'S switch,
	// and the question it answers is "does this machine have ray-tracing
	// hardware", which is what bNeedsHW already means and already gates three
	// other RT cvars on. bNaniteAvailable is the quality tier's word about
	// Nanite-class hardware; a project with Nanite switched OFF entirely still
	// gets ray-traced shadows and ray-traced reflections, and keying scene
	// construction off Nanite would silently strip those. Same reason it is not
	// gated on the Nanite row at all - this is a different feature.
	SetGNCVarInt(TEXT("r.RayTracing.Scene.BuildMode"), bNeedsHW ? 1 : 0);

	GNEndApplyVerification(*this);

	SaveConfig();
}

// ---------------------------------------------------------------------------
// Quality tier
// ---------------------------------------------------------------------------

void UGNGameUserSettings::ApplyQualityTier()
{
	if (!GEngine)
	{
		return;
	}

	GNBeginApplyVerification();

	// The tier selects the engine's own overall scalability level. All the
	// per-cvar values behind those groups live in the project's
	// DefaultScalability.ini — this function must not restate them.
	//
	// High and Ultra both land on 3. That is deliberate and matches
	// DefaultScalability.ini: the two tiers differ by the values they request
	// on top (Ultra asks for 100% internal resolution and a larger streaming
	// pool), not by the sg.* level.
	int32 OverallLevel = 2;
	switch (QualityTier)
	{
	case EGN_QualityTier::Low:			OverallLevel = 0; break;
	case EGN_QualityTier::Medium:		OverallLevel = 1; break;
	case EGN_QualityTier::High:			OverallLevel = 3; break;
	case EGN_QualityTier::Ultra:		OverallLevel = 3; break;
	case EGN_QualityTier::Reference:	OverallLevel = 2; break;
	}
	// Stages the level into ScalabilityQuality. It does NOT push it — see the
	// RV02-03 note at the read-back below.
	SetOverallScalabilityLevel(OverallLevel);

	// Tier-owned cvars that no sg.* group covers.
	//
	// ⚠ r.Nanite.ProjectEnabled, r.RayTracing and r.PathTracing are NOT written
	// in any tier. All three are ECVF_ReadOnly (RenderUtils.cpp:36,
	// DeferredShadingRenderer.cpp:277, PathTracing.cpp:7) and the previous
	// GEngine->Exec writes were refused with "Error: ... is read only!" on every
	// apply. A tier therefore cannot switch Nanite or the RT master off from
	// here; the only legitimate setter is a boot-time source. The Low floor's
	// "no Nanite, no RT" promise is consequently NOT delivered by this class —
	// see the lane report, it needs a device profile, and r.Nanite.ProjectEnabled
	// is not ECVF_Scalability so it cannot go in an sg.* group either.
	int32 PoolSizeMB = 0;
	switch (QualityTier)
	{
	case EGN_QualityTier::Low:
		// SM6 hardware with no RT cores.
		//
		// ⛔ RV02-04 — THE WRITES THAT USED TO SIT HERE WERE DEAD, and the
		// comment claimed a floor this class does not deliver. The arm wrote
		// r.DynamicGlobalIlluminationMethod=0 and r.Lumen.HardwareRayTracing=0,
		// verified them, and then called ApplyGraphicsSettings — whose GI switch
		// re-derives BOTH from GIMode on the same priority, so "GI off entirely"
		// was true for zero frames. The shadow pair and the AA write below it
		// were the same equal-priority overwrite. What Low genuinely owns is the
		// texture pool (below) and the shadow coercion INSIDE
		// ApplyGraphicsSettings: bNaniteAvailable is false at this tier, so a VSM
		// request is delivered as CSM. GI is the player's row — this tier cannot
		// switch it off, exactly as it cannot switch Nanite or the RT master off
		// (both ECVF_ReadOnly; see the comment above the switch).
		PoolSizeMB = 2048;
		break;

	case EGN_QualityTier::Medium:
		// RTX 4060 8 GB. Lumen software tracing keeps VRAM sane; Nanite and VSM
		// stay on because they are the reason a 4060 holds 60 at 1440p.
		//
		// ⛔ Tiers no longer choose a MegaLights tracing backend: 5.9 has no
		// MegaLights software tracing, so the per-tier .SoftwareRayTracing.Allow
		// writes that used to live in all four arms are gone. The single
		// r.MegaLights.HardwareRayTracing write in ApplyGraphicsSettings is the
		// only owner, and ApplyQualityTier calls ApplyGraphicsSettings() at the
		// end of this block anyway — a per-tier write would be overwritten on
		// the same call.
		SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), 1);
		PoolSizeMB = 3072;
		break;

	case EGN_QualityTier::High:
		// RTX 5070 8 GB (Ada). HW ray tracing is cheap here.
		SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), 1);
		PoolSizeMB = 4096;
		break;

	case EGN_QualityTier::Ultra:
		// RTX 5080 16 GB (Blackwell). Full internal resolution. The path tracer
		// is NOT requested here: r.PathTracing is ECVF_ReadOnly, so asking for
		// it would only produce a refused write and a log error. Ultra's
		// identity is resolution plus pool size.
		SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), 1);
		PoolSizeMB = 8192;
		break;

	case EGN_QualityTier::Reference:
		// RTX 3070 Ampere 8 GB. Nanite + Lumen HW RT + VSM all work. DLSS Frame
		// Generation does NOT (Ada and newer only) and neither does SER/LSS;
		// the engine already logs both refusals at boot.
		SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), 1);
		PoolSizeMB = 4096;
		break;
	}

	// Ultra renders at 100% internal resolution; everything else leaves the
	// resolution path alone so the player's own resolution scale is respected.
	if (QualityTier == EGN_QualityTier::Ultra)
	{
		ScalabilityQuality.ResolutionQuality = 100.0f;
	}

	// ⛔ RV02-03 — THE PUSH, and it must come BEFORE the read-back below.
	// UGameUserSettings::SetOverallScalabilityLevel only mutates the struct
	// (GameUserSettings.cpp:972-975). The only push in the engine lives inside
	// UGameUserSettings::ApplyNonResolutionSettings, gated on
	// GEngine->IsInitialized() and bEnableScalabilitySettings
	// (GameUserSettings.cpp:547-552, GameUserSettings.h:625) — and this function
	// is called DIRECTLY from the menu row (GNMenuSystem.cpp:2121), where that
	// path does not run until the ApplyAndSaveSettings four lines later. Without
	// this call GetAppliedScalabilityLevel() reads the PREVIOUS level out of the
	// registry, logs a mismatch that is not real and stages an `sg.*` refusal on
	// every legitimate tier change. It is also the only push that carries the
	// Ultra resolution override above, for the same reason.
	//
	// Observable: did the level the player asked for actually land? Scalability
	// silently drops any sg.* key whose target cvar lacks ECVF_Scalability
	// (ConfigUtilities.cpp:337-346), so a tier can be selected and not
	// delivered, and nothing in the log says so at default verbosity. The
	// read-back is genuinely after the push now, which is the only order in
	// which it can detect the drop it exists to detect.
	Scalability::SetQualityLevels(ScalabilityQuality);

	const int32 AppliedLevel = GetAppliedScalabilityLevel();
	if (AppliedLevel != OverallLevel)
	{
		GNNoteUnapplied(TEXT("sg.*"));
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: tier %d requested scalability level %d but level %d is in force. ")
			TEXT("Either the level was clamped or a DefaultScalability.ini key was dropped for lacking ECVF_Scalability."),
			static_cast<int32>(QualityTier), OverallLevel, AppliedLevel);
	}

	// The texture pool is tier-sized here and the VRAM clamp stays on. Both are
	// ECVF_Scalability (TextureStreamingHelpers.cpp:120 and :227), so the
	// DefaultScalability.ini [TextureQuality@N] group also writes them — but at
	// ECVF_SetByScalability (0x02), which is WEAKER than the GameSetting (0x03)
	// used here, so the tier wins and the division of labour holds. The read-back
	// in SetGNCVarInt is what proves it rather than assuming it.
	SetGNCVarInt(TEXT("r.Streaming.PoolSize"), PoolSizeMB);
	SetGNCVarInt(TEXT("r.Streaming.LimitPoolSizeToVRAM"), 1);

	// The tier sets the feature floor; the player's own per-feature choices win
	// on top of it, except where the tier forbids them (Low forces CSM, above).
	// ApplyGraphicsSettings opens and closes a NESTED verification pass, so the
	// tier's own findings survive it and this call is the one that reports.
	ApplyGraphicsSettings();

	// Frame generation is re-applied here so that "apply the tier" is a complete
	// operation on its own. It is not re-derived from QualityTier and must not be:
	// see the header — FG is gated on the GPU, not on the tier, so a player on a
	// 50-series card may pick the Reference preset and still be served FG, and a
	// Low/Reference tier implies nothing about it. What this line prevents is the
	// ordering bug the rest of this function is full of: without it, a tier apply
	// would re-derive every cvars-backed setting and silently leave FG holding
	// whatever the last full settings apply put there, so the class would have no
	// single point at which "everything requested is in force" is true.
	//
	// It nests a third verification pass, so a FrameGen refusal recorded here
	// still reaches the menu through the outermost GNEndApplyVerification below.
	ApplyFrameGenSettings();

	GNEndApplyVerification(*this);
}

// ---------------------------------------------------------------------------
// Ownership handover: the places the player states an intent about AA/DLSS,
// and therefore the places the project config hands the DLSS surface over.
// Defined here rather than inlined in the header because the latch and the
// D10 invariant are the entire point — a one-line field write cannot do them.
// ---------------------------------------------------------------------------

void UGNGameUserSettings::SetAAMode(EGN_AAMode Mode)
{
	// Choosing the AA row is choosing whether DLSS runs, so it is also the moment
	// the player takes ownership of r.NGX.DLSS.Enable and r.NGX.DLSS.Preset from
	// Config/DefaultEngine.ini. From here the class writes them at
	// ECVF_SetByCode (0x0E) and the ini's 0x05 can no longer override the menu.
	// See bGNDLSSSurfaceOwned for why the handover is not done unconditionally.
	AAMode = Mode;
	bGNDLSSSurfaceOwned = true;
	// The provenance half. Without it a persisted `true` cannot be told apart
	// from the pre-fix boot default — see GNDLSSOwnershipSchema.
	GNDLSSOwnershipSchema = GNDLSSOwnershipSchemaCurrent;

	// D10, direction 1 of 2. RR cannot run without DLSS upscaling, so a
	// non-DLSS row cannot leave bRayReconstruction true. Forcing it off HERE
	// (rather than only in the apply) is what makes the RR row read Off the
	// instant the AA row is committed; the log line is the record.
	if (bRayReconstruction && !IsGNDLSSRow(Mode))
	{
		bRayReconstruction = false;
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings RR coerced requested=1 applied=0 reason=the-AA-row-is-not-DLSS row=%s"),
			*GNModeName(Mode));
	}
}

bool UGNGameUserSettings::IsDLSSSurfaceOwnedByPlayer() const
{
	// The raw flag is not enough: a `true` written by the pre-fix build's
	// SetToDefaults has no player action behind it, and GNDLSSOwnershipSchema
	// is what tells the two apart. An older schema therefore reads as
	// config-owned, exactly like the flag never having been set.
	return bGNDLSSSurfaceOwned && GNDLSSOwnershipSchema >= GNDLSSOwnershipSchemaCurrent;
}

EGN_AAMode UGNGameUserSettings::GetAAMode() const
{
	// Config-owned means no player has chosen in this profile: report what the
	// cvars hold, not what this class would have written. That is D9's "the menu
	// can only show what runs" guarantee, and it also covers the window before
	// the first apply and any hand-edited ini. "Config-owned" includes a
	// persisted flag whose provenance schema is old — see the helper above.
	if (!IsDLSSSurfaceOwnedByPlayer())
	{
		EGN_AAMode LiveAA = EGN_AAMode::TSR;
		bool bLiveRR = false;
		ReadLiveAAState(LiveAA, bLiveRR);
		return LiveAA;
	}
	return AAMode;
}

void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)
{
	// ⛔ R2 — THE LATCH IS NOT AT THE TOP ANY MORE. It used to sit above every
	// refusal arm, so a REFUSED turn-on still handed the DLSS surface to the
	// player and the next SaveConfig persisted that handover: a refusal that
	// changed state. Turning RR OFF is different — it is never refused, and it
	// still latches below, because it is a player decision about the surface and
	// without the latch the next apply would reconcile bRayReconstruction back
	// from r.NGX.DLSS.DenoiserMode and the row would spring back on.
	if (!bEnabled)
	{
		bGNDLSSSurfaceOwned = true;
		GNDLSSOwnershipSchema = GNDLSSOwnershipSchemaCurrent;
		bRayReconstruction = false;
		return;
	}

	// D10, direction 2 of 2. Two independent ways the request is impossible, and
	// neither is latched into a state the apply would then have to contradict.
	// Both are recorded through the out-of-pass channel, because this setter runs
	// immediately before the apply that publishes the refusal.
	if (!IsDLSSAvailable())
	{
		bRayReconstruction = false;
		GNNoteOutOfPassRefusal(G_DLSSRRRefusalName);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings RR refused requested=1 applied=0 reason=this-build-has-no-DLSS-plugin"));
		return;
	}
	if (!IsRayReconstructionAvailable())
	{
		bRayReconstruction = false;
		GNNoteOutOfPassRefusal(G_DLSSRRRefusalName);
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings RR refused requested=1 applied=0 reason=no-ray-traced-signal-on-this-machine"));
		return;
	}

	// Accepted. THIS is the handover — see the R2 note at the top of the
	// function: the two refusal arms above return without reaching it.
	bGNDLSSSurfaceOwned = true;
	GNDLSSOwnershipSchema = GNDLSSOwnershipSchemaCurrent;

	// RR On while the AA row is not DLSS SELECTS DLSS in the same act — the
	// invariant in both directions, so the player never has to know the order.
	if (!IsGNDLSSRow(AAMode))
	{
		const EGN_AAMode Previous = AAMode;
		AAMode = GNRepresentativeDLSSRow;
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] settings AA coerced requested=%s applied=%s reason=ray-reconstruction-needs-DLSS-super-resolution"),
			*GNModeName(Previous), *GNModeName(AAMode));
	}
	bRayReconstruction = true;
}

bool UGNGameUserSettings::IsRayReconstructionEnabled() const
{
	// Same rule as GetAAMode(): while the config owns the surface the row shows
	// the denoiser mode the cvars actually hold, never the class's opinion. The
	// schema check is the same one — see IsDLSSSurfaceOwnedByPlayer().
	if (!IsDLSSSurfaceOwnedByPlayer())
	{
		EGN_AAMode LiveAA = EGN_AAMode::TSR;
		bool bLiveRR = false;
		ReadLiveAAState(LiveAA, bLiveRR);
		return bLiveRR;
	}
	return bRayReconstruction;
}

// ---------------------------------------------------------------------------
// Nanite
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::IsNaniteHardwareAvailable()
{
	// ⛔ THE ORDER OF THESE THREE LINES IS THE CONTRACT, and it is not
	// defensive padding. Read them as one gate with two stages:
	//
	//   1. GIsRHIInitialized - there is no renderer at all. Under -nullrhi and
	//      on a dedicated server this is false, and the honest answer is "this
	//      build cannot do Nanite", not a crash.
	//   2. IsValid(GMaxRHIShaderPlatform) - a renderer exists but the platform
	//      slot is not populated. GMaxRHIShaderPlatform is SP_NumPlatforms
	//      before the RHI starts, i.e. ONE PAST THE END of the table
	//      FDataDrivenShaderPlatformInfo::Infos indexes, and
	//      GetSupportsNanite's opening check(IsValid(Platform)) is what turns
	//      that out-of-bounds read into an assert
	//      (DataDrivenShaderPlatformInfo.h:539).
	//   3. Only now is the query safe to ask.
	//
	// WHY IT MATTERS SPECIFICALLY: DescribeSetting() runs during widget
	// CONSTRUCTION, so this is called before the first frame of every menu,
	// which is before any code path that could have warmed the platform table.
	// Ungated, every -nullrhi automation run and every dedicated server would
	// die in the menu rather than in a test.
	//
	// Static, and world-free on purpose: the menu asks it from a widget with no
	// world, and a probe that needed one could not be asked that early anyway.
	if (!GIsRHIInitialized)
	{
		return false;
	}
	if (!FDataDrivenShaderPlatformInfo::IsValid(GMaxRHIShaderPlatform))
	{
		return false;
	}
	return FDataDrivenShaderPlatformInfo::GetSupportsNanite(GMaxRHIShaderPlatform);
}

void UGNGameUserSettings::SetNaniteEnabled(bool bEnabled)
{
	bNaniteEnabled = bEnabled;
	// The handover, and it is the same one SetRayReconstruction and SetAAMode
	// do. r.Nanite is registered ECVF_Scalability (0x02)
	// (StaticMeshSceneProxy.cpp:109-118), so a plain ECVF_SetByGameSetting
	// (0x03) write would already outrank it - but a [SystemSettings] block or a
	// device profile sits at 0x05 and above and would silently win instead.
	// Once the player has touched this row the menu is the authority, at 0x0E.
	bGNNaniteSurfaceOwned = true;
}

// ---------------------------------------------------------------------------
// Engine hooks — these are what make the class live without a game-side caller
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// DLSS Frame Generation
//
// There is no cvar for the FG mode. UStreamlineLibraryDLSSG::SetDLSSGMode is
// the only control and it writes r.Streamline.DLSSG.Enable /
// r.Streamline.DLSSG.FramesToGenerate itself, so DefaultEngine.ini cannot
// express a mode — it can only pre-set the cvars blind, before the hardware is
// known. Everything hardware-dependent therefore lives here.
//
// "FG preset B" is a DLSS 3 spelling: ePresetB used to mean Frame Generation
// back when FG was a Super Resolution preset. DLSS 4.5 removed the concept.
// The Streamline 2.14.1 header declares DLSSGMode as eOff / eAuto / eDynamic /
// 2X..6X, and the lettered ladder now belongs only to EDLSSPreset (SR) and
// EDLSSRRPreset (RR). The faithful equivalent of the old intent — FG on, at the
// mode that tracks the panel — is EGN_FrameGenMode::Dynamic, which is the
// project default.
//
// The cvar the plugin writes is r.Streamline.DLSSG.Enable (0 off / 1 always on
// / 2 auto / 3 dynamic, ECVF_Default, StreamlineCore/Private/StreamlineDLSSG.cpp:46-52)
// plus r.Streamline.DLSSG.FramesToGenerate (same file, :120). DefaultEngine.ini
// cannot express a mode through them in any honest way, which is the other half
// of why this lives in code.
//
// ⚠ ONE LIMITATION, recorded so nobody mistakes the pre-write validation for a
// post-write verification. SetDLSSGMode writes with SetWithCurrentPriority
// (StreamlineLibraryDLSSG.cpp:281 and :287), NOT with
// Set(value, ECVF_SetByGameSetting) as this file does everywhere else, and it
// does not read the value back. It therefore reuses whatever priority the cvar
// already carries, so a device profile that pinned r.Streamline.DLSSG.Enable
// would win silently and this class could not detect it the way it detects a
// cvar write. That is exactly why the guarantee made about FG is the support
// check BEFORE the write, and why every substitution is reported instead of
// assumed.
// ---------------------------------------------------------------------------

namespace
{
	/** EGN_FrameGenMode -> the plugin's enum. The values are the plugin's own,
	 *  spelled out on the individual enumerator lines at
	 *  StreamlineLibraryDLSSG.h:37-44: Off=0, Auto=251, OnDynamic=241, On2X=17,
	 *  On3X=23, On4X=31, On5X=37, On6X=41. They are sparse on purpose — they
	 *  are Streamline's own DLSSGMode numbers, not an ordinal sequence — so
	 *  never renumber them and never compute them arithmetically.
	 *
	 *  An out-of-range value (a hand-edited config, or a build from a future
	 *  wave that added a mode) resolves to Off, mirroring the plugin's own
	 *  convention: DLSSGModeEnumFromIntCvar returns Off and logs an error for a
	 *  state it cannot decode (StreamlineLibraryDLSSG.cpp:236-239). Returning
	 *  Auto instead — which is what the first draft of this function did — means
	 *  an unparseable request turns frame generation ON, and on Dynamic-MFG
	 *  hardware Auto is not even a supported mode. */
	EStreamlineDLSSGMode ToStreamlineMode(EGN_FrameGenMode Mode)
	{
		switch (Mode)
		{
		case EGN_FrameGenMode::Off:		return EStreamlineDLSSGMode::Off;
		case EGN_FrameGenMode::Auto:		return EStreamlineDLSSGMode::Auto;
		case EGN_FrameGenMode::Dynamic:	return EStreamlineDLSSGMode::OnDynamic;
		case EGN_FrameGenMode::X2:		return EStreamlineDLSSGMode::On2X;
		case EGN_FrameGenMode::X3:		return EStreamlineDLSSGMode::On3X;
		case EGN_FrameGenMode::X4:		return EStreamlineDLSSGMode::On4X;
		case EGN_FrameGenMode::X5:		return EStreamlineDLSSGMode::On5X;
		case EGN_FrameGenMode::X6:		return EStreamlineDLSSGMode::On6X;
		default:						return EStreamlineDLSSGMode::Off;
		}
	}

	/** The inverse, with the same rule for anything undecodable. */
	EGN_FrameGenMode FromStreamlineMode(EStreamlineDLSSGMode Mode)
	{
		switch (Mode)
		{
		case EStreamlineDLSSGMode::Off:		return EGN_FrameGenMode::Off;
		case EStreamlineDLSSGMode::Auto:		return EGN_FrameGenMode::Auto;
		case EStreamlineDLSSGMode::OnDynamic:	return EGN_FrameGenMode::Dynamic;
		case EStreamlineDLSSGMode::On2X:		return EGN_FrameGenMode::X2;
		case EStreamlineDLSSGMode::On3X:		return EGN_FrameGenMode::X3;
		case EStreamlineDLSSGMode::On4X:		return EGN_FrameGenMode::X4;
		case EStreamlineDLSSGMode::On5X:		return EGN_FrameGenMode::X5;
		case EStreamlineDLSSGMode::On6X:		return EGN_FrameGenMode::X6;
		default:							return EGN_FrameGenMode::Off;
		}
	}

	/** EGN_ReflexMode -> the plugin's enum. THE ONLY PLACE THE 0/1/2 vs 0/1/3
	 *  MISMATCH IS ALLOWED TO LIVE, and it is not a typo on either side.
	 *
	 *  EGN_ReflexMode's ordinals are 0/1/2, which are sl::ReflexMode verbatim
	 *  (sl_reflex.h:32-34) and are also t.Streamline.Reflex.Mode's own range
	 *  (StreamlineReflex.cpp:76-79). EStreamlineReflexMode's are 0/1/3, because
	 *  that enum encodes FLAGS rather than modes: the plugin's own static_asserts
	 *  pin ReflexBoost == EStreamlineReflexMode::Boost at
	 *  StreamlineLibraryReflex.cpp:43, and SetFlags is what switches on the
	 *  boost bit and writes sl::eLowLatencyWithBoost — ordinal 2 — into the cvar
	 *  (StreamlineReflex.cpp:266-268).
	 *
	 *  So a raw 3 must never reach the cvar: it is out of range for a 0..2 cvar
	 *  and would appear to work only because GetFlags() clamps it
	 *  (StreamlineReflex.cpp:274), i.e. by accident. The library owns the
	 *  translation and this function owns the mapping into it.
	 *
	 *  An out-of-range EGN_ReflexMode (a hand-edited config) resolves to Off,
	 *  for ToStreamlineMode's reason: Off is the only value that cannot turn a
	 *  feature ON that nobody asked for. */
	EStreamlineReflexMode ToStreamlineReflexMode(EGN_ReflexMode Mode)
	{
		switch (Mode)
		{
		case EGN_ReflexMode::Off:		return EStreamlineReflexMode::Off;
		case EGN_ReflexMode::On:		return EStreamlineReflexMode::Enabled;
		case EGN_ReflexMode::Boost:	return EStreamlineReflexMode::Boost;
		default:						return EStreamlineReflexMode::Off;
		}
	}

	/** The inverse, with the same rule for anything undecodable. Note that the
	 *  Enabled arm is spelled out rather than defaulted, so a future fourth
	 *  plugin mode is a compile-visible gap here instead of a silent Off. */
	EGN_ReflexMode FromStreamlineReflexMode(EStreamlineReflexMode Mode)
	{
		switch (Mode)
		{
		case EStreamlineReflexMode::Enabled:	return EGN_ReflexMode::On;
		case EStreamlineReflexMode::Boost:		return EGN_ReflexMode::Boost;
		case EStreamlineReflexMode::Off:		return EGN_ReflexMode::Off;
		default:								return EGN_ReflexMode::Off;
		}
	}

	/** True for the modes that name an exact multiplier. */
	bool IsGNExplicitFrameGenRequest(EGN_FrameGenMode Mode)
	{
		switch (Mode)
		{
		case EGN_FrameGenMode::X2:
		case EGN_FrameGenMode::X3:
		case EGN_FrameGenMode::X4:
		case EGN_FrameGenMode::X5:
		case EGN_FrameGenMode::X6:
			return true;
		default:
			return false;
		}
	}
}

bool UGNGameUserSettings::IsFrameGenAvailable() const
{
	// False on this dev box: the boot log records
	//   SLisFeatureSupported(kFeatureDLSS_G) -> (6, eErrorNoSupportedAdapterFound)
	//   Disabling DLSS-G since it is not supported on current hardware
	// i.e. this Ampere card has no FG. Query the plugin rather than inferring
	// from the device name, so a future Blackwell part is detected correctly.
	//
	// The plugin call is a real feature query — IsStreamlineFeatureSupported
	// returns false rather than crashing when Streamline is compiled out
	// (StreamlineLibrary.cpp:92-102) — so this is safe on every platform,
	// including a non-Windows-x64 build where WITH_STREAMLINE is 0.
	//
	// ⛔ No hardware floor is claimed here, deliberately. See the header: no
	// NVIDIA primary source states one, including the DLSS-G guide shipped inside
	// this plugin (Research/FOR_RESEARCHER.md F11 + addendum, O1 closed in the
	// negative against a fourth primary source).
	return UStreamlineLibraryDLSSG::IsDLSSGSupported();
}

bool UGNGameUserSettings::IsDynamicFrameGenSupported() const
{
	// Dynamic Multi Frame Generation is narrower than FG as a whole: the plugin
	// reports it per-mode, and the Streamline header exposes
	// DLSSGState::bIsDynamicMFGSupported for the same purpose. Asking
	// per-mode is what makes "default to Dynamic if the hardware supports it"
	// decidable instead of hopeful.
	return UStreamlineLibraryDLSSG::IsDLSSGSupported()
		&& UStreamlineLibraryDLSSG::IsDLSSGModeSupported(EStreamlineDLSSGMode::OnDynamic);
}

TArray<EGN_FrameGenMode> UGNGameUserSettings::GetSupportedFrameGenModes() const
{
	TArray<EGN_FrameGenMode> Result;

	// ⚠ THE PLUGIN'S LIST IS NOT USABLE AS-IS ON EVERY BUILD, and the reason is
	// in its own source. GetSupportedDLSSGModes returns its local array straight
	// out of the WITH_STREAMLINE guard (StreamlineLibraryDLSSG.cpp:141), and that
	// array is still empty at that point because the enumeration loop below it
	// has not run. WITH_STREAMLINE is 0 for anything that is not Windows x64
	// (StreamlineDLSSGBlueprint.build.cs:18-21), so an arm64 or Mac build gets
	// an EMPTY list — and an empty FG dropdown with no Off row is a control the
	// player cannot leave.
	// On a Windows x64 build with no FG support the list is already exactly
	// {Off}, because IsDLSSGModeSupported short-circuits to true for Off before
	// it ever consults the hardware (:103-106). So the floor below only has to
	// repair the compiled-out case, and it costs one comparison.
	for (const EStreamlineDLSSGMode Mode : UStreamlineLibraryDLSSG::GetSupportedDLSSGModes())
	{
		// AddUnique, not Add: the array is the source of a UI list, and a
		// duplicated row is a bug the player sees rather than one we log.
		Result.AddUnique(FromStreamlineMode(Mode));
	}

	if (!Result.Contains(EGN_FrameGenMode::Off))
	{
		Result.Insert(EGN_FrameGenMode::Off, 0);
	}
	return Result;
}

EGN_FrameGenMode UGNGameUserSettings::GetFrameGenMode() const
{
	return FrameGenMode;
}

void UGNGameUserSettings::SetFrameGenMode(EGN_FrameGenMode NewMode)
{
	// A pure field write, like every other Set* on this class. The first draft
	// of this called ApplyFrameGenSettings() inline, which was inconsistent with
	// its five siblings and had a second problem: a standalone apply runs outside
	// GNBeginApplyVerification/GNEndApplyVerification, so any refusal it recorded
	// was discarded by the next pass's reset and could never reach the menu.
	FrameGenMode = NewMode;
}

EGN_FrameGenMode UGNGameUserSettings::GetAppliedFrameGenMode() const
{
	// Live, not cached. See the header for why the previous member-backed version
	// was wrong twice over: it could only ever echo the value just written, and
	// as a member it read Off on a fresh object before anything had been applied.
	if (!UStreamlineLibraryDLSSG::IsDLSSGSupported())
	{
		return EGN_FrameGenMode::Off;
	}
	return FromStreamlineMode(UStreamlineLibraryDLSSG::GetDLSSGMode());
}

void UGNGameUserSettings::ApplyFrameGenSettings()
{
	// Game thread only: SetDLSSGMode does check(IsInGameThread()) in every
	// non-shipping build (StreamlineLibraryDLSSG.cpp:293), so a future caller
	// that reached this from a worker would crash the editor rather than quietly
	// misbehave. Both call sites — the settings apply and the tier apply — are on
	// the game thread.
	GNBeginApplyVerification();

	// No FG-capable GPU. Nothing to write and nothing to report: Off is the
	// truth, the row is already greyed by IsFrameGenAvailable(), and writing
	// r.Streamline.DLSSG.Enable=0 blind would be claiming to control a feature
	// the plugin has already disabled at the Streamline level.
	if (!UStreamlineLibraryDLSSG::IsDLSSGSupported())
	{
		GNEndApplyVerification(*this);
		return;
	}

	// Resolve the request against what the hardware will actually accept.
	//
	// The policy splits on WHETHER THE PLAYER NAMED A MULTIPLIER, and that is the
	// whole argument:
	//
	//  * X2..X6 are an explicit choice. Handing a player who pressed 4X a
	//    different multiplier is a lie by omission — the menu said 4X and the
	//    hardware is doing something else. So an unsupported explicit request
	//    resolves to Off (deterministic, and it never enables something the
	//    player did not ask for) and is REPORTED, which is what
	//    GetUnappliedCVarNames() exists for and what UI_SPEC.md §6.9 already
	//    tells the menu to render.
	//  * Auto and Dynamic are engine-chosen, not player-chosen: the player
	//    picked "frame generation", not a multiplier. Substituting between them
	//    breaks no promise, and it is NVIDIA's own documented behaviour — the
	//    cvar's help text at StreamlineCore/Private/StreamlineDLSSG.cpp:46-52
	//    reads, verbatim:
	//      "3: dynamic, if available otherwise reverts to auto"
	//    and IsDLSSGModeSupported makes the same guarantee structural, reporting
	//    Auto as supported exactly when Dynamic is not and vice versa
	//    (StreamlineLibraryDLSSG.cpp:121-122). So the sibling is always
	//    available when the requested one is not, and swapping is what the value
	//    was asking for in the first place.
	//
	// ⛔ GetDefaultDLSSGMode() IS DELIBERATELY NOT USED, and its removal is the
	// most consequential fix in this function. It returns Auto on a non-MFG card
	// and Off on an MFG card (StreamlineLibraryDLSSG.cpp:342-351). As the last
	// resort of a fallback chain it therefore switched frame generation OFF on
	// exactly the hardware that supports the most of it — an RTX 50 card asking
	// for a multiple it cannot do would have lost FG entirely, silently, while
	// the card was perfectly capable of running it in Dynamic.
	EStreamlineDLSSGMode Desired = ToStreamlineMode(FrameGenMode);
	if (!UStreamlineLibraryDLSSG::IsDLSSGModeSupported(Desired))
	{
		if (IsGNExplicitFrameGenRequest(FrameGenMode))
		{
			Desired = EStreamlineDLSSGMode::Off;
			// Reported under r.Streamline.DLSSG.Enable, which is the cvar that
			// actually carries the mode (0 off / 1 always on / 2 auto / 3 dynamic,
			// registered ECVF_Default at StreamlineCore/Private/StreamlineDLSSG.cpp:46)
			// and the one the plugin writes first. FG has no cvar of its own, so a
			// cvar name is the only identifier the menu's "requested but not
			// applied" line can be given — and this one is verified registered.
			GNNoteUnapplied(TEXT("r.Streamline.DLSSG.Enable"));
			UE_LOG(LogTemp, Warning,
				TEXT("GN settings: frame generation mode %d is not supported by this GPU; resolved to Off rather than ")
				TEXT("substituting a different multiplier. GetUnappliedCVarNames() reports it."),
				static_cast<int32>(FrameGenMode));
		}
		else
		{
			Desired = (Desired == EStreamlineDLSSGMode::OnDynamic)
				? EStreamlineDLSSGMode::Auto
				: EStreamlineDLSSGMode::OnDynamic;
		}
	}

	UStreamlineLibraryDLSSG::SetDLSSGMode(Desired);

	GNEndApplyVerification(*this);
}

// ---------------------------------------------------------------------------
// Reflex. Three options, not a boolean, and the reason is the shipped default
// rather than a preference: DefaultEngine.ini:572-573 already sets
// t.Streamline.Reflex.Enable=1 and t.Streamline.Reflex.Mode=1, so Reflex is ON
// in this build before any menu is touched. The control the player needs is
// therefore Off / On / Boost, and a two-state toggle would hide Boost entirely
// from a player who can reach it.
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::IsReflexAvailable() const
{
	// The plugin's own query, not the device name — the rule IsFrameGenAvailable
	// states at :1698-1716. IsReflexSupported() returns false rather than
	// crashing when Streamline is compiled out
	// (StreamlineLibraryReflex.cpp:110 comment), so this is safe on every
	// platform, including a non-Windows-x64 build where WITH_STREAMLINE is 0.
	//
	// True on this dev box: the boot log records
	//   SLisFeatureSupported(kFeatureReflex) -> (0, eOk)
	//   pluginManager.cpp:1193[loadPlugins] P100 - sl.reflex
	//   FStreamlineLatencyBase::IsStreamlineReflexSupported lowLatencyAvailable=1
	// which is also why this row is honest HERE while the FrameGeneration row
	// above is greyed out: Reflex loaded and DLSS-G did not.
	//
	// ⛔ No hardware floor is claimed here, deliberately, for the same reason the
	// FG block claims none: the runtime query is the only authority.
	return UStreamlineLibraryReflex::IsReflexSupported();
}

TArray<EGN_ReflexMode> UGNGameUserSettings::GetSupportedReflexModes() const
{
	TArray<EGN_ReflexMode> Result;

	// ⚠ SAME BUILD-DEPENDENT EMPTINESS AS GETSUPPORTEDFRAMEGENMODES, and the same
	// repair. The plugin's list is assembled by enumerating its own enum and
	// keeping whatever IsReflexModeSupported accepts
	// (StreamlineLibraryReflex.cpp:121-137). That query short-circuits to true
	// for Off before it consults the hardware (:105-108), so on a Reflex-capable
	// Windows x64 build the list is {Off, On, Boost}. But WITH_STREAMLINE is 0 for
	// anything that is not Windows x64, and then every non-Off mode fails, so the
	// floor below is what keeps the row usable rather than empty.
	for (const EStreamlineReflexMode Mode : UStreamlineLibraryReflex::GetSupportedReflexModes())
	{
		// AddUnique, not Add: this array is the source of a UI list, and a
		// duplicated row is a bug the player sees rather than one we log. Two
		// plugin modes can also collapse onto one EGN_ReflexMode if NVIDIA ever
		// grows a fourth, and AddUnique makes that collapse visible as a shorter
		// list instead of a duplicated dropdown entry.
		Result.AddUnique(FromStreamlineReflexMode(Mode));
	}

	// The floor. An empty dropdown with no Off row is a control the player cannot
	// leave. Same repair, same reason, as GetSupportedFrameGenModes() above.
	if (!Result.Contains(EGN_ReflexMode::Off))
	{
		Result.Insert(EGN_ReflexMode::Off, 0);
	}
	return Result;
}

EGN_ReflexMode UGNGameUserSettings::GetReflexMode() const
{
	// The REQUEST. A pure field read, matching GetFrameGenMode().
	return ReflexMode;
}

void UGNGameUserSettings::SetReflexMode(EGN_ReflexMode NewMode)
{
	// A pure field write, matching SetFrameGenMode() and the five graphics
	// setters. The apply is ApplyReflexSettings' job, not the setter's, for
	// SetFrameGenMode's two reasons: a standalone apply would be inconsistent with
	// its siblings, and it would run outside
	// GNBeginApplyVerification/GNEndApplyVerification, so any refusal it recorded
	// would be discarded by the next pass's reset and could never reach the menu.
	ReflexMode = NewMode;
}

EGN_ReflexMode UGNGameUserSettings::GetAppliedReflexMode() const
{
	// ⛔ LIVE, and deliberately NOT a decode of what we just wrote — which is
	// what GetAppliedFrameGenMode() is, and why that one cannot differ from the
	// request. Here it can, and the difference is real:
	//
	//   UStreamlineLibraryReflex::GetReflexMode() asks the max-tick-rate handler
	//   for GetEnabled() and GetFlags() (StreamlineLibraryReflex.cpp:79-98), and
	//   BOTH of those consult t.Streamline.Reflex.Auto (StreamlineReflex.cpp:223
	//   and :277). Auto is ECVF_ReadOnly (:63) and defaults to 1, and
	//   DoActiveStreamlineFeaturesRequireReflex() is IsDLSSGActive() (:203-206).
	//   So with DLSS Frame Generation live, Mode=0 reads back as ReflexOn and a
	//   player who chose Off is being run On.
	//
	// Reading through the plugin rather than through our own field is what makes
	// that sayable; see ApplyReflexSettings' mismatch arm.
	if (!UStreamlineLibraryReflex::IsReflexSupported())
	{
		return EGN_ReflexMode::Off;
	}
	return FromStreamlineReflexMode(UStreamlineLibraryReflex::GetReflexMode());
}

void UGNGameUserSettings::ApplyReflexSettings()
{
	// Game thread only, for ApplyFrameGenSettings' reason: both call sites — the
	// settings apply and the tier apply — are on the game thread, and the plugin's
	// writers reach the cvars through the streaming handler.
	GNBeginApplyVerification();

	// No Reflex-capable GPU. Nothing to write and nothing to report: Off is the
	// truth, the row is already greyed by IsReflexAvailable(), and writing
	// t.Streamline.Reflex.Enable=0 blind would be claiming to control a feature
	// the plugin has already disabled at the Streamline level.
	if (!UStreamlineLibraryReflex::IsReflexSupported())
	{
		GNEndApplyVerification(*this);
		return;
	}

	// Resolve the request against what the hardware will actually accept. Off is
	// never substituted away and a supported mode is never swapped for a
	// different one: handing a player who pressed Boost a different mode is a
	// lie by omission, which is the exact policy ApplyFrameGenSettings states at
	// :1855-1861 for an explicit multiplier.
	//
	// ⛔ AND THIS VALIDATION IS NOT REDUNDANT WITH THE READ-BELOW. It is what
	// stops a bad request being written at all; the read-back catches a good
	// request the plugin overrode afterwards. Different failures, two checks.
	EGN_ReflexMode Desired = ReflexMode;
	if (!UStreamlineLibraryReflex::IsReflexModeSupported(ToStreamlineReflexMode(Desired)))
	{
		Desired = EGN_ReflexMode::Off;
		// Reported under t.Streamline.Reflex.Mode, the cvar that actually carries
		// the mode (StreamlineReflex.cpp:73-80) and the one the plugin writes
		// first. Reflex has no cvar of its own beyond these, so a cvar name is the
		// only identifier the menu's "requested but not applied" line can be
		// given — and this one is verified registered.
		GNNoteUnapplied(TEXT("t.Streamline.Reflex.Mode"));
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: Reflex mode %d is not supported by this GPU; resolved to Off rather than ")
			TEXT("substituting a different mode. GetUnappliedCVarNames() reports it."),
			static_cast<int32>(ReflexMode));
	}

	// The library writes BOTH cvars itself —
	// t.Streamline.Reflex.Enable (StreamlineReflex.cpp:199) and
	// t.Streamline.Reflex.Mode (:259/:263/:267) — at ECVF_SetByCommandline, and
	// it owns the Boost(3) -> cvar(2) translation this file must not reimplement.
	// SetGNCVarInt cannot be used instead: its ECVF_SetByGameSetting write is
	// refused by CanChange once the cvars are held at 0x07, which would make the
	// row work on the first toggle and fail on every one after it.
	UStreamlineLibraryReflex::SetReflexMode(ToStreamlineReflexMode(Desired));

	// Read the request back through the SAME path the plugin's own tick handler
	// uses, and report a disagreement.
	//
	// ⛔ This arm is NOT a hypothetical guard. t.Streamline.Reflex.Auto is
	// ECVF_ReadOnly and defaults to 1, so whenever DLSS Frame Generation is
	// active it forces Reflex On regardless of what was just asked for. On an
	// RTX 40/50-series build a player who picks Off gets On, and the row would be
	// lying. Comparing the two is what turns that from a silent lie into the one
	// report the menu already knows how to render (UI_SPEC.md §6.9, the same
	// channel ApplyFrameGenSettings uses).
	//
	// ⛼ RETRACTED 2026-10-04 — "On THIS box the arm cannot fire." THAT WAS FALSE,
	// and the repo's own log refutes it in the same commit:
	// _staging\testrun_w4r5_rhi.log:2548, at 19:52:45.760, reads
	//     GN settings: Reflex mode 1 was requested but 0 is in force.
	// on a box where DLSS-G is genuinely absent from LoadedFeatures
	// (SLisFeatureSupported(kFeatureDLSS_G) -> eErrorNoSupportedAdapterFound), so
	// the Auto/DLSS-G story this comment used to tell is NOT what happened there.
	// The real cause is in the same log: StreamlineReflexBlueprint's DLL does not
	// load until :2821 (19:52:46.520) — 760 ms AFTER this apply ran. Until
	// RegisterStreamlineReflexHooks (:2826) runs there is no
	// FStreamlineMaxTickRateHandler registered, and BOTH SetReflexMode and
	// GetReflexMode walk IModularFeatures' IMaxTickRateHandlerModule list
	// (StreamlineLibraryReflex.cpp:63-74 and :82-95) — so the write silently
	// reaches no handler and the read falls through to
	// `return EStreamlineReflexMode::Off` (:97).
	//
	// WHY THAT MATTERS MORE THAN THE NO-OP. The shipped default survives, because
	// Config\DefaultEngine.ini:572-573 sets Enable=1 / Mode=1 through the console
	// variable system rather than through us, and a player's explicit later choice
	// goes out long after the plugin has loaded. So the harm is not a broken
	// feature — it is a log line that named a cause it had not checked, which the
	// next reader inherits as a finding. Hence the two-armed message below: it
	// reports the force-on cause only when DLSS-G was actually verified active.
	//
	// ⚠ AND THE INVERSE CASE IS DELIBERATELY NOT REPORTED. GetFlags() clamps the
	// cvar into 0..2 before decoding it (StreamlineReflex.cpp:274), so if the
	// cvar were somehow out of range the read-back would report the clamped
	// value as differing from the request. That is a real difference and the
	// player should hear about it, so it takes this same arm rather than a
	// second one.
	const EGN_ReflexMode Applied = GetAppliedReflexMode();
	if (Applied != Desired)
	{
		GNNoteUnapplied(TEXT("t.Streamline.Reflex.Mode"));

		// ⛔ TWO ARMS, BECAUSE THE CAUSE WAS CHECKED IN NEITHER. The first version
		// of this message printed ONE cause — the Auto/DLSS-G force-on — on EVERY
		// mismatch. The retraction above names the run that proves it wrong. So the
		// force-on is now named only when DLSS-G was actually verified active, and
		// every other mismatch gets the cause that the evidence supports instead.
		// A log line that asserts a cause it did not verify is worse than no line.
		//
		// The check is the same public query ApplyFrameGenSettings' own availability
		// gate uses (:1905), plus the applied mode (:1973). DoActiveStreamlineFeatures-
		// RequireReflex() is IsDLSSGActive() and is private to the plugin
		// (StreamlineReflex.cpp:203-206), so "supported AND not Off" is the closest
		// honest reading this module can make without a new dependency.
		const bool bDLSSGActive = UStreamlineLibraryDLSSG::IsDLSSGSupported()
			&& UStreamlineLibraryDLSSG::GetDLSSGMode() != EStreamlineDLSSGMode::Off;

		if (bDLSSGActive)
		{
			UE_LOG(LogTemp, Warning,
				TEXT("GN settings: Reflex mode %d was requested but %d is in force. ")
				TEXT("CHECKED CAUSE: DLSS Frame Generation is active and t.Streamline.Reflex.Auto is ")
				TEXT("ECVF_ReadOnly, so it forces Reflex on regardless of the request ")
				TEXT("(StreamlineReflex.cpp:223)."),
				static_cast<int32>(Desired), static_cast<int32>(Applied));
		}
		else
		{
			UE_LOG(LogTemp, Warning,
				TEXT("GN settings: Reflex mode %d was requested but %d is in force. ")
				TEXT("NOT the DLSS-G force-on — DLSS-G is inactive, and that was checked rather than ")
				TEXT("assumed. The write reaches IMaxTickRateHandlerModule implementations registered by ")
				TEXT("RegisterStreamlineReflexHooks, so the likeliest cause is that this apply ran before ")
				TEXT("StreamlineReflexBlueprint had loaded (LoadingPhase PostEngineInit) and reached no ")
				TEXT("handler at all; StreamlineLibraryReflex.cpp:97 returns Off for that case."),
				static_cast<int32>(Desired), static_cast<int32>(Applied));
		}
	}

	GNEndApplyVerification(*this);
}

// ---------------------------------------------------------------------------

void UGNGameUserSettings::ApplyNonResolutionSettings()
{
	// ? THE OUTER PASS, ADDED 2026-10-05, AND IT IS THE FIX FOR A DEFECT THAT
	// WAS NOT ABOUT ANY SINGLE CVAR.
	//
	// WHAT WAS WRONG. Every function below opens and closes its OWN outermost
	// verification pass, and every GNEndApplyVerification OVERWRITES both
	// bLastApplyVerified and UnappliedCVarNames (the two field writes in its
	// outermost arm). Without a pass around them, this function therefore ran
	// five independent outermost passes in sequence:
	//
	//   A ApplyGraphicsSettings   ~20 cvars, r.PathTracing refusal
	//   B ApplyFrameGenSettings   r.Streamline.DLSSG.Enable refusal
	//   C ApplyReflexSettings     t.Streamline.Reflex.Mode refusal
	//   D ApplyAudioQuality       tier refusal
	//   E ApplyHDRSettings        HDR.DisplayOutputUnsupported
	//
	// so the verdict the menu reads is pass E's, or pass D's when
	// bAutoApplyHDROutput is false — and every refusal recorded by A, B and C was
	// thrown away by the NEXT pass's G_GNUnappliedCVarNames.Reset() in
	// GNBeginApplyVerification's outermost arm.
	// DidLastApplyTakeEffect() was true because D and E happened to be clean, not
	// because the apply was.
	//
	// WHY IT REACHED THE PLAYER. This is the engine hook that
	// UGameUserSettings::ApplySettings calls, and ApplyAndSaveSettings is the
	// COMMON TAIL of every single settings row commit in GNMenuSystem (the row
	// commit and the scalar commit alike). One Apply is therefore what one
	// keypress produces, and the one Apply was reporting the last of its five
	// sub-passes. The `applied=1` line in GNMenuSystem's row commit is guarded by
	// DidLastApplyTakeEffect(), so a row whose own cvar was refused could still
	// print applied=1, and a refusal on a cvar the player never touched on that
	// press vanished silently. It also swallowed the ONE path that was honest:
	// the QualityTier row calls ApplyQualityTier() from GNMenuSystem, which has
	// held its own outer pass since it was written, and the ApplyAndSaveSettings
	// call after it overwrote that verdict.
	//
	// WHY IT IS NOT SIMPLY "WRAP IT AND DONE" — the nested pairs are already
	// written for this. GNBeginApplyVerification only resets at depth 0 and only
	// the outermost GNEndApplyVerification reports, so every early return inside
	// a sub-pass (ApplyFrameGenSettings, ApplyReflexSettings, ApplyHDRSettings and
	// its SDR-fallback arm) now decrements to depth 1, returns without writing,
	// and the single End below writes the accumulated verdict exactly once.
	// ApplySDRFallback and ApplyHDROutputCVars are already documented as safe to
	// call standalone, and stay that way: at depth 0 they are their own outermost
	// pass, and from here they nest.
	//
	// WHY IT IS NOT A CRY-WOLF RISK. The concern recorded in ApplyReflexSettings
	// is real but it is about the SOURCE of the report, not about this bracket: a
	// persistent, genuinely unfixable refusal now becomes a permanent "requested
	// but not applied" line, and r.PathTracing is exactly that on this config
	// (DefaultEngine.ini:236 and :403 both pin it False and it is ECVF_ReadOnly,
	// PathTracing.cpp:7, so no menu action can ever satisfy it). That line is the
	// correct thing to show — the class built this channel precisely so a dead
	// toggle could say so (UI_SPEC.md §6.9) — and the alternative this fixes is a
	// row that claims success while its cvars did not move, which is the failure
	// the whole staging block in GNBeginApplyVerification exists to prevent.
	//
	// SINGLE EXIT, DELIBERATELY. A `return` between the two brackets would strand
	// G_GNApplyDepth above 0, and every later pass would then skip its own reset
	// AND skip its own report — freezing bLastApplyVerified at whatever it held,
	// which is a strictly worse version of the bug this line fixes. Neither
	// branch below returns, and nothing may be added that does.
	GNBeginApplyVerification();

	Super::ApplyNonResolutionSettings();
	ApplyGraphicsSettings();
	// Frame generation is applied through the plugin library, not a cvar, so it
	// cannot live inside ApplyGraphicsSettings' cvar map. It goes here so a
	// normal settings apply carries it.
	ApplyFrameGenSettings();

	// Reflex rides the same path, for the same reason: the mode is applied
	// through the plugin library rather than a raw cvar, so it cannot live inside
	// ApplyGraphicsSettings' cvar map either. Without this a player who chose
	// Boost once would find it gone on the next launch, because the value would
	// sit in the config as a number nothing reads — and unlike FG, Reflex is ON by
	// default in this project's ini, so "nothing applies it" is not a neutral
	// state: it leaves the cvar wherever the ini left it.
	ApplyReflexSettings();

	// Audio loudness rides the same apply path, so a player who set it once gets
	// it back on every launch and on every settings Apply — without this the
	// value would sit in the config as a dead number that nothing ever reads
	// until they happen to drag the slider again.
	ApplyMasterLoudness();

	// The audio TIER rides it for the same reason and one more: without this the
	// persisted EGN_AudioQuality would never be validated against what is
	// actually importable, so a player who chose Lossy on a machine where the
	// lossy assets are missing would be told nothing at all and would sit
	// listening to lossless audio believing they had not. ApplyAudioQuality()
	// turns exactly that case into a visible refusal through
	// GetUnappliedCVarNames() at BOOT, not at the moment they happen to drag
	// the slider — which is the whole difference between a setting that reports
	// itself and one that does not.
	ApplyAudioQuality();

	if (bAutoApplyHDROutput)
	{
		ApplyHDRSettings();
	}
	else
	{
		SaveConfig();
	}

	GNEndApplyVerification(*this);
}

void UGNGameUserSettings::SetToDefaults()
{
	// Super first, deliberately: the engine's own SetToDefaults
	// (GameUserSettings.cpp:287-335) rewrites resolution, fullscreen, frame-rate
	// limit, the ScalabilityQuality block and the HDR fields. Anything set
	// before that call would be overwritten by it. It does NOT apply anything —
	// there is no ApplyNonResolutionSettings() in it — so the fields assigned
	// below are simply in place for the Apply the caller does next.
	Super::SetToDefaults();

	GIMode = EGN_GIMode::LumenHW;
	ReflectionsMode = EGN_Reflections::RayTraced;
	ShadowsMode = EGN_Shadows::VSM;
	// ⛔ RV02-01 — THE DEFAULT MUST BE THE PROJECT'S SHIPPED DEFAULT, NOT A
	// PREFERENCE THIS CLASS INVENTED. The ini ships DLSS Super Resolution with
	// preset 12 and Ray Reconstruction on (DefaultEngine.ini:480 / :490 / :497),
	// so a reset states the DLSS row and RR on.
	//
	// ⛔ AND THE PROBE IS DELIBERATELY NOT USED HERE, for two different reasons
	// in the two callers. At BOOT — UEngine::CreateGameUserSettings
	// (UnrealEngine.cpp:17353-17355) calls SetToDefaults() and then
	// LoadSettings() — this runs before the PostEngineInit phase loads the DLSS
	// module (LaunchEngineLoop.cpp:5005), so IsDLSSAvailable() answers false on
	// EVERY machine, capable or not, and probing here would latch TSR over the
	// shipped default on exactly the machines that ship it. In a MID-SESSION
	// Restore Defaults the probe WOULD be meaningful, and it is still not used:
	// that action's contract is the project's shipped default (this row, RR
	// on), not "whatever this machine can do". The first post-module apply
	// (HandleEngineLoopInitComplete) probes for real, writes this default where
	// it can, and coerces with a recorded refusal where it cannot. The old
	// hardcoded TSR was the same defect without the probe.
	AAMode = GNRepresentativeDLSSRow;
	bRayReconstruction = true;
	// ? Nanite carries the SAME obligation as the three below, for the same
	// reason: every Config property this class owns is re-asserted here, so a
	// property added without a matching line silently survives "Restore
	// Defaults". The value is the UPROPERTY initialiser's (true), not a literal
	// that can drift from it - and true rather than false because
	// Config/DefaultEngine.ini:239 sets r.Nanite.ProjectEnabled=True and
	// r.Nanite defaults to 1, so restoring to false would be a default the
	// project does not otherwise have.
	bNaniteEnabled = true;
	// ⚠ THIS WAS MISSING, and it is the one a player would notice: every other
	// Config property in this class is re-asserted here, so "Restore Defaults"
	// reset all of them and left frame generation on whatever it had been. The
	// value must be the enum's own default (Dynamic), not a literal that can
	// drift from the UPROPERTY initialiser in the header.
	FrameGenMode = EGN_FrameGenMode::Dynamic;
	// Reflex carries the SAME obligation, for the same reason: every Config
	// property this class owns is re-asserted here, so a property added without
	// a matching line silently survives "Restore Defaults". The value is the
	// UPROPERTY initialiser's (On), not a literal that can drift from it — and On
	// rather than Off because Config/DefaultEngine.ini:572-573 already ships
	// Reflex enabled at Mode=1, so restoring to Off would be a default the
	// project does not otherwise have.
	ReflexMode = EGN_ReflexMode::On;
	QualityTier = EGN_QualityTier::Reference;
	bAutoApplyHDROutput = true;
	// ⚠ THE THREE NEW HDR PROPERTIES BELOW ARE THE SAME "Restore Defaults left it
	// alone" BUG FrameGenMode's comment describes, one section further down and
	// still open. Every Config property this class owns is re-asserted here, so
	// anything added to the HDR block without a matching line silently survives a
	// restore — and for HDR that is worse than a stale loudness, because a
	// half-restored calibration is a calibration the player believes they threw
	// away. The values are the UPROPERTY initialisers' values, for the same drift
	// reason FrameGenMode uses the enum rather than a literal.
	bHDRForcePlayerPaperWhite = true;
	HDRUILevel = 1.5f;
	HDRSDRDiffuseWhiteNits = 100.0f;
	// And the session state, which is transient rather than config but is just as
	// much something a restore must not leave half-open. Both, because a restore
	// can land between Begin and Commit.
	bHDROutputCalibrationOpen = false;
	HDROutputCalibrationStep = EGN_HDRCalibStep::Idle;
	// ⛔ BUG-1 — THE LATCH IS MID-SESSION ONLY, AND THIS IS THE WHOLE FIX. This
	// function has two KINDS of caller whose needs are opposite:
	//
	//   * The engine's boot construction (UnrealEngine.cpp:17353-17355) calls it
	//     on a brand-new object BEFORE LoadSettings(), on EVERY profile —
	//     including an upgraded one whose ini predates the ownership key. It
	//     must NOT claim the surface there: with the latch left false, LoadConfig
	//     decides, and an absent key leaves the profile config-owned.
	//   * A menu Restore Defaults runs mid-session and MUST claim it. The fields
	//     above are the shipped default (DLSS SR + RR), so a reset that left the
	//     latch false would write NOTHING — and a player who had chosen TSR
	//     earlier in the same session would keep r.NGX.DLSS.Enable=0 at 0x0E,
	//     because the ini is read at boot and never re-asserts mid-session.
	//     "Restore Defaults" would then be a menu showing the DLSS row over a
	//     renderer still running TSR.
	//
	// GIsRunning is the distinguishing signal, and it is the same boot/session
	// boundary this file already leans on (bDLSSProbeTrustworthy): false inside
	// `GEngine->Init`, because LaunchEngineLoop.cpp:5068 sets it after every
	// module phase, and true for every menu action. At boot the flag AND the
	// provenance schema stay 0 and the ini decides; mid-session both are set,
	// which is what makes the next apply write the default this function just
	// stated. That apply probes the plugin first, so on a machine without it the
	// coercion in ApplyGraphicsSettings runs and the refusal is recorded — the
	// shipped default does not become a lie there. The values written ARE the
	// shipped defaults, so this is no longer the RV02-01 defect, which was that
	// the OLD default (TSR, DLSS off) was what got owned.
	//
	// The engine's own version-mismatch wipe rides the same rule instead of
	// needing a third one: ValidateSettings calls SetToDefaults
	// (GameUserSettings.cpp:461), and its boot pass runs inside
	// ApplyNonResolutionSettings at GameEngine.cpp:1253, still with GIsRunning
	// false. By the time the post-init re-apply runs, that same pass has already
	// called UpdateVersion (GameUserSettings.cpp:509), so a later wipe is a real
	// profile reset — and taking the surface there is what makes the defaults it
	// just installed the ones that reach the cvars.
	bGNDLSSSurfaceOwned = GIsRunning;
	GNDLSSOwnershipSchema = GIsRunning ? GNDLSSOwnershipSchemaCurrent : 0;
	// No row has been touched in this act, so the shared Lumen backend goes back
	// to the documented boot resolution — hardware whenever any row asks for it.
	bGILumenBackendChosen = false;
	// Same reasoning as FrameGenMode above: "Restore Defaults" must not leave
	// audio at whatever loudness the player had dialled in. 0 dB = the mix
	// exactly as REAPER rendered it.
	MasterLoudnessDb = 0.0f;
	// ⛔ RV02-07 — AND THE SAME FOR THE MUSIC TRIM, which this function omitted.
	// It is UPROPERTY(Config) like the master, the UPROPERTY initialiser is
	// 0.0f, and a restore that reset the master and the codec tier but left the
	// music lane at the player's trim is the exact "Restore Defaults left it
	// alone" bug the FrameGenMode comment above records as previously shipped.
	// 0 dB again means the authored music/dialogue ratio, untouched.
	MusicLoudnessDb = 0.0f;
	// ⛔ AND IT MUST NOT LEAVE THE CODEC TIER ON A LOSSY SET THAT THIS BUILD
	// DOES NOT EVEN CONTAIN, which is worse than leaving the loudness alone
	// because a tier is not a number the player dials — it is a claim about
	// which assets exist. The default is the enum's own default (Lossless, the
	// project's shipped PCM import) and matches the UPROPERTY initialiser, for
	// the same drift reason FrameGenMode uses the enum rather than a literal.
	//
	// The memo is cleared as well, or the restore would keep answering "this
	// package has no lossy counterpart" from a probe taken under the old tier —
	// and the availability cache with it, so the restored Lossless default is
	// judged against what is actually importable rather than what was true when
	// the player last chose Lossy.
	AudioQuality = EGN_AudioQuality::Lossless;
	UnresolvedAudioTierPackages.Reset();
	bLossyTierImportedCacheValid = false;

	// And the difficulty selection, the same "Restore Defaults must re-assert
	// every Config property it owns" obligation the block above records. Normal
	// is the UPROPERTY initialiser's value and the shipped night, so a restore
	// returns the antagonist to the tuning every build before this one ran with.
	DifficultyPreset = EGNDifficulty::Normal;

	// The last-apply findings described a settings state that no longer exists.
	// Clearing them here means the menu cannot show a stale "requested but not
	// applied" list between the restore and the Apply that follows it. They are
	// transient by design (neither field is UPROPERTY(Config), so neither can
	// come back from disk), which is also why there is nothing to save here.
	bLastApplyVerified = false;
	UnappliedCVarNames.Reset();
}

// ---------------------------------------------------------------------------
// HDR display output
//
// ⛔ CORRECTION 2026-09-29 — THE PARAGRAPH THIS BLOCK USED TO START WITH WAS
// WRONG, AND WRONG IN THE DIRECTION THAT MATTERS. It said:
//
//   "SupportsHDRDisplayOutput() is expected to return false"
//
// On Windows it cannot. UGameUserSettings::SupportsHDRDisplayOutput
// (GameUserSettings.cpp:1145-1152) is
//     #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
//     #else                                  return GRHISupportsHDROutput;
// and PLATFORM_USES_DYNAMIC_HDR_SETTING is 1 on Windows
// (HAL/Windows/WindowsPlatform.h:103). So on this project's target it returns a
// hard-coded true on every panel, HDR-capable or not, and the consequence was
// concrete rather than theoretical: the `if (!SupportsHDRDisplayOutput())` early
// return in ApplyHDRSettings() was DEAD CODE, every apply went down the HDR path,
// and every apply asked the engine to enable HDR on a display that cannot do it —
// which the engine answers by force-disabling and logging. The one thing this
// block was supposed to establish (that the SDR path is what actually runs here)
// was therefore never established by the code; it was assumed.
// Research/hdr_nits_58_2026-09-29.md §5 step 3 repeats the same inversion, so the
// audit's step 3 is wrong about the #if even though its conclusion — that the
// display is the gate — is right.
//
// The fix is not to trust either function but to ask the question the engine
// itself asks, which is what IsHDRActive() does. Everything below is built on
// that, and the SDR branch is now REACHED rather than assumed.
//
// WHAT IS STILL TRUE AND STILL UNVERIFIABLE HERE: this machine has no HDR-capable
// display (both attached panels report no HDR), so IsHDRActive() is expected to
// return false, the SDR path is what runs, and the calibration steps have no
// display to calibrate against. Treat HDR as code-complete and menu-exposed, NOT
// as verified-working. A project item that is deferred is not complete — this is
// that gap, stated plainly and unchanged in substance by the fix above.
//
// The SDR fallback still needs no rendering code: with HDR off the engine uses its
// normal tonemapper into an 8-bit sRGB backbuffer at DisplayGamma 2.2, which is
// the shipped default. What it DOES now need is a stated reference point and a
// report, and both are below — see ApplySDRFallback(). Windows Auto HDR must be
// OFF while comparing, or the OS fake-HDRs the game and the comparison is
// meaningless.
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::IsHDRActive() const
{
	// ::IsHDREnabled() is RenderCore's free function (HDRHelper.h:8, body
	// RenderCore.cpp:433-436), NOT this class's member of the same name. The
	// leading :: is load-bearing and not stylistic: UGNGameUserSettings inherits
	// UGameUserSettings::IsHDREnabled() (GameUserSettings.h:442), whose body is
	// `return bUseHDRDisplayOutput;` (GameUserSettings.cpp:1252-1255) — a CONFIG
	// FLAG, not a live query. Unqualified, name lookup would find the member and
	// this function would report what the ini once said, which is precisely the
	// "the ini alone is not proof" case: a config of bUseHDRDisplayOutput=True on
	// a display that force-disables HDR passes that check and lies.
	//
	// The engine's own UI compositor asks it in exactly this form —
	// BatchedElements.cpp:450-452 needs GRHISupportsHDROutput, a non-zero
	// r.HDR.UI.CompositeMode AND IsHDREnabled() before it will composite UI through
	// HDR at all — so this is the same predicate the renderer gates its HDR path
	// on, not a stricter one invented here.
	return ::IsHDREnabled();
}

/**
 * The raw DXGI verdict, with no reference to what this class has asked for.
 *
 * GRHISupportsHDROutput is assigned in exactly one place,
 * FD3D12DynamicRHI::SetupDisplayHDRMetaData, from
 *     OutputDesc.ColorSpace == DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020
 * (WindowsD3D12Device.cpp:594) and re-evaluated on every display change
 * (:636), so it answers "could this machine ever do HDR" and nothing about the
 * player's wishes. It is the check SetHDROutput() needs, and it is NOT the same
 * question IsHDRActive() answers: at the moment a player asks for HDR, the live
 * query is false by definition because the switch has not been thrown yet, so
 * gating an ENABLE on IsHDRActive() would make HDR permanently unrequestable.
 * That is the bug the previous revision of SetHDROutput() walked into from the
 * other direction, by gating on SupportsHDRDisplayOutput() and thereby never
 * gating at all.
 */
static bool IsGNHDRDisplayCapable()
{
	return GRHISupportsHDROutput;
}

bool UGNGameUserSettings::IsHDRDisplayCapable() const
{
	return IsGNHDRDisplayCapable();
}

void UGNGameUserSettings::SetHDROutput(bool bEnable, int32 PeakNits)
{
	if (bEnable && !IsGNHDRDisplayCapable())
	{
		// Degrade gracefully: the display cannot do HDR, so stay in SDR rather
		// than flip a switch that will do nothing. The engine would force the
		// switch off regardless (GameUserSettings.cpp:1165-1169) — this is the
		// same decision made a few lines earlier, quietly, instead of loudly.
		bEnable = false;
	}

	const int32 ClampedNits = FMath::Clamp(PeakNits, MinPeakNits, MaxPeakNits);

	// Keep the persisted config fields authoritative. EnableHDRDisplayOutput is
	// the live swapchain switch; the fields are what survive a relaunch.
	//
	// ⚠ bUseHDRDisplayOutput IS SET TO FALSE HERE ON AN UNSUPPORTED DISPLAY, and
	// that is the single most consequential line in this section. The field is a
	// UPROPERTY(config) (GameUserSettings.h:599-600), so a player on an SDR panel
	// who once ran on an HDR one comes back with bUseHDRDisplayOutput=True in
	// GameUserSettings.ini, and every later reader of the CONFIG would report HDR
	// on a machine that cannot do it. Writing the refusal back is what keeps
	// "what the player asked for" and "what this machine can do" from diverging in
	// the one direction that is invisible in a log.
	bUseHDRDisplayOutput = bEnable;
	EnableHDRDisplayOutput(bEnable, ClampedNits);
}

void UGNGameUserSettings::SetPeakNits(int32 Nits)
{
	SetMaximumHDRDisplayNits(FMath::Clamp(Nits, MinPeakNits, MaxPeakNits));
}

void UGNGameUserSettings::SetPaperWhiteNits(float Nits)
{
	SetHDRPaperWhiteNits(FMath::Clamp(Nits, MinPaperWhiteNits, MaxPaperWhiteNits));
}

void UGNGameUserSettings::SetUILuminance(bool bSeparate, float UINits)
{
	SetHDRUILuminanceSeparate(bSeparate);
	if (bSeparate)
	{
		SetHDRUILuminanceNits(FMath::Clamp(UINits, MinPaperWhiteNits, MaxPaperWhiteNits));
	}
}

void UGNGameUserSettings::SetSDRDiffuseWhiteNits(float Nits)
{
	// Clamped to the same band as paper white, and for the same reason: this is a
	// luminance reference in nits, so a hand-edited config carrying 40000 must not
	// be able to present a number no monitor has a unit for. The floor is 1 rather
	// than MinPaperWhiteNits because the value's floor is "not black", not
	// "reference white" — this is a measured reading, and a legitimately dim room
	// measures low.
	HDRSDRDiffuseWhiteNits = FMath::Clamp(Nits, 1.0f, 400.0f);
}

void UGNGameUserSettings::SetPlayerPaperWhiteForced(bool bForced)
{
	// A pure field write, like every other Set* here, for the same reason
	// SetFrameGenMode gives: a standalone cvar write would run outside the
	// apply's verification pass and its refusal would be discarded by the next
	// pass's reset. The value is carried by ApplyHDRSettings().
	bHDRForcePlayerPaperWhite = bForced;
}

void UGNGameUserSettings::SetHDRUILevel(float Level)
{
	// 1.0..4.0, matching the UPROPERTY meta. Above 4 the UI is brighter than
	// anything behind it and the composition stops being readable, which is the
	// opposite of what a calibration is for; below 1.0 the UI can sink into the
	// scene on a dark horror night, which is the failure this project's
	// bIsHDRUILuminanceSeparate default already exists to prevent.
	HDRUILevel = FMath::Clamp(Level, 1.0f, 4.0f);
}

// ---------------------------------------------------------------------------
// The two branches an HDR apply can take. Both persist; only one writes cvars.
// ---------------------------------------------------------------------------

/**
 * The SDR path, which is a REFERENCE and a REPORT and not a rendering path.
 *
 * There is genuinely nothing to switch: with HDR off the engine tonemaps into an
 * 8-bit sRGB backbuffer at DisplayGamma 2.2, which is the shipped default
 * (BaseEngine.ini:341), and r.HDR.Display.OutputDevice is already 0 = sRGB (LDR)
 * (RenderCore.cpp:342-344). So this function does two things and no more.
 *
 * 1. IT PERSISTS, AND THAT IS THE PART THAT LOOKS LIKE A NO-OP BUT IS NOT. A
 *    player who calibrated on an HDR panel and then plays on an SDR one must keep
 *    their HDR numbers for when the panel comes back, and a player who has never
 *    seen an HDR panel must still get a written config rather than an absent one —
 *    so the calibration values are saved either way, and only the OUTPUT SWITCH is
 *    withheld. The previous revision's early return did save, which is right; what
 *    it could not do was tell anyone, because its gate was a hard-coded true.
 *
 * 2. IT REPORTS, under a pseudo-name rather than a cvar name, because the reason
 *    has no cvar: the panel never advertised
 *    DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020 (WindowsD3D12Device.cpp:594).
 *    The refusal goes into GetUnappliedCVarNames() so the menu's existing
 *    "requested but not applied" line renders it, on the same channel as a cvar a
 *    stronger source owns and a frame-gen multiplier the GPU refused. Silence here
 *    is the failure mode this project keeps paying for: a setting that reports
 *    itself and one that does not.
 *
 * ⚠ AND IT IS REACHED ONLY WHEN THE PLAYER ASKED FOR HDR. Applying settings on a
 * machine with no HDR panel is the normal case, not a failure, and reporting it on
 * every boot would pin DidLastApplyTakeEffect() to false forever and cry wolf.
 */
void UGNGameUserSettings::ApplySDRFallback(bool bHDROutputRequested)
{
	// ⚠ SELF-CONTAINED VERIFICATION PASS, AND IT IS NOT DEFENSIVENESS. The
	// refusal below goes through GNNoteUnapplied, which writes the FILE-STATIC
	// staging array — that array is only drained into the members by
	// GNEndApplyVerification, and the next GNBeginApplyVerification resets it. So a
	// standalone call to this function outside an apply pass would have its report
	// thrown away by whatever ran next, and the one caller that can reach it
	// directly is a test or a commandlet, which is exactly where a discarded report
	// is hardest to notice. Opening and closing a pass here is a no-op when called
	// from ApplyHDRSettings (the depth counter makes the inner pair do nothing) and
	// makes the standalone call report correctly.
	GNBeginApplyVerification();

	// ⚠ THE REQUEST COMES IN AS A PARAMETER AND MUST NOT BE RE-READ FROM
	// bUseHDRDisplayOutput HERE, and that is the whole reason this function takes
	// one. The engine writes that field back itself: on a force-off,
	// EnableHDRDisplayOutputInternal sets bUseHDRDisplayOutput = false
	// (GameUserSettings.cpp:1186). So a caller that reached here THROUGH the
	// switch — which is the second gate in ApplyHDRSettings, and the only one that
	// ever means anything on an HDR-capable machine — arrives with the flag
	// already cleared by the very refusal it is meant to report, and reading it
	// here would make the report permanently silent on exactly the case it exists
	// for. The request is a fact about what the player asked for; only the caller
	// knows it, because only the caller saw it before the engine overwrote it.
	if (bHDROutputRequested)
	{
		GNNoteUnapplied(G_HDRDisplayUnsupportedName);
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: HDR output was requested but the display does not support it, so the game is ")
			TEXT("running the SDR trim (diffuse white %.0f nits). The display never advertised ")
			TEXT("DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020, and r.AllowHDR is ECVF_ReadOnly, so there is no ")
			TEXT("code or config fix — the panel, the cable or the Windows HDR toggle is the fix. ")
			TEXT("GetUnappliedCVarNames() reports it."),
			HDRSDRDiffuseWhiteNits);
	}
	else
	{
		UE_LOG(LogTemp, Verbose,
			TEXT("GN settings: no HDR-capable display; running the SDR trim (diffuse white %.0f nits)."),
			HDRSDRDiffuseWhiteNits);
	}

	// The calibration values still persist, on both branches, so attaching an HDR
	// panel later needs no re-calibration. See (1) above.
	SaveConfig();

	GNEndApplyVerification(*this);
}

void UGNGameUserSettings::ApplyHDRSettings()
{
	GNBeginApplyVerification();

	// The player's request, captured BEFORE anything can overwrite it. Read
	// GameUserSettings.cpp:1186 for why that matters: the engine assigns
	// bUseHDRDisplayOutput = false itself on a force-off, so by the time the second
	// gate below runs, the field no longer records what was asked for.
	const bool bHDROutputRequested = bUseHDRDisplayOutput;

	// GATE 1 — CAN THIS DISPLAY DO HDR AT ALL. The old
	// `if (!SupportsHDRDisplayOutput())` was a hard-coded false on Windows
	// (PLATFORM_USES_DYNAMIC_HDR_SETTING == 1, GameUserSettings.cpp:1145-1152), so
	// it never fired and the SDR branch was unreachable on the one platform this
	// project ships. This gate asks the question that one was supposed to ask.
	if (!IsGNHDRDisplayCapable())
	{
		ApplySDRFallback(bHDROutputRequested);
		GNEndApplyVerification(*this);
		return;
	}

	// The switch SECOND, and the cvar set third, and the order is load-bearing.
	// BatchedElements.cpp:450-452 gates the HDR UI composite on
	// GRHISupportsHDROutput && r.HDR.UI.CompositeMode && IsHDREnabled(), so the
	// composite mode is inert until this switch is on — writing it earlier would be
	// writing a value nothing reads yet, and reading it back would report success
	// for a cvar that has no effect.
	SetHDREnabled(bHDROutputRequested);

	// GATE 2 — IS IT ACTUALLY ON. Necessary because capability is not the same
	// question, and the engine's own answer can still be no: the request is
	// hard-forced off with "Tried to enable HDR display output but unsupported or
	// disallowed, forcing off." (GameUserSettings.cpp:1165-1169), and
	// IsHDRAllowed() — which honours -hdr / -nohdr (RenderCore.cpp:438-443) — is
	// the other half of that condition. A -nohdr launch reaches this function with
	// a perfectly capable display and a perfectly valid config, so gate 1 alone
	// would send it down the HDR path and produce a cvar set for a frame that is
	// rendering SDR. This is also exactly the case the audit's item 14 says the
	// ini alone cannot prove either way.
	if (!IsHDRActive())
	{
		ApplySDRFallback(bHDROutputRequested);
		GNEndApplyVerification(*this);
		return;
	}

	// The five persisted fields, pushed through their own setters so the clamp
	// policy in this class is the only place bounds are decided. These are the
	// PARENT's config properties (GameUserSettings.h:604-620), deliberately not
	// redeclared here — see the block on the UPROPERTYs.
	//
	// bUseHDRDisplayCalibration is the interesting one: it is what makes the
	// engine set r.HDR.Display.OverrideOSMaxLuminance
	// (UnrealEngine.cpp:1107-1108), which is the whole "the player's measurement
	// beats the OS's EDID claim" mechanism. It is written HERE, as a config field,
	// and deliberately NOT as a direct cvar write — that cvar is a BOOL variable
	// (RenderCore.cpp:379-383) owned by the sink, and this file's only cvar
	// writers are the int and float ones, which would be writing a bool-backed
	// variable through the wrong accessor to reach a value the engine is about to
	// overwrite from this very field anyway.
	SetHDRCalibrationUsed(true);
	SetMaximumHDRDisplayNits(FMath::Clamp(HDRDisplayOutputNits, MinPeakNits, MaxPeakNits));
	SetHDRPaperWhiteNits(FMath::Clamp(HDRPaperWhiteNits, MinPaperWhiteNits, MaxPaperWhiteNits));
	SetHDRUILuminanceSeparate(bIsHDRUILuminanceSeparate);
	if (bIsHDRUILuminanceSeparate)
	{
		SetHDRUILuminanceNits(FMath::Clamp(HDRUILuminanceNits, MinPaperWhiteNits, MaxPaperWhiteNits));
	}

	// ONE-SHOT SWITCH, RE-CALLABLE TO CHANGE THE TARGET LUMINANCE. It writes
	// HDRDisplayOutputNits as a side effect (GameUserSettings.cpp:1188) and, on a
	// force-off, writes bUseHDRDisplayOutput = false (:1186).
	//
	// ⚠ IT DELIBERATELY RE-READS THE FIELD RATHER THAN PASSING THE CAPTURED
	// REQUEST. If the engine refused above, the field now holds false, and passing
	// the captured true would re-issue a request the engine has already rejected
	// and would re-create the situation gate 2 exists to catch. If it did not
	// refuse, the field still holds true and this is an ordinary re-assert. The
	// peak is re-clamped here rather than trusted, because that assignment is the
	// engine writing an int32 straight out of a parameter.
	EnableHDRDisplayOutput(bUseHDRDisplayOutput, FMath::Clamp(HDRDisplayOutputNits, MinPeakNits, MaxPeakNits));

	// THE ENGINE-OWNED CVARS, moved by making the engine read the fields we just
	// set. r.HDR.PaperWhite, r.HDR.UI.Luminance, r.HDR.UI.Luminance.Mode and
	// r.HDR.Display.OverrideOSMaxLuminance are written UNCONDITIONALLY from these
	// fields by HDRSettingChangedSinkCallback (UnrealEngine.cpp:1105-1120), and
	// that function is registered as a global console-variable sink
	// (UnrealEngine.cpp:1275). So this single call is the supported way to make
	// them move at runtime, and writing the same four cvars from here would be
	// duplicated ownership of one value.
	//
	// ⚠ IT IS A NO-OP UNTIL THE ENGINE MODULE HAS REGISTERED ITS SINK, which it
	// does in UEngine's startup and therefore always has by an apply. A build that
	// somehow had not would silently skip four cvars rather than corrupt them, and
	// the next apply would catch up.
	IConsoleManager::Get().CallAllConsoleVariableSinks();

	// The three this class owns, and only now that HDR is genuinely on.
	ApplyHDROutputCVars();

	SaveConfig();
	GNEndApplyVerification(*this);
}

void UGNGameUserSettings::ApplyHDROutputCVars()
{
	// Nested inside ApplyHDRSettings' own pass, so a refusal recorded here reaches
	// the menu through the OUTERMOST GNEndApplyVerification rather than being
	// reset. The depth counter in the .cpp's staging block is what makes that true;
	// this function is also safe to call on its own, in which case it is its own
	// outermost pass.
	GNBeginApplyVerification();

	// r.HDR.PaperWhite.Mode — the calibration entry point. At the engine default of
	// 0 the platform's paper white wins whenever the platform has one
	// (RenderCore.cpp:427-429), so the player's paper-white slider would drive a
	// cvar the frame does not read. This is the one write in the whole HDR section
	// that the calibration screen exists to make possible.
	SetGNCVarInt(G_HDRPaperWhiteModeCVar, bHDRForcePlayerPaperWhite ? 1 : 0, true, ECVF_SetByGameSetting);

	// r.HDR.UI.CompositeMode — driven from bIsHDRUILuminanceSeparate rather than
	// from a separate preference, so there is exactly one switch for "the UI has
	// its own HDR luminance" and it cannot be half set. The pair is coherent: if
	// the UI luminance is the player's own number, the UI is composited through
	// HDR; if the UI follows the scene's paper white, the standard path is correct
	// and the shader pass would be doing nothing useful. For a horror game whose
	// paper white the player drags DOWN to keep the dark dark, this default of true
	// is what keeps the subtitles readable — and it is a change from the execution
	// plan, which specified false.
	SetGNCVarInt(G_HDRUICompositeModeCVar, bIsHDRUILuminanceSeparate ? 1 : 0, true, ECVF_SetByGameSetting);

	// r.HDR.UI.Level — 1.5 by default. Its own help text notes it is MULTIPLIED INTO
	// r.HDR.UI.Luminance (SlateRHIRenderer.cpp:90), so this is a gain on UI
	// brightness and never a replacement for setting the luminance itself. Written
	// through the FLOAT writer: the int path would truncate 1.5 to 1 and land
	// exactly on the washed-out default this value exists to avoid.
	SetGNCVarFloat(G_HDRUILevelCVar, HDRUILevel, true, ECVF_SetByGameSetting);

	GNEndApplyVerification(*this);
}

void UGNGameUserSettings::BeginHDROutputCalibration()
{
	if (bHDROutputCalibrationOpen)
	{
		return;
	}

	SavedHDROutputNits = GetMaximumHDRDisplayNits();
	SavedHDRPaperWhiteNits = GetHDRPaperWhiteNits();
	SavedHDRUINits = GetHDRUILuminanceNits();
	// IsHDRActive(), NOT IsHDREnabled(). IsHDREnabled() is the parent's member
	// (GameUserSettings.h:442) and its body is `return bUseHDRDisplayOutput;`
	// (GameUserSettings.cpp:1252-1255) — a config flag. Snapshotting that would
	// restore a REQUEST on revert, not a STATE, and on this project it would
	// restore true on a display that force-disabled it, so Cancel would leave the
	// config claiming HDR. The live query is the only thing that survives a
	// round-trip honestly.
	bSavedHDROutputEnabled = IsHDRActive();
	bSavedHDRUISeparate = IsHDRUILuminanceSeparate();
	bHDROutputCalibrationOpen = true;
	HDROutputCalibrationStep = GetFirstHDROutputCalibrationStep();
}

void UGNGameUserSettings::RevertHDROutputCalibration()
{
	if (!bHDROutputCalibrationOpen)
	{
		return;
	}

	SetPeakNits(SavedHDROutputNits);
	SetPaperWhiteNits(SavedHDRPaperWhiteNits);
	// These two were missing their `b` prefix and referenced names that do not
	// exist (the members are bSavedHDROutputEnabled / bSavedHDRUISeparate,
	// GNGameUserSettings.h:1978-1979). That made this function — and therefore the
	// whole translation unit — fail to compile. Caught by the compiler while
	// adding the audio loudness settings; the HDR revert path had never been
	// built since those members were renamed.
	SetUILuminance(bSavedHDRUISeparate, SavedHDRUINits);
	SetHDROutput(bSavedHDROutputEnabled, SavedHDROutputNits);
	ApplyHDRSettings();

	bHDROutputCalibrationOpen = false;
	// The step goes back to Idle with the session, and NOT to where the player had
	// got to. A reverted calibration has produced no values, so leaving the cursor
	// on MeasuredPeak would tell a widget that a measurement exists when the only
	// thing that exists is the snapshot that was just put back.
	HDROutputCalibrationStep = EGN_HDRCalibStep::Idle;
}

// ---------------------------------------------------------------------------
// The calibration step machine. Small on purpose: it is a cursor, not a workflow.
// ---------------------------------------------------------------------------

void UGNGameUserSettings::SetHDROutputCalibrationStep(EGN_HDRCalibStep Step)
{
	// ⚠ THE STORED VALUE IS NOT CLAMPED TO THE ENUM, AND THE RESOLUTION IS TO
	// IDLE, NOT TO A NEIGHBOUR. An unrecognised value can only arrive from a
	// hand-edited save or from a build whose enum had more members than this one;
	// snapping it to the nearest real step would invent a calibration stage the
	// player never asked for, and CommitHDROutputCalibration() would then persist
	// whatever values that stage implied. Idle is inert and says nothing, which is
	// the correct answer to a question this class cannot understand.
	//
	// The same reasoning as ApplyAudioQuality's default arm and
	// IsAAModeSelectable's tail: an unrecognised selection resolves to a state
	// that is safe, and the gap between request and delivery is reported rather
	// than hidden.
	switch (Step)
	{
	case EGN_HDRCalibStep::PaperWhite:
	case EGN_HDRCalibStep::MeasuredPeak:
	case EGN_HDRCalibStep::Trim:
	case EGN_HDRCalibStep::Done:
	case EGN_HDRCalibStep::Idle:
		HDROutputCalibrationStep = Step;
		break;
	default:
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: calibration step %d is not a step this build knows; treating it as Idle. ")
			TEXT("No values were recorded for it."),
			static_cast<int32>(Step));
		HDROutputCalibrationStep = EGN_HDRCalibStep::Idle;
		break;
	}
}

void UGNGameUserSettings::AdvanceHDROutputCalibrationStep()
{
	// Saturating, not wrapping. Wrapping would put a widget that advances past
	// Done back on PaperWhite with the session still open, which reads as "start
	// again" and silently discards whatever the player recorded on the way.
	if (HDROutputCalibrationStep >= GetLastHDROutputCalibrationStep())
	{
		HDROutputCalibrationStep = GetLastHDROutputCalibrationStep();
		return;
	}
	HDROutputCalibrationStep = static_cast<EGN_HDRCalibStep>(
		static_cast<uint8>(HDROutputCalibrationStep) + 1);
}

void UGNGameUserSettings::CommitHDROutputCalibration()
{
	// Idempotent and safe with no session open, because the widget's Apply button
	// can be pressed on a screen the player reached without going through Begin.
	// There is nothing to guard here: the values being committed are the config
	// FIELDS, which is what persists, and they are already clamped by every
	// setter on the way in.
	//
	// ⛔ RV02-08 — Done, NOT GetLast(). The last REAL step is Trim, and
	// AdvanceHDROutputCalibrationStep saturates there, so assigning GetLast()
	// made the post-commit state indistinguishable from "the player is still on
	// the last page" and left the enum's own terminal state unreachable from
	// anywhere. EGN_HDRCalibStep::Done is declared as "Every step recorded.
	// Commit persists; there is nothing further to decide" — that is exactly
	// this line, and GetLast()'s own comment already says Done is where a
	// commit lands.
	HDROutputCalibrationStep = EGN_HDRCalibStep::Done;

	// The full apply, not just the cvar set: committing has to push the engine
	// switch too, because a calibration that measured a peak on a display that was
	// running SDR has changed HDRDisplayOutputNits and the swapchain target with
	// it. ApplyHDRSettings re-gates on IsHDRActive() and falls back with a report
	// if the request cannot be honoured, so a commit on an incapable display ends
	// in the SDR branch rather than in a silent no-op.
	ApplyHDRSettings();

	bHDROutputCalibrationOpen = false;

	UE_LOG(LogTemp, Log,
		TEXT("GN settings: HDR calibration committed — peak %d nits, paper white %.0f nits, UI %.0f nits ")
		TEXT("(separate: %s), UI level %.2f, SDR trim %.0f nits. HDR active: %s."),
		HDRDisplayOutputNits, HDRPaperWhiteNits, HDRUILuminanceNits,
		bIsHDRUILuminanceSeparate ? TEXT("yes") : TEXT("no"),
		HDRUILevel, HDRSDRDiffuseWhiteNits,
		IsHDRActive() ? TEXT("yes") : TEXT("no"));
}

EGN_HDRCalibStep UGNGameUserSettings::GetFirstHDROutputCalibrationStep()
{
	// Not the enum's first member, on purpose: Idle is a state, not a step, and
	// "the first step of the walkthrough" is PaperWhite. Returning Idle here would
	// make BeginHDROutputCalibration open on a step with no instructions.
	return EGN_HDRCalibStep::PaperWhite;
}

EGN_HDRCalibStep UGNGameUserSettings::GetLastHDROutputCalibrationStep()
{
	// The last REAL step is Trim; Done is the terminal state a commit lands in. A
	// progress indicator sized from this therefore counts three pages, which is
	// the number of measurements that actually exist.
	return EGN_HDRCalibStep::Trim;
}

// ---------------------------------------------------------------------------
// Audio loudness
//
// ⚠ SCOPE, STATED PLAINLY: this is a GAIN, not a limiter, and not a codec
// switch. The master bus in REAPER carries a true-peak brickwall at -4 dBFS
// (ReaLimit, Threshold and Ceiling both at -4 dB); this multiplies the result.
// Turning this up past 0 dB WILL push peaks above -4 dBFS, because nothing
// downstream re-limits. That is the intended behaviour of a user loudness
// control and the reason the -4 dBFS ceiling exists at all: it is headroom for
// exactly this knob.
// ---------------------------------------------------------------------------

float UGNGameUserSettings::GetMasterLoudnessGain() const
{
	// 10^(dB/20) is the amplitude convention (20 = power ratio, so a halving of
	// amplitude is a third of the power). Using /20 rather than /10 is the whole
	// difference between "linear amplitude" and "power", and the user asked for
	// linear, so this is /20.
	return FMath::Pow(10.0f, MasterLoudnessDb / 20.0f);
}

void UGNGameUserSettings::SetMasterLoudnessDb(float dB)
{
	// Clamp to the same range the UPROPERTY meta advertises, so a Blueprint or a
	// corrupted config cannot drive the gain to something absurd.
	MasterLoudnessDb = FMath::Clamp(dB, -60.0f, 12.0f);
	ApplyMasterLoudness();
}

void UGNGameUserSettings::ApplyMasterLoudness()
{
	// No audio device: a commandlet (-run=...), a dedicated server, or a build
	// that failed to create the mixer. Not an error worth failing on — the
	// setting stays persisted and will apply on the next real boot.
	FAudioDevice* AudioDevice = nullptr;
	if (GEngine)
	{
		AudioDevice = GEngine->GetMainAudioDeviceRaw();
	}
	if (!AudioDevice)
	{
		UE_LOG(LogTemp, Log, TEXT("GN audio: no audio device — loudness %.1f dB stored but not applied."), MasterLoudnessDb);
		return;
	}

	const float Gain = GetMasterLoudnessGain();

	// API NOTES — every call below was checked against THIS engine install.
	// Two plausible-looking calls do not exist and would not have compiled:
	//
	//  · FAudioDevice has NO GetMasterSoundClass(). The string "MasterSoundClass"
	//    does not appear in AudioDevice.h, AudioMixerDevice.h or SoundClass.h.
	//    RootSoundClasses (AudioDevice.cpp:2586) is a LOCAL inside
	//    ParseSoundClasses(), not reachable state.
	//  · USoundClass is MinimalAPI (SoundClass.h:207) and sound classes live in a
	//    device-owned TMap (AudioDevice.h:2112) reachable only via
	//    GetSoundClassCurrentProperties() — which needs a USoundClass object, and
	//    this project ships no SoundClass or SoundMix asset (Content/ has zero
	//    matching .uasset). So the sound-class route needs content that does not
	//    exist, and was not invented to make this compile.
	//
	// SetTransientPrimaryVolume IS the correct lever, and it is safe to call from
	// the game thread despite the check(IsInAudioThread()) on its getter: the
	// setter tests !IsInAudioThread() itself and marshals the work onto the audio
	// thread via FAudioThread::RunCommandOnAudioThread (AudioDevice.cpp, the
	// SetTransientPrimaryVolume body). Passing a game-thread call straight to
	// GetTransientPrimaryVolume is what would assert.
	//
	// A zero TimeSec is not available on this call, so the change is applied at
	// the next audio-thread pump rather than ramped. That is intentional: a
	// settings slider should be instant, and a ramp on every slider tick would
	// zipper.
	AudioDevice->SetTransientPrimaryVolume(Gain);

	UE_LOG(LogTemp, Log, TEXT("GN audio: master loudness %.1f dB -> gain %.4f (linear)"), MasterLoudnessDb, Gain);
}

// ---------------------------------------------------------------------------
// Music-lane loudness — the knob the ratio complaint needed.
//
// Not an audio-device call, and that is the whole difference from the master
// row above: FAudioDevice::SetTransientPrimaryVolume has no per-lane form, and
// the sound-class route needs a USoundClass asset this project does not ship
// (see ApplyMasterLoudness). So the trim is carried on the VALUE and applied by
// the one place that finalises a music voice's gain,
// UGNAudioDirector::StartClipOnVoice, through EGNVoiceRole::Music.
// ---------------------------------------------------------------------------

float UGNGameUserSettings::GetMusicLoudnessGain() const
{
	// Amplitude convention, /20 rather than /10 — same reason as the master
	// conversion above: -6 dB must read as exactly half the amplitude.
	return FMath::Pow(10.0f, MusicLoudnessDb / 20.0f);
}

void UGNGameUserSettings::SetMusicLoudnessDb(float dB)
{
	// Clamped to the same pair the UPROPERTY meta advertises, so a corrupted
	// config or a Blueprint cannot drive the lane anywhere the ceiling comment
	// did not reason about.
	MusicLoudnessDb = FMath::Clamp(dB, GetMinMusicLoudnessDb(), GetMaxMusicLoudnessDb());

	// Logged, and it is the only runtime evidence this setting has: the director
	// prints the effective gain on the music lines, so a packaged run can be
	// told apart from one where the slider wrote a value nobody read.
	UE_LOG(LogTemp, Log, TEXT("GN audio: music loudness %.1f dB -> gain %.4f (linear)"),
		MusicLoudnessDb, GetMusicLoudnessGain());
}

// ---------------------------------------------------------------------------
// Subtitle size
//
// The table, not a curve. Four named steps are what the settings row offers, so
// the multiplier a player gets is exactly the one the row's label says, and
// Normal is 1.0 because that is the shipped 28 px line - a machine whose ini
// predates this setting must render the subtitles it always rendered.
// ---------------------------------------------------------------------------

float UGNGameUserSettings::GetSubtitleScaleMultiplier(EGN_SubtitleScale Scale)
{
	switch (Scale)
	{
	case EGN_SubtitleScale::Small:		return 0.85f;
	case EGN_SubtitleScale::Normal:		return 1.0f;
	case EGN_SubtitleScale::Large:		return 1.2f;
	case EGN_SubtitleScale::ExtraLarge:	return 1.45f;
	}
	// An ordinal from a newer build. Normal is the SAFE fallback rather than the
	// largest step: a subtitle that is too small is a readability complaint, and
	// a subtitle that overflows its band is a defect the widget cannot lay out
	// around.
	return 1.0f;
}

void UGNGameUserSettings::SetDifficultyPreset(EGNDifficulty Difficulty)
{
	const int32 Ordinal = static_cast<int32>(Difficulty);
	const int32 MaxOrdinal = static_cast<int32>(EGNDifficulty::Nightmare);

	// Same clamp as SetSubtitleScale and for the same reason: a config from a
	// newer build can carry an ordinal this build has no row for, and the
	// consumer (AGNThreat) must never receive one. Normal is the documented
	// fallback — it is the shipped night, so an unrecognised value degrades to
	// "the game as it always was" rather than to Easy or Nightmare.
	DifficultyPreset = (Ordinal >= 0 && Ordinal <= MaxOrdinal)
		? Difficulty : EGNDifficulty::Normal;

	// ⛔ NO SaveConfig HERE, deliberately — the SubtitleScale setter above does
	// not write one either, and this class's persistence rule is that the
	// ENCLOSING apply owns the file (ApplyNonResolutionSettings' single
	// SaveConfig in the !bAutoApplyHDROutput arm, and ApplyAndSaveSettings in
	// the menu). A setter that flushes the ini on every call is exactly the
	// per-slider-tick write the audio-apply block near the end of this file
	// exists to avoid ("deliberately share one SaveConfig rather than each
	// writing the file on every slider tick").

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] difficulty preset=%s ordinal=%d"),
		*UGNDifficultyProfile::GetPresetId(DifficultyPreset).ToString(),
		static_cast<int32>(DifficultyPreset));
}

void UGNGameUserSettings::SetSubtitleScale(EGN_SubtitleScale Scale)
{
	const int32 Ordinal = static_cast<int32>(Scale);
	const int32 MaxOrdinal = static_cast<int32>(EGN_SubtitleScale::ExtraLarge);

	// A config written by a newer build can carry an ordinal this build has no
	// member for. Storing it unchanged would make GetSubtitleScale() return a
	// value no switch handles; Normal is the documented fallback.
	SubtitleScale = (Ordinal >= 0 && Ordinal <= MaxOrdinal)
		? Scale : EGN_SubtitleScale::Normal;

	UE_LOG(LogTemp, Log, TEXT("GN interface: subtitle scale ordinal=%d multiplier=%.2f"),
		static_cast<int32>(SubtitleScale), GetSubtitleScaleMultiplier(SubtitleScale));
}

// ---------------------------------------------------------------------------
// Persisted input remaps
//
// ⛔ STORAGE ONLY. Nothing here touches a UInputMappingContext; the live binding
// is moved by UGNMenuSystem::ApplyRebindsToMappingContext and by nothing else.
// The split is deliberate: this class is serialisable from disk before any
// world, pawn or mapping context exists, and a setter that tried to bind here
// would need a player that the settings screen may not have yet.
// ---------------------------------------------------------------------------

void UGNGameUserSettings::SetInputRebind(FName ActionName, FKey Key)
{
	if (ActionName.IsNone() || !Key.IsValid())
	{
		// An invalid entry is a REMOVAL, not a stored broken row: the applier
		// skips invalid rows, and leaving one behind would make a reset look
		// like it did not take when the config is read back.
		InputRebinds.RemoveAll([ActionName](const FGNInputRebind& Entry)
		{
			return Entry.ActionName == ActionName;
		});
		return;
	}

	for (FGNInputRebind& Entry : InputRebinds)
	{
		if (Entry.ActionName == ActionName)
		{
			Entry.Key = Key;
			UE_LOG(LogTemp, Log, TEXT("GN input: rebind stored verb=%s key=%s"),
				*ActionName.ToString(), *Key.ToString());
			return;
		}
	}

	FGNInputRebind Entry;
	Entry.ActionName = ActionName;
	Entry.Key = Key;
	InputRebinds.Add(Entry);
	UE_LOG(LogTemp, Log, TEXT("GN input: rebind stored verb=%s key=%s"),
		*ActionName.ToString(), *Key.ToString());
}

bool UGNGameUserSettings::FindInputRebind(FName ActionName, FKey& OutKey) const
{
	for (const FGNInputRebind& Entry : InputRebinds)
	{
		if (Entry.ActionName == ActionName && Entry.IsValid())
		{
			OutKey = Entry.Key;
			return true;
		}
	}
	return false;
}

void UGNGameUserSettings::ClearInputRebinds()
{
	const int32 Removed = InputRebinds.Num();
	InputRebinds.Reset();
	UE_LOG(LogTemp, Log, TEXT("GN input: rebinds cleared entries=%d"), Removed);
}

// ---------------------------------------------------------------------------
// Audio quality tier
//
// ⛔ WHAT THIS SECTION IS NOT, restated once here because the whole file's
// doctrine is that a claim without a file:line is a hypothesis.
//
// It is NOT a codec switch. It is a SELECTION BETWEEN TWO ALREADY-IMPORTED
// ASSET SETS. The distinction is not pedantry; it is the difference between a
// feature that works and a settings row that lies:
//
//  · USoundWave::CompressionQuality is read at IMPORT/COOK only. Its sole
//    consumer is the cook — AudioDerivedData.cpp:1678 lifts it into the build
//    inputs, :1916 / :2168 fold it into QualityInfo.Quality through
//    CalculateModifiedCompressionQuality (clamped 1..100, :1717-1720), and :210
//    hashes it into the DDC key so a change invalidates the cached compressed
//    audio.
//  · The only code that writes it after load is
//    USoundWave::PostEditChangeProperty (SoundWave.cpp:3391-3402), and that
//    override is declared inside #if WITH_EDITOR (SoundWave.h:1155-1156). In a
//    cooked build the override does not exist.
//  · ⛔ THE DECISIVE ONE: USoundWave::SetSoundAssetCompressionType is the
//    engine's only public codec setter and its ENTIRE BODY is inside
//    #if WITH_EDITOR — SoundWave.cpp:1565-1592, #if at :1567, #endif at :1591.
//    Outside the editor it is an empty function. Not a hidden switch, not an
//    expensive one: no function.
//  · Mutating UAudioSettings::DefaultAudioCompressionType at runtime would not
//    help either. GetSoundAssetCompressionType's non-editor branch caches it in
//    a function-local static, ONCE (SoundWave.cpp:1541-1551), so a later write
//    is never consulted.
//  · No cvar exists to fall back on: nothing matching Audio.*ompress is
//    registered anywhere in Engine/Source/Runtime, and the literal
//    "AudioCompressionQuality" has ZERO hits in Engine/Source — which
//    Config/DefaultEngine.ini:677-694 already recorded. The one other quality knob,
//    CompressionQualityModifier (AudioCompressionSettingsUtils.cpp:156-159), is
//    read out of a PLATFORM ini and multiplied into that same cook-time value.
//
// So there is no cvar to write here, and writing one would be exactly the
// silent no-op this file exists to prevent. What the tier does instead is choose
// which asset is played — which IS something a runtime setting can honestly do.
// ---------------------------------------------------------------------------

namespace
{
	/**
	 * The name audio-tier refusals are reported under.
	 *
	 * ⛔ NOT A CVAR, and the name says so — it is a pseudo-name in the same
	 * channel, on purpose. The class already reports two non-cvar findings
	 * through GetUnappliedCVarNames(): the sg.* group (a tier whose
	 * scalability level did not land) and the frame generation mode (a
	 * multiplier the GPU refused). The header states the design intent in so
	 * many words: "Frame generation reports through GetUnappliedCVarNames()
	 * too, so one 'requested but not applied' line covers cvars and the FG mode
	 * alike." Adding audio is not a new concept for the menu, it is a third
	 * member of an existing list, and a separate channel would be a UI change
	 * the menu owner has not asked for.
	 */
	const TCHAR* const G_AudioTierName = TEXT("Audio.LossyTierAssets");

	/**
	 * True when Path is Root itself or lies underneath it.
	 *
	 * ⚠ THE SEPARATOR TEST IS LOAD-BEARING, AND THIS IS A BUG THAT ONLY EXISTS
	 * ONCE THE FEATURE WORKS. "/Game/Audio" is a plain PREFIX of
	 * "/Game/Audio_Lossy", so a bare StartsWith would classify a lossy asset as
	 * lossless and rewrite its path into "/Game/Audio_Lossy_Lossy/SFX/foo" —
	 * resolving to nothing, on the one path the tier exists to serve. Before the
	 * parallel lossy import lands there is no lossy asset to misclassify and the
	 * bug is invisible; the moment the feature starts working it is in the log.
	 * A separator (or end-of-string) after the root is what makes the two roots
	 * genuinely disjoint.
	 */
	bool IsPathUnderAudioRoot(const FString& Path, const FString& Root)
	{
		// ESearchCase is spelled out rather than left to the default, which is
		// IgnoreCase (UnrealString.h.inl:1517). It makes no difference to the
		// result here and that is worth saying: the only caller passes
		// USoundWave::GetOutermost()->GetName(), which is the canonical name of
		// an already-loaded package, so the case is whatever the package system
		// says it is and the roots are compared in the same convention. Spelled
		// out because a reader of this file should never have to guess which
		// default a path comparison is relying on.
		if (!Path.StartsWith(Root, ESearchCase::IgnoreCase))
		{
			return false;
		}
		return Path.Len() == Root.Len() || Path[Root.Len()] == TCHAR('/');
	}
}

// ---------------------------------------------------------------------------
// Availability
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::IsLossyAudioTierImported() const
{
	// Cached for the lifetime of an apply, because this is a recursive
	// asset-registry query and the resolve path calls it per cue. The cache is
	// invalidated by ApplyAudioQuality() and SetAudioQuality() and by nothing
	// else, so the answer is at most one apply stale — the same contract
	// bLastApplyVerified already has, and the reason it is NOT a live query is
	// written on the cache's declaration.
	if (bLossyTierImportedCacheValid)
	{
		return bLossyTierImportedCached;
	}

	// FAILS CLOSED. A missing asset registry, an unmounted content root or an
	// empty folder all report "not imported", because a feature that cannot be
	// proven present must not be offered. This is the opposite default from
	// IsDLSSAvailable(), which also fails closed but is describing a cvar that
	// either exists or does not; here the answer decides whether the player is
	// shown a codec they cannot actually hear, so silence is the safe answer.
	const IAssetRegistry* Registry = IAssetRegistry::Get();
	if (!Registry)
	{
		// A commandlet that never started asset scanning, or a build with the
		// module compiled out. Not an error worth failing on.
		return false;
	}

	FARFilter Filter;
	Filter.PackagePaths.Add(GetLossyAudioRoot());
	Filter.ClassPaths.Add(USoundWave::StaticClass()->GetClassPathName());
	Filter.bRecursivePaths = true;
	// ⛔ THIS FLAG IS WHY THE ANSWER IS TRUSTWORTHY IN A PACKAGED BUILD.
	// bIncludeOnlyOnDiskAssets restricts the query to gathered data rather than
	// scanning live UObjects, so it answers "is this in THIS build's content" —
	// which is true for an asset inside a pak and false for one that was merely
	// open in the editor on the machine that made the build. Any other flag
	// would let a developer's unsaved session make a lossy tier look shippable.
	Filter.bIncludeOnlyOnDiskAssets = true;

	TArray<FAssetData> Found;
	if (!Registry->GetAssets(Filter, Found))
	{
		// The query itself failed — the registry is mid-load, or the module is
		// present but not initialised. Found is then meaningless, so the honest
		// answer is "not proven present" and the cache is deliberately NOT
		// written: leaving it invalid means the next call re-asks, and a failed
		// query is a transient condition that a later one may well not share.
		return false;
	}

	bLossyTierImportedCached = Found.Num() > 0;
	bLossyTierImportedCacheValid = true;
	return bLossyTierImportedCached;
}

bool UGNGameUserSettings::IsAudioQualitySelectable(EGN_AudioQuality Quality) const
{
	switch (Quality)
	{
	case EGN_AudioQuality::Lossless:
		// Always offered, and not as a convenience. This is the tier the project
		// already ships (Config/DefaultEngine.ini:707
		// DefaultAudioCompressionType=PCM), it is what the 44 VoxCPM2 voice lines
		// already are on disk (fmt tag 1, 48 kHz, 16-bit, per
		// DefaultEngine.ini:673-674 — the paragraph there still says "XTTS";
		// the name is false provenance per known-false-claims §33), and there is
		// nothing to configure — so
		// there is nothing that could fail. Letting a lossy probe error take the
		// lossless row down with it would leave a player with no audio tier at
		// all, which is a worse outcome than one extra row.
		return true;

	case EGN_AudioQuality::Lossy:
		return IsLossyAudioTierImported();

	default:
		// A hand-edited config or a value from a future build. Reported as not
		// selectable rather than optimistically selectable, because
		// GetAppliedAudioQuality() will fall back to Lossless and the menu has to
		// be able to see that difference. Same rule as IsAAModeSelectable()'s
		// tail: an unrecognised row resolves to a working fallback and the gap
		// between request and delivery is reported, never hidden.
		return false;
	}
}

// ---------------------------------------------------------------------------
// The setting
// ---------------------------------------------------------------------------

void UGNGameUserSettings::SetAudioQuality(EGN_AudioQuality Quality)
{
	// A pure field write, matching SetFrameGenMode and the five graphics
	// setters. No cvar is written because no cvar can express this — the
	// evidence is at the top of this section.
	//
	// The memo IS cleared here, and deliberately: a player switching to Lossy
	// must not be answered from a negative that was recorded before the tier
	// changed, and a content import during PIE must not be masked by a miss
	// recorded before it. The availability cache is invalidated for the same
	// reason and in the same breath — leaving it valid would report the OLD
	// tier's answer to a question about the new one, which is the one staleness
	// this class cannot afford, because it is the difference between the menu
	// greying a row that just became usable and greying one that just became
	// unusable.
	AudioQuality = Quality;
	UnresolvedAudioTierPackages.Reset();
	bLossyTierImportedCacheValid = false;
}

EGN_AudioQuality UGNGameUserSettings::GetAppliedAudioQuality() const
{
	// A read-back with teeth, NOT an echo — which is the only reason it exists
	// and the one thing the other two GetApplied* functions on this class cannot
	// offer. GetAppliedFrameGenMode() reads the plugin's own cvars back and
	// therefore necessarily equals what was just written; GetAppliedScalability-
	// Level() reads a registry value the class did not write. This tier has no
	// cvar and no registry value of its own, so the only honest read-back is
	// AVAILABILITY: what the class would actually play right now. A player who
	// picked Lossy while the lossy assets are absent gets Lossless here, and the
	// menu can render what is in effect rather than what was asked for — the gap
	// UI_SPEC.md §6.9 asks to be closed.
	return IsAudioQualitySelectable(AudioQuality) ? AudioQuality : EGN_AudioQuality::Lossless;
}

void UGNGameUserSettings::ApplyAudioQuality()
{
	GNBeginApplyVerification();

	// Nothing is written, and the absence is the implementation rather than a
	// gap: the codec of an imported SoundWave is fixed at import/cook and this
	// engine generation has no runtime codec switch. See the block at the top of
	// this section for the five pieces of evidence, the decisive one being that
	// USoundWave::SetSoundAssetCompressionType is an empty function outside
	// WITH_EDITOR (SoundWave.cpp:1565-1592).
	//
	// What the apply does instead, all three of which are observable:
	//   1. re-probes the resolution memo, so a content import that happened after
	//      the last apply is seen rather than answered from a stale negative;
	//   2. re-probes the lossy availability cache, for the same reason — this is
	//      the point in the frame where "is the lossy set here" is allowed to
	//      change, and it is why the cache's staleness window is one apply
	//      rather than "until restart";
	//   3. records a refusal when the selected tier is not deliverable, which puts
	//      it in front of the player through GetUnappliedCVarNames() and flips
	//      DidLastApplyTakeEffect() — the same channel the graphics settings use
	//      for a cvar a stronger source owns, and the same one frame generation
	//      uses for a multiplier the GPU refused.
	UnresolvedAudioTierPackages.Reset();
	bLossyTierImportedCacheValid = false;

	if (!IsAudioQualitySelectable(AudioQuality))
	{
		GNNoteUnapplied(G_AudioTierName);
		UE_LOG(LogTemp, Warning,
			TEXT("GN audio: tier %d is selected but not deliverable, so the lossless asset is played instead. ")
			TEXT("A SoundWave's codec cannot be changed at runtime — the lossy set has to be IMPORTED ")
			TEXT("under '%s' with SoundAssetCompressionType=OGG and CompressionQuality=100 (best quality; 1 is the ")
			TEXT("SMALLEST file). GetUnappliedCVarNames() reports it."),
			static_cast<int32>(AudioQuality), *GetLossyAudioRoot().ToString());
	}

	// Persisted by the ENCLOSING apply, exactly like MasterLoudnessDb above: the
	// two audio settings deliberately share one SaveConfig rather than each
	// writing the file on every slider tick.
	GNEndApplyVerification(*this);
}

// ---------------------------------------------------------------------------
// Resolution — the function the tier exists to feed
// ---------------------------------------------------------------------------

void UGNGameUserSettings::NoteAudioTierMiss(const FString& PackagePath, const FString& Reason)
{
	if (UnresolvedAudioTierPackages.Contains(PackagePath))
	{
		return;
	}
	UnresolvedAudioTierPackages.Add(PackagePath);

	// ⛔ RV02-09 — THE OUT-OF-PASS CHANNEL, NOT THE PASS STAGING ARRAY. This
	// runs on the PLAYBACK path, outside any apply pass, and GNNoteUnapplied
	// writes an array that the next pass's GNBeginApplyVerification resets at
	// depth 0 — so the refusal was wiped before anything could publish it and
	// the header's promise that the menu reports the audio tier was false. The
	// out-of-pass list is seeded into the NEXT apply, which publishes it once.
	GNNoteOutOfPassRefusal(G_AudioTierName);
	UE_LOG(LogTemp, Warning,
		TEXT("GN audio: '%s' stays on its current asset — %s. The lossless asset is played rather than ")
		TEXT("silencing the cue. GetUnappliedCVarNames() reports it on the next settings apply."),
		*PackagePath, *Reason);
}

USoundWave* UGNGameUserSettings::ResolveAudioTierWave(USoundWave* Wave)
{
	// Null in, null out. A caller with nothing to play has nothing to re-tier,
	// and substituting a sound here would be inventing content.
	if (!Wave)
	{
		return nullptr;
	}

	// ⛔ A PROCEDURAL WAVE IS NOT A RE-TIERABLE ASSET, and this early-out exists
	// because getting it wrong is a live defect in THIS project rather than a
	// hypothetical. GNVoiceSubsystem.cpp:611 (re-measured 2026-12-07) builds the
	// 44 VoxCPM2 voice lines as
	// NewObject<USoundWaveProcedural>(GetTransientPackage()) and queues the PCM
	// it read from disk, so their package is /Engine/Transient — under neither
	// content root. Without this check every voice line would fall through to
	// the "not under either root" branch below and raise a refusal, which would
	// pin DidLastApplyTakeEffect() to false and leave a permanent "requested but
	// not applied" line in the audio menu on a build where audio is perfectly
	// fine. A refusal channel that cries wolf is worse than no refusal channel.
	//
	// And the tier genuinely does not apply: those samples are handed to the
	// mixer as PCM by the game itself, so they are bit-exact whatever the tier
	// says — in fact they are the most lossless audio in the project, which is
	// worth saying because a reader looking for the tier's effect on the voice
	// lines deserves the answer "none, and never".
	if (Wave->IsA<USoundWaveProcedural>())
	{
		return Wave;
	}

	const FString PackagePath = Wave->GetOutermost()->GetName();

	// WHICH TIER DOES THE CALLER ALREADY HOLD? Derived from the path, and NOT
	// from the asset's codec property. GetSoundAssetCompressionType()
	// (SoundWave.cpp:1531) is the only accessor for the codec and it cannot be
	// trusted at runtime: its non-editor branch reads
	// UAudioSettings::DefaultAudioCompressionType out of a function-local
	// static, once (:1541-1551), so it reports the PROJECT default rather than
	// this asset's actual type. The path is the only thing here that cannot lie
	// about it.
	EGN_AudioQuality WaveTier;
	if (IsPathUnderAudioRoot(PackagePath, GetLosslessAudioRoot().ToString()))
	{
		WaveTier = EGN_AudioQuality::Lossless;
	}
	else if (IsPathUnderAudioRoot(PackagePath, GetLossyAudioRoot().ToString()))
	{
		WaveTier = EGN_AudioQuality::Lossy;
	}
	else
	{
		// A cooked cue authored outside both roots, so the tier convention does
		// not cover it. Reporting this once is deliberate and is the useful half
		// of the case: it tells the content lane that this cue has no counterpart
		// in either tier set, which is exactly the sort of gap that is otherwise
		// invisible until a player picks Lossy and hears no change. The report
		// also names the package, so the fix is a move rather than an
		// investigation. Handing back what the caller had rather than inventing a
		// path for it is the other half.
		NoteAudioTierMiss(PackagePath, TEXT("it is not under either audio tier content root"));
		return Wave;
	}

	const EGN_AudioQuality TargetTier = GetAppliedAudioQuality();
	if (WaveTier == TargetTier)
	{
		// Already what would be played. This is the lossless default's normal
		// path — every lossless cue resolves to itself — and it returns the
		// CALLER'S OWN OBJECT rather than a redundant load of the same package,
		// so a swap on an already-correct component is a genuine no-op instead of
		// a pointer-identity change that would restart the cue.
		return Wave;
	}

	// The selected tier is not deliverable. Report it once and play what the
	// caller already has. Returning nullptr here would silence a cue outright,
	// which is a far worse failure than the wrong codec — and a far less
	// honest one, because a silent cue looks like a broken game rather than a
	// missing import.
	if (!IsAudioQualitySelectable(TargetTier))
	{
		NoteAudioTierMiss(PackagePath, TEXT("the selected audio tier is not deliverable"));
		return Wave;
	}

	// THE MEMO CHECK COMES FIRST, before any path work, and it is what keeps a
	// caller that resolves a missing cue every frame from re-attempting the load:
	// StaticLoadObject logs a warning on every failed attempt, so an unmemoed
	// resolver would bury the one message that matters under sixty identical
	// ones a second.
	if (UnresolvedAudioTierPackages.Contains(PackagePath))
	{
		return Wave;
	}

	// The counterpart is the same package name under the OTHER root. Which root
	// to swap away from is already known — the if/else above classified it — so
	// this is a straight substitution and not a second guess at the same
	// question. TargetPackage is non-empty by construction: FromRoot is one of
	// the two roots and the path is under it, so RightChop consumes at most its
	// whole length.
	const FString FromRoot = (WaveTier == EGN_AudioQuality::Lossless)
		? GetLosslessAudioRoot().ToString()
		: GetLossyAudioRoot().ToString();
	const FString ToRoot = (WaveTier == EGN_AudioQuality::Lossless)
		? GetLossyAudioRoot().ToString()
		: GetLosslessAudioRoot().ToString();
	const FString TargetPackage = ToRoot + PackagePath.RightChop(FromRoot.Len());

	// StaticLoadObject with a null Outer is the project's EXISTING lazy-load
	// idiom for content that is allowed not to exist — GNThreat.cpp:252-255
	// resolves Grandpa's four AnimSequences through it and skips a missing one
	// rather than asserting. It returns null for an absent package.
	//
	// ⚠ AND THIS IS THE WHOLE OF "APPLIES AT RUNTIME WITHOUT A FULL RELOAD".
	// USoundWave is meta LoadBehavior = "LazyOnDemand" (SoundWave.h:420), so the
	// first resolve of a tier is one load and every later one is a lookup against
	// a package the engine keeps hot. Nothing is re-imported, re-cooked or
	// reloaded, because the only thing that changes is WHICH PACKAGE is asked
	// for — which is the most a runtime setting can honestly do about a codec.
	USoundWave* Counterpart = Cast<USoundWave>(
		StaticLoadObject(USoundWave::StaticClass(), nullptr, *TargetPackage));
	if (!Counterpart)
	{
		NoteAudioTierMiss(PackagePath, FString::Printf(
			TEXT("no counterpart asset at '%s' (the lossy half of this cue has not been imported)"),
			*TargetPackage));
		return Wave;
	}

	return Counterpart;
}

// ---------------------------------------------------------------------------
// The runtime swap
// ---------------------------------------------------------------------------

bool UGNGameUserSettings::ApplyAudioQualityToComponent(UAudioComponent* Component, USoundWave* Wave)
{
	if (!Component || !Wave)
	{
		return false;
	}

	USoundWave* Target = ResolveAudioTierWave(Wave);
	if (!Target)
	{
		// Unreachable: ResolveAudioTierWave returns null only for a null input,
		// and Wave is not null. It is here so that loosening that contract later
		// cannot turn into a null reaching SetSound.
		return false;
	}

	if (Target == Wave)
	{
		// Already in the selected tier — INCLUDING the case where the tier is
		// undeliverable and the resolver deliberately handed back the caller's
		// own asset. Reporting that as a failure would be wrong twice over: the
		// component is holding the right asset, and the real problem has already
		// been reported through GetUnappliedCVarNames() with a reason in the log.
		return true;
	}

	// UAudioComponent::SetSound — Components/AudioComponent.h:489, body
	// AudioComponent.cpp:362-387. It stops the outgoing sound when the component
	// is single-instance, assigns the new one, and re-plays if it was playing.
	//
	// ⚠ ITS TWO LIMITS ARE DOCUMENTED ON THE DECLARATION AND CANNOT BE FIXED
	// FROM HERE, so they are not papered over here either: it RESTARTS the cue
	// from the beginning, because :383-386 calls Play() with no StartTime and
	// UAudioComponent has no playback-position getter in 5.8.3 to pass one; and
	// it is not a swap at all on a component with "Play Multiple Instances" set,
	// because :370-373 then skips the Stop and the outgoing instance keeps
	// playing underneath the new one. The correct call site is BEFORE Play().
	Component->SetSound(Target);
	return true;
}

