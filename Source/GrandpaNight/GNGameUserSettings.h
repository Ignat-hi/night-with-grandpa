// Night with Grandpa — user graphics settings.
// RT/PT/GI are USER-SELECTABLE at runtime (menu), covering shadows,
// reflections and global illumination — not just lighting.
//
// Every console variable written from this file was verified against the
// INSTALLED engine source tree or the INSTALLED NVIDIA plugin source, by
// locating the registration site and reading its declared type and
// EConsoleVariableFlags. NOT documentation, NOT memory, NOT a boot log.
// Most citations were taken against 5.8.3; the project now builds against 5.9,
// and the citations re-read during the 5.9 migration say so explicitly. Treat
// an unmarked 5.8.3 line number as historical until it is re-read.
// An invented cvar is a silent no-op and this project has already shipped four
// of them (r.NGX.DLSSAA.Mode, r.NGX.DLSS.Quality, r.NGX.DLSSAA.DLAAEnable,
// r.Streamline.DLSSRR.Enable — none of which exists in the DLSS plugin).
// Therefore: anything plugin-provided is probed at runtime before it is
// written, and there is always a verified-native fallback underneath it.
//
// CORRECTION 2026-09-26 (this comment previously said the DLSS plugin was not
// installed, which was false and is what produced the dead probes below):
// DLSS 4.5 IS installed at E:\GNight\Plugins\DLSS (plugin v8.8.0-SL2.14.1,
// NGX 310.9.1), it is enabled in the .uproject, and the live cvar registry
// answers to r.NGX.DLSS.* . The previous "not installed, login-gated" notes
// came from reading the boot log, which proves nothing either way — see
// Research/FOR_RESEARCHER.md F1 and REFUTED-1: `deferred - dummy variable
// created` means "not yet registered when the ini was parsed", and the value
// plus its priority are transferred when the real cvar registers.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
// The persisted difficulty selection below is typed EGNDifficulty, and the
// enum lives in GNDifficultyProfile.h. That header is a leaf (CoreMinimal,
// BlueprintFunctionLibrary, GNGameTypes), so this is not the mutual-include
// trap EGN_ReflexMode hit - nothing in it includes this file.
#include "GNDifficultyProfile.h"
// FKey is a value member of FGNInputRebind below, so this header needs the
// real type rather than a forward declaration. InputCore is a PUBLIC
// dependency of GrandpaNight (GrandpaNight.Build.cs), i.e. already on every
// translation unit that includes this file.
#include "InputCoreTypes.h"
#include "GNGameUserSettings.generated.h"

// Forward declarations for the audio tier surface. Deliberately NOT included:
// SoundWave.h and AudioComponent.h are both large Engine headers and nothing
// in this file needs their members — only UObject pointers across the
// Blueprint boundary, which is what these two lines are for. UHT resolves the
// property types from the engine's own reflection data, not from a C++ include,
// so the generated code is identical either way. The real headers are included
// by the .cpp, where the members are actually touched.
class USoundWave;
class UAudioComponent;

/** Global illumination backends. */
UENUM(BlueprintType)
enum class EGN_GIMode : uint8
{
	/** Lumen, software tracing (no RT hardware needed). */
	LumenSW			UMETA(DisplayName = "Lumen (Software)"),
	/** Lumen, hardware ray traced (RTX). */
	LumenHW			UMETA(DisplayName = "Lumen (Hardware RT)"),
	/** Full path tracing — reference image, needs beefy GPU. */
	PathTracing		UMETA(DisplayName = "Path Tracing (Reference)")
};

/** Reflection method. */
UENUM(BlueprintType)
enum class EGN_Reflections : uint8
{
	/** Standalone screen-space reflections — cheapest, no Lumen cost. */
	ScreenSpace		UMETA(DisplayName = "Screen Space"),
	/**
	 * Lumen reflections. In 5.9 the tracing backend is not selectable per
	 * feature: reflections follow the shared r.Lumen.HardwareRayTracing switch
	 * (LumenHardwareRayTracingCommon.cpp:18-31), so this row is Lumen with
	 * software tracing unless hardware is selected elsewhere (GI or RayTraced).
	 */
	Lumen			UMETA(DisplayName = "Lumen"),
	/**
	 * Lumen reflections that request the shared hardware switch. 5.9 has no
	 * reflection-only HW toggle — LumenReflectionTracing.cpp:340,:1351 read the
	 * global — so this row writes r.Lumen.HardwareRayTracing and the backend
	 * change applies to GI as well.
	 */
	RayTraced		UMETA(DisplayName = "Ray Traced (HW)")
};

/**
 * Anti-aliasing / upscaling.
 *
 * TSR is the default and the guaranteed-live path: it is UE-native, needs no
 * RT cores, and therefore works on every supported tier including the
 * no-RT floor.
 *
 * ⚠ WHAT THE DLSS ROWS ACTUALLY CONTROL IN DLSS 4.5 — read before wiring a
 * menu to them. There is no cvar that selects a DLSS *quality mode* in this
 * plugin generation. FDLSSTemporalUpscalerModularFeature::GetCustomSettings()
 * returns null for any view the game has not explicitly configured
 * (DLSSUpscalerModularFeature.cpp:265-278), and the plugin's own default is
 * `Quality = Auto`, tooltip "Use Auto to select best quality setting for a
 * given resolution" (DLSSUpscalerModularFeature.h:59). With that null, the
 * mode is chosen by matching the screen percentage against each mode's
 * supported resolution fraction (DLSSUpscaler.cpp:1284-1343, and
 * GetAutoQualityModeFromPixels at :1356-1372). So:
 *
 *   * r.NGX.DLSS.Preset selects the neural MODEL, not the mode, and applies to
 *     whichever mode the resolution happens to select
 *     (DLSSUpscaler.cpp:409-413 — a non-zero value overrides the per-mode
 *     default from UDLSSSettings for all modes).
 *   * the input resolution therefore still decides Quality vs Performance vs
 *     Ultra Performance, and that is engine-owned, not menu-owned.
 *
 * The rows below are kept (their uint8 ordinals are already persisted in
 * GameUserSettings.ini on player disks and must never be renumbered) and they
 * map onto the verified model presets. The menu must not promise a mode.
 *
 * ⛔ DECISION 2026-09-26 — THE SIX DLSS ROWS ARE ONE ROW. They were relabelled
 * to name the ROUTE ("DLSS Super Resolution") rather than a quality mode, and
 * every one of them now writes the same thing: r.NGX.DLSS.Enable=1 with
 * r.NGX.DLSS.Preset=12 (EDLSSPreset::L), i.e. "Super Resolution on, the L
 * model, quality mode chosen by the render resolution". The menu shows ONE DLSS
 * row plus the separate Ray Reconstruction toggle.
 *
 * Why not keep six rows with honest labels: four of the six resolve to the
 * SAME model (Quality, Balanced, Ultra Quality and DLAA all name preset K), so
 * honest per-row labels would be four identical strings in a dropdown — worse
 * than the lie, because it is unusable AND still wrong.
 *
 * ⛔ WHY PRESET 12 AND NOT 0 (this block used to argue the opposite, and the
 * cpp is the measured record — reverting it was shipped as a regression once
 * already). "Write 0 and let the plugin choose" was measured to LOSE to the
 * ini's 12 and produce 38 observations of Default(0) and none of Preset L(12):
 * the class cannot leave the model unspecified while the shipped
 * Config/DefaultEngine.ini:490 pins 12, because a 0 written at the class's
 * priority loses and reads back as a refusal. L is the project's target preset
 * (Config/DefaultEngine.ini:481-490) and the plugin's documented default for
 * Ultra Performance (DLSSSettings.h:43). The quality MODE is still decided by
 * the input resolution — DLSSUpscaler.cpp:1284-1343 — so pinning L does not
 * pin Quality vs Performance.
 *
 * A future wave CAN deliver the real modes: UDLSSLibrary exposes
 * GetDLSSModeInformation(Mode, Resolution, bIsSupported, OptimalScreenPercentage,
 * bIsFixed, Min, Max) and its own help text says verbatim "To select a DLSS-SR
 * quality mode, set an appropriate upscale screen percentage with
 * r.ScreenPercentage" (DLSSLibrary.h:91-92, :130-132). That needs a
 * DLSSBlueprint module dependency, which this lane is not permitted to add — see
 * the lane report, option (b).
 */
UENUM(BlueprintType)
enum class EGN_AAMode : uint8
{
	Off				UMETA(DisplayName = "Off"),
	TAA				UMETA(DisplayName = "TAA"),
	TSR				UMETA(DisplayName = "TSR"),
	DLSSQuality		UMETA(DisplayName = "DLSS Super Resolution"),
	DLSSBalanced	UMETA(DisplayName = "DLSS Super Resolution (legacy Balanced)"),
	DLSSPerformance UMETA(DisplayName = "DLSS Super Resolution (legacy Performance)"),
	DLSSUltraPerf	UMETA(DisplayName = "DLSS Super Resolution (legacy Ultra Performance)"),
	// --- appended; existing ordinals above must never be renumbered, they are
	// --- already persisted by uint8 in GameUserSettings.ini on player disks.
	DLSSUltraQuality	UMETA(DisplayName = "DLSS Super Resolution (legacy Ultra Quality)"),
	DLSSDLAA			UMETA(DisplayName = "DLSS Super Resolution (legacy DLAA)"),
	FSRQuality			UMETA(DisplayName = "FSR Quality"),
	FSRBalanced			UMETA(DisplayName = "FSR Balanced"),
	FSRPerformance		UMETA(DisplayName = "FSR Performance")
};

/** Shadow backend. */
UENUM(BlueprintType)
enum class EGN_Shadows : uint8
{
	/** Cascaded shadow maps — cheap classic, the only option without VSM. */
	CSM				UMETA(DisplayName = "Shadow Maps (CSM)"),
	/** Virtual shadow maps — Nanite-native. */
	VSM				UMETA(DisplayName = "Virtual Shadow Maps"),
	/** Hardware ray traced shadows — exact, soft. */
	RayTraced		UMETA(DisplayName = "Ray Traced Shadows (HW)")
};

/**
 * Hardware quality tier. Chosen as one unit by the player; maps onto the
 * engine's own sg.* scalability levels, which the project's
 * DefaultScalability.ini / DefaultDeviceProfiles.ini own. See the division of
 * labour note in the .cpp.
 *
 * ⛔ A TIER IS A PERFORMANCE PRESET, NOT A HARDWARE ASSERTION, and these
 * comments may therefore only describe what the tier ASKS FOR. Two claims that
 * used to live here were removed because the class cannot keep them:
 *
 *   * "no FG" / "no DLSS" on Low and Reference. Frame Generation is gated on the
 *     GPU, not on the tier — see IsFrameGenAvailable(). A player on a 50-series
 *     card may pick the Reference preset for its frame cost and still be served
 *     FG, and tying the two would remove capability the hardware really has.
 *     (Research/FOR_RESEARCHER.md F11 + its addendum: no NVIDIA primary source
 *     states an FG hardware floor at all, so "Ada and newer" must not be
 *     presented as one. The runtime query is the only authority.)
 *   * "plus full path tracing" on Ultra. r.PathTracing is ECVF_ReadOnly
 *     (PathTracing.cpp:8) so no menu and no tier can request it; Ultra's actual
 *     identity is sg level 3 plus ScalabilityQuality.ResolutionQuality = 100,
 *     which is what ApplyQualityTier() does. IsPathTracingAvailable() exists so
 *     the menu can grey the Path Tracing row instead of implying Ultra delivers
 *     it.
 */
UENUM(BlueprintType)
enum class EGN_QualityTier : uint8
{
	/** SM6 hardware with NO RT cores (GTX 1660 / RTX 2050 / GTX 1080 class).
	 *  Asks for: GI off, CSM shadows, TSR, 2 GB streaming pool. */
	Low				UMETA(DisplayName = "Low (No RTX Features)"),
	/** i5-12400F + RTX 4060 8 GB. Asks for Lumen software tracing, Nanite, VSM. */
	Medium			UMETA(DisplayName = "Medium"),
	/** R7 5700X3D + RTX 5070 8 GB. Asks for Lumen HW RT, RT reflections + shadows. */
	High			UMETA(DisplayName = "High"),
	/** 2700X Plus + RTX 5080 16 GB. sg level 3, 100 % internal resolution,
	 *  8 GB streaming pool. */
	Ultra			UMETA(DisplayName = "Ultra"),
	/** i7-12700 + RTX 3070 Ampere 8 GB — the dev box. sg level 2, Nanite +
	 *  Lumen HW RT + VSM, 4 GB pool. */
	Reference		UMETA(DisplayName = "Reference (Ampere 8 GB)")
};

/**
 * DLSS Frame Generation mode.
 *
 * WHY THIS IS AN ENUM AND NOT A CVAR: in DLSS 3, ePresetB *was* Frame
 * Generation — FG used to be a Super Resolution preset. In DLSS 4.5 it is not a
 * preset at all. The Streamline 2.14.1 header (the exact generation the
 * installed plugin ships) declares DLSSGMode as eOff / eAuto / eDynamic /
 * 2X..6X, and UStreamlineLibraryDLSSG::SetDLSSGMode is the only way to select
 * one — it writes r.Streamline.DLSSG.Enable and r.Streamline.DLSSG.FramesToGenerate
 * itself. There is no cvar for the mode, so the ini cannot express it and this
 * enum is the real control surface.
 *
 * The lettered preset ladder (A..O) belongs only to EDLSSPreset (SR) and
 * EDLSSRRPreset (RR) — see r.NGX.DLSS.Preset / r.NGX.DLSSRR.Preset.
 *
 * ⚠ Auto AND Dynamic ARE MUTUALLY EXCLUSIVE BY CONSTRUCTION, and this is the
 * single most important fact about the plugin's gate
 * (StreamlineLibraryDLSSG.cpp:121-122, verbatim):
 *
 *     case EStreamlineDLSSGMode::OnDynamic: return IsStreamlineDynamicDLSSGAvailable();
 *     case EStreamlineDLSSGMode::Auto:     return !IsStreamlineDynamicDLSSGAvailable();
 *
 * So a Dynamic-MFG GPU reports Auto as UNSUPPORTED and a non-MFG GPU reports
 * Dynamic as UNSUPPORTED, and GetSupportedDLSSGModes() can therefore never
 * contain both. GetDefaultDLSSGMode() follows from the same logic and returns
 * Auto on a non-MFG card and **Off** on an MFG card — which is why it must not
 * be used as a fallback (see ApplyFrameGenSettings()).
 */
UENUM(BlueprintType)
enum class EGN_FrameGenMode : uint8
{
	Off		UMETA(DisplayName = "Off"),
	/** DLSS-FG on, but the engine may disable it temporarily if it would cost
	 *  frame rate. The conservative "just work" choice, and the only engine-chosen
	 *  mode on hardware WITHOUT Dynamic MFG. */
	Auto	UMETA(DisplayName = "Auto"),
	/** Dynamic Multi Frame Generation (DLSS 4.5). The FG multiplier is scaled
	 *  to the display refresh rate each frame, so the presented frame rate
	 *  tracks the panel instead of a fixed multiple. The project default,
	 *  requested by the project owner. NVIDIA's product page scopes MFG to
	 *  GeForce RTX 50 / RTX PRO Blackwell, and the plugin's own profiling table
	 *  populates its 4x-cost column for the 50-series only — but that table is
	 *  INFERRED, not a stated requirement (Research/FOR_RESEARCHER.md F11
	 *  addendum), so this enum never claims a hardware floor: the runtime
	 *  per-mode query is the only authority. Falls back to Auto on hardware
	 *  without MFG, which is the one substitution that is provably safe. */
	Dynamic	UMETA(DisplayName = "Dynamic (scales to refresh rate)"),
	/** An EXPLICIT multiplier. Unlike Auto/Dynamic these are never substituted:
	 *  if the hardware cannot do the exact multiple the player asked for, the
	 *  mode resolves to Off and the request is reported through
	 *  GetUnappliedCVarNames(). Silently handing someone who pressed 4X a
	 *  different multiplier is a lie by omission. */
	X2		UMETA(DisplayName = "2X"),
	X3		UMETA(DisplayName = "3X"),
	X4		UMETA(DisplayName = "4X"),
	X5		UMETA(DisplayName = "5X"),
	X6		UMETA(DisplayName = "6X")
};

/**
 * NVIDIA Reflex mode, as the PLAYER chooses it. THREE options, not a boolean -
 * and the reason is the shipped default, not a preference: this project already
 * ships t.Streamline.Reflex.Enable=1 / Mode=1 (Config\DefaultEngine.ini:572-573
 * — re-measured 2026-12-07; this cited ":577-578"),
 * so the honest control is Off / On / Boost and a two-state toggle would hide
 * Boost from a player who can reach it.
 *
 * Ordinals 0/1/2, which are sl::ReflexMode verbatim (StreamlineCore/.../ThirdParty/
 * Streamline/include/sl_reflex.h:32-34) and are ALSO the cvar's own range
 * (t.Streamline.Reflex.Mode help text, StreamlineReflex.cpp:76-79).
 *
 * ⛔ DELIBERATELY NOT NVIDIA's EStreamlineReflexMode. That enum's Boost is 3,
 * not 2 (StreamlineLibraryReflex.h:36), because it is the FLAG bitmask rather
 * than the mode ordinal - the plugin's own static_asserts say so at
 * StreamlineLibraryReflex.cpp:41-43. Reusing it would put a 3 into a player's
 * GameUserSettings.ini as an option value, where it means something the cvar
 * does not. UGNGameUserSettings::ApplyReflexSettings owns the translation, the
 * same way ToStreamlineMode() owns it for frame generation.
 *
 * ⛔ IT WAS BRIEFLY DECLARED IN GNMenuSystem.h, next to FGNSettingsRow, and that
 * CANNOT COMPILE. The menu layer reaches this enum through GNMenuSystem.h's own
 * existing include of this header (:107), so declaring it here costs that side
 * nothing - but UGNGameUserSettings needs the enum back for the UPROPERTY(Config)
 * that persists the player's choice, and it cannot include GNMenuSystem.h
 * without making the two mutually dependent. UHT resolves a property's enum type
 * to the header that declares it, so merely NAMING the type creates the edge and
 * UHT refuses the pair ("Circular dependency detected"). Hence the six siblings
 * above, and hence this one beside them. Declared ONCE - a second UENUM of this
 * name would be a UHT error, not a merge conflict. See the block comment left at
 * the old location in GNMenuSystem.h.
 */
UENUM(BlueprintType)
enum class EGN_ReflexMode : uint8
{
	Off		UMETA(DisplayName = "Off"),
	/** t.Streamline.Reflex.Mode = 1. This project's shipped default. */
	On		UMETA(DisplayName = "On"),
	/** t.Streamline.Reflex.Mode = 2. A frame-pacing crutch; costs power, and
	 *  can add latency on an already-healthy frame time. */
	Boost	UMETA(DisplayName = "Boost")
};

/**
 * Audio source codec tier.
 *
 * ⛔ THIS IS AN IMPORT-TIME PROPERTY. A CODEC CANNOT BE SWITCHED AT RUNTIME,
 * and the class that owns this enum is the one place in the project allowed to
 * say so, so read this before wiring a menu row to it. The owner's requirement
 * is verbatim: "we have to have lossless sources & lossless quality in engine +
 * lossy quality level selectable". The first half already ships
 * (Config/DefaultEngine.ini:707 DefaultAudioCompressionType=PCM — re-measured
 * 2026-12-07; the ":632" this cited is the commentary now). The second
 * half cannot be a cvar, and the five reasons are evidence, not opinion:
 *
 *  1. USoundWave::CompressionQuality is never READ at runtime. Its only
 *     consumer is the cook: AudioDerivedData.cpp:1678 copies it into the build
 *     inputs, :1916 and :2168 turn it into QualityInfo.Quality via
 *     CalculateModifiedCompressionQuality (clamped to 1..100, :1717-1720), and
 *     :210 folds it into the DDC key so a changed value invalidates the cached
 *     compressed audio. That is import/cook machinery.
 *  2. The only code that ever WRITES the field after load is
 *     USoundWave::PostEditChangeProperty (SoundWave.cpp:3391-3402), and that
 *     override is declared inside #if WITH_EDITOR (SoundWave.h:1155-1156). In a
 *     cooked build the function does not exist at all.
 *  3. ⛔ THE DECISIVE ONE. The engine's only public codec setter is
 *     USoundWave::SetSoundAssetCompressionType, and its ENTIRE BODY sits inside
 *     #if WITH_EDITOR — SoundWave.cpp:1565-1592, the #if at :1567 and the #endif
 *     at :1591. In a shipped build it compiles to an empty function. There is no
 *     runtime codec switch: not a hidden one, and not an expensive one.
 *  4. MUTATING THE PROJECT DEFAULT WOULD NOT HELP EITHER.
 *     USoundWave::GetSoundAssetCompressionType's non-editor branch caches
 *     UAudioSettings::DefaultAudioCompressionType in a function-local static,
 *     once (SoundWave.cpp:1541-1551), so the value is frozen at the first query
 *     and later writes are never consulted.
 *  5. There is no cvar to fall back on. No cvar matching Audio.*ompress exists
 *     anywhere in Engine/Source/Runtime, and the literal string
 *     "AudioCompressionQuality" has ZERO hits in Engine/Source — which is what
 *     Config/DefaultEngine.ini:677-694 already recorded (the earlier ":619"
 *     pointed into that paragraph but not at the sentence). The one other quality knob,
 *     CompressionQualityModifier (AudioCompressionSettingsUtils.cpp:156-159),
 *     is read out of a PLATFORM ini and multiplied into that same cook-time
 *     value.
 *
 * ⛔ AND THE 1..100 SCALE IS INVERTED IN THE PROJECT'S OWN CONFIG COMMENT, so
 * never author an import script from it. SoundWave.h:427 reads verbatim:
 * "1..100 with 1 being best compression and 100 being best quality" — 1 is the
 * SMALLEST file, 100 is the BEST quality. Config/DefaultEngine.ini:686-688 says
 * "1 = BEST QUALITY", which is backwards; the Vorbis encoder corroborates the
 * header, because AudioFormatOgg.cpp:79-84 passes
 * QualityInfo.Quality * 0.85 / 100 straight into vorbis_encode_init_vbr, so a
 * higher CompressionQuality is more bits and better audio. (That Config file is
 * not this lane's to edit; the inversion is reported to the Config lane.)
 *
 * The engine also states in three separate places that the field is MEANINGLESS
 * for the two lossless-ish codecs:
 *   * the same header sentence — "ADPCM and PCM sound asset compression types
 *     ignore this parameter" (SoundWave.h:427);
 *   * the EditCondition on :428, which greys the field out for PCM and ADPCM;
 *   * USoundWave::GetCompressionQuality (SoundWave.cpp:4209-4218) hard-returns
 *     100 for PCM and never reads the member.
 * So "Lossless" is not "CompressionQuality=1" — it is the CODEC that is lossless.
 *
 * ⛔ THEREFORE A SELECTABLE TIER MEANS TWO IMPORTED ASSET SETS AND A RUNTIME
 * SWAP, which is what this class implements: ResolveAudioTierWave() maps a cue
 * onto the asset of the selected tier, ApplyAudioQualityToComponent() puts it
 * on a live audio component, and a tier whose assets are not on disk degrades
 * to the lossless asset and is REPORTED through GetUnappliedCVarNames() instead
 * of being silently ignored. A slider that cannot do anything is worse than no
 * slider, because it looks like the feature exists.
 *
 * ⛔ ORDINALS ARE DATA. This enum is persisted by uint8 in GameUserSettings.ini
 * on player disks from the moment it ships, so rows may be APPENDED to and
 * never renumbered — the same rule EGN_AAMode carries for its twelve rows.
 */
UENUM(BlueprintType)
enum class EGN_AudioQuality : uint8
{
	/**
	 * Uncompressed PCM. Bit-exact, and what the project already ships
	 * (DefaultEngine.ini:707) and what the 44 VoxCPM2 voice lines already are on
	 * disk — RIFF fmt tag 1, 48 kHz, 16-bit, mono, per DefaultEngine.ini:673-674
	 * and GNVoiceSubsystem.cpp:25. The default, per the project owner.
	 *
	 * ⛔ "XTTS" was the old name for these lines and is false provenance: the
	 * project record is VoxCPM2 (AGENTS.md §4, known-false-claims.md §33).
	 */
	Lossless	UMETA(DisplayName = "Lossless (PCM)"),
	/**
	 * Vorbis / OGG: smaller download, real decode cost, audibly lossy.
	 *
	 * NOT AVAILABLE until a lossy asset set is imported under the lossy content
	 * root (GetLossyAudioRoot()). IsAudioQualitySelectable() greys the row while
	 * that set is absent, so the menu can never offer a tier that resolves to
	 * nothing. This is a genuine codec and not a resample: the engine ships the
	 * OGG importer at Developer/AudioFormatOgg.
	 */
	Lossy		UMETA(DisplayName = "Lossy (Vorbis / OGG)")
};

/**
 * How far a nits calibration has actually got.
 *
 * ⛔ THIS IS THE SETTINGS CLASS'S HALF OF THE SCREEN, NOT THE SCREEN.
 * UGNNitCalibrationWidget already owns the page walkthrough and the measurement
 * (GNNitCalibration.h:489 EGNCalibStep, and its HDR steps are documented as going
 * through SetPaperWhiteNits / SetPeakNits, GNNitCalibration.h:516-521). Two enums
 * rather than one because they answer different questions: EGNCalibStep is "which
 * page is on screen" and turns on a button press; this one is "how far the STORED
 * VALUES have got", and only turns when a value is actually recorded. That is what
 * makes it bindable from a game-side flow, a test, or a headless commandlet —
 * none of which has a UMG widget — and it is why the widget's own enum was not
 * reused: reusing it would make "the screen is showing step 3" and "203 nits are
 * stored" the same fact, and they are not.
 *
 * ⛔ ORDINALS ARE DATA HERE TOO, even though this enum is not persisted: a UMG
 * widget can cache the last value it saw, and the same rule every other enum in
 * this file carries is cheaper to keep than to discover the breach. Append only.
 *
 * THE ORDER IS THE ORDER THE VALUES MEAN SOMETHING, and it is not arbitrary:
 * paper white comes first because it is the only one of the three with an
 * engine-defined reference to calibrate against — BT.2408 HDR Reference White,
 * 203 cd/m², which is also r.HDR.PaperWhite's own default
 * (RenderCore.cpp:417-422). The peak comes second because a peak cannot be judged
 * against a reference at all, only against what the player's panel actually does,
 * so it is by definition the player's measurement. The trim is last because it
 * only exists once the first two agree on something.
 */
UENUM(BlueprintType)
enum class EGN_HDRCalibStep : uint8
{
	/** No calibration in progress. The class's value at boot and after a revert. */
	Idle		UMETA(DisplayName = "Idle"),
	/** Scene reference white. The value the engine defines; the player confirms it. */
	PaperWhite	UMETA(DisplayName = "1/3 - Paper White"),
	/** The panel's own peak, as measured or typed by the player. */
	MeasuredPeak UMETA(DisplayName = "2/3 - Measured Peak"),
	/** Nudge both against what the player sees, after the numbers are known. */
	Trim		UMETA(DisplayName = "3/3 - Trim"),
	/** Every step recorded. Commit persists; there is nothing further to decide. */
	Done		UMETA(DisplayName = "Done")
};

/**
 * Subtitle size, the one accessibility setting this project can honestly offer.
 *
 * ⛔ WHY IT IS A DISCRETE ENUM AND NOT A SCALAR ROW (EGNScalarKind). A
 * continuous scale was the obvious shape and it is blocked by a contract that
 * already exists OUTSIDE this lane: NightWithGrandpa.Audio.VolumeRowsAreOnThe
 * SettingsPage (Tests/GNAudioVolumeTests.cpp) pins GetScalarSettingRows() to
 * exactly five rows with MusicVolume at index 3 and MasterVolume at index 4.
 * Appending a sixth scalar would turn that test red for a reason that has
 * nothing to do with audio, and editing that file is another lane's ownership.
 * A discrete row costs nothing real: four steps cover the useful range, they
 * are individually nameable in both languages, and the value is a stable
 * ordinal that serialises as a plain uint8 in GameUserSettings.ini.
 *
 * ⛔ ORDINALS ARE DATA. Like every persisted enum in this file, members may be
 * APPENDED and must never be renumbered: the ordinal is already written into
 * GameUserSettings.ini on any machine that has run the build.
 *
 * The DEFAULT IS Normal, and a config that predates this setting (no key at
 * all) resolves to it: the shipped 28 px subtitle, 1.0x. It is NOT ordinal 0 -
 * Small is 0 - so the identity case is `Normal`, and every correction to this
 * paragraph that claimed "Normal is 0" was wrong twice (the enum lists Small
 * first and the multiplier table is keyed by the member, not by the number).
 */
UENUM(BlueprintType)
enum class EGN_SubtitleScale : uint8
{
	/** 0.85x - for a viewer who wants the line out of the way. */
	Small		UMETA(DisplayName = "Small (85%)"),
	/** 1.0x - the shipped 28 px line, and the property's default value. Ordinal 1
	 *  (Small is 0), which is what the menu row's selected index records. */
	Normal		UMETA(DisplayName = "Normal (100%)"),
	/** 1.2x. */
	Large		UMETA(DisplayName = "Large (120%)"),
	/** 1.45x - the largest step that still fits a 88 %-wide band on 720p. */
	ExtraLarge	UMETA(DisplayName = "Extra Large (145%)")
};

/**
 * One persisted verb-to-key remap, as GameUserSettings.ini stores it.
 *
 * ⛔ THIS IS THE PERSISTENCE, NOT THE BINDING. The live binding is a
 * FEnhancedActionKeyMapping inside AGNCharacter's runtime mapping context, and
 * nothing here touches it: UGNMenuSystem::ApplyRebindsToMappingContext is the
 * single writer, and it runs at world initialisation and after every capture.
 * The split matters because the character's mapping context is a runtime
 * subobject - it does not exist when this file is read from disk - so the two
 * cannot be the same record.
 *
 * ActionName is the UInputAction's own subobject name ("GNIA_Flashlight"),
 * which is the identity AGNCharacter::ControlLegend() already uses and which
 * the binding test pairs rows against. A pointer would serialise as a path
 * into a transient object and would not survive a launch.
 *
 * Key is an FKey and serialises as (KeyName="G"); FKey is a reflected USTRUCT
 * for exactly this reason. An empty ActionName is the invalid entry and is
 * skipped by every reader.
 */
USTRUCT(BlueprintType)
struct FGNInputRebind
{
	GENERATED_BODY()

	/** The UInputAction subobject name, e.g. "GNIA_Flashlight". */
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Input")
	FName ActionName;

	/** The key that replaces the authored default for that action. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category = "Input")
	FKey Key;

	bool IsValid() const { return !ActionName.IsNone() && Key.IsValid(); }
};

/**
 * Persists graphics preferences (GameUserSettings.ini) and applies them
 * through console variables at runtime — no editor settings touched.
 *
 * Apply path: the engine calls ApplyNonResolutionSettings() whenever settings
 * are applied, so settings are live without any game-side caller. The menu
 * may also call ApplyGraphicsSettings() directly after changing a value.
 */
UCLASS()
class GRANDPANIGHT_API UGNGameUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	static UGNGameUserSettings* GetGNSettings();

	// --- GI ---
	//
	// ⚠ THE SETTERS RECORD WHICH OF THE TWO LUMEN ROWS WAS CHOSEN LAST.
	// UE 5.9 has ONE shared tracing backend for Lumen GI and reflections
	// (r.Lumen.HardwareRayTracing), so "software GI + hardware reflections" is
	// not representable. When the two rows disagree, the row the player touched
	// most recently wins and the other field is reconciled — see the block on
	// bGILumenBackendChosen for the exact rule. The flag is transient: at boot
	// nobody touched either row, and the documented hardware precedence holds.
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetGIMode(EGN_GIMode Mode) { GIMode = Mode; bGILumenBackendChosen = true; }
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_GIMode GetGIMode() const { return GIMode; }

	// --- Reflections ---
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetReflectionsMode(EGN_Reflections Mode) { ReflectionsMode = Mode; bGILumenBackendChosen = false; }
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_Reflections GetReflectionsMode() const { return ReflectionsMode; }

	// --- Shadows ---
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetShadowsMode(EGN_Shadows Mode) { ShadowsMode = Mode; }
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_Shadows GetShadowsMode() const { return ShadowsMode; }

	// --- AA / Upscaling ---
	//
	// ⚠ NOT A PLAIN FIELD WRITE ANY MORE. The AA row owns r.NGX.DLSS.Enable, so
	// choosing a row is what transfers the DLSS surface from the project config
	// to the player — see bGNDLSSSurfaceOwned. A one-line setter cannot do that
	// and must not be inlined back to one.
	//
	// D10 (RR invariant), direction 1 of 2: selecting a NON-DLSS row forces
	// bRayReconstruction off in the same act, because RR cannot run without DLSS
	// upscaling. Direction 2 lives on SetRayReconstruction. Both directions are
	// logged, so the row can never read "On" while
	// r.NGX.DLSS.DenoiserMode=0 without a line saying who turned it off.
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetAAMode(EGN_AAMode Mode);
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_AAMode GetAAMode() const;

	/** True only when the player owns the DLSS surface AND that ownership is
	 *  backed by a player action under the current provenance schema. A persisted
	 *  flag written by the pre-fix boot — or by nothing at all — reads false.
	 *  See bGNDLSSSurfaceOwned and GNDLSSOwnershipSchema. */
	bool IsDLSSSurfaceOwnedByPlayer() const;

	// --- DLSS Ray Reconstruction (denoiser) -----------------------------------
	// The cvar is r.NGX.DLSS.DenoiserMode, registered at
	// Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:135 (int32, 0 = SR /
	//  1 = RR, ECVF_RenderThreadSafe). The name this used to write,
	// r.Streamline.DLSSRR.Enable, does not exist anywhere in the installed
	// DLSS or Streamline source — it is one of the project's dead cvars.
	//
	// Like SetAAMode, this takes ownership of the DLSS surface: the denoiser
	// mode is only meaningful while DLSS is live, so deciding it is deciding
	// DLSS state.
	//
	// D10, direction 2: turning RR ON while the AA row is not DLSS selects the
	// representative DLSS row in the same act. Turning it on where DLSS cannot
	// run at all is refused and recorded, never latched into a state the apply
	// would then have to contradict.
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetRayReconstruction(bool bEnabled);
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsRayReconstructionEnabled() const;

	// --- Nanite ---
	//
	// The Nanite GEOMETRY switch, and only that. This is deliberately NOT the
	// "Hardware Ray Tracing (composite)" row and NOT EGN_GIMode: those own
	// ray-traced GI, and conflating them is what made the composite row a lie.
	//
	// Unlike every other graphics row in this class, Nanite is ON by default
	// and that is not a preference - it is what the project already ships.
	// Measured in the installed 5.8.3 tree:
	//   * r.Nanite is registered at StaticMeshSceneProxy.cpp:109-118 as
	//     TAutoConsoleVariable<int32>(TEXT("r.Nanite"), 1, ...,
	//     ECVF_Scalability | ECVF_RenderThreadSafe) - writable, default 1,
	//     and carrying an OnChanged delegate that builds a
	//     FGlobalComponentRecreateRenderStateContext, so it applies at once.
	//   * Config/DefaultEngine.ini:239 sets r.Nanite.ProjectEnabled=True
	//     (re-measured 2026-12-07; this cited ":243", which is a comment line).
	// So defaulting this property to false would make the first Apply silently
	// switch off something the player never touched.
	//
	// The Off state is MEANINGFUL, which is what makes the toggle honest rather
	// than decorative: Config/DefaultEngine.ini:16 sets
	// bGenerateNaniteFallbackMeshes=True, so every Nanite mesh in this project
	// has a fallback mesh to become. Off does not mean the geometry vanishes.
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsNaniteEnabled() const { return bNaniteEnabled; }

	/** Records the choice and hands the r.Nanite SURFACE to the player, so the
	 *  write in ApplyGraphicsSettings() outranks DefaultScalability.ini.
	 *  The cvar itself is written by ApplyGraphicsSettings, exactly as every
	 *  other setting here - not inlined here - because a GameSetting-priority
	 *  write loses to [SystemSettings] and to a device profile. */
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetNaniteEnabled(bool bEnabled);

	/** Can THIS BUILD render Nanite at all? False on a platform with no Nanite
	 *  support, which greys the row rather than offering a switch that does
	 *  nothing.
	 *
	 *  ⛔ THE RHI GATE IS LOAD-BEARING, NOT DEFENSIVE PADDING. Both
	 *  FDataDrivenShaderPlatformInfo::GetSupportsNanite and
	 *  GetSupportsPathTracing open with check(IsValid(Platform)), and
	 *  GMaxRHIShaderPlatform is SP_NumPlatforms before the RHI starts - so an
	 *  ungated probe reads past the end of the table and CRASHES. This is not
	 *  hypothetical: DescribeSetting() runs during widget construction, so
	 *  every -nullrhi run and every dedicated server would take this path
	 *  before the first frame. IsValid() is the engine's own guard for exactly
	 *  this, and GIsRHIInitialized is checked first so the answer is a false
	 *  rather than an assert when there is no renderer at all. */
	static bool IsNaniteHardwareAvailable();

	// --- Hardware quality tier ---
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void SetQualityTier(EGN_QualityTier Tier) { QualityTier = Tier; }
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_QualityTier GetQualityTier() const { return QualityTier; }

	/** Apply the tier's sg.* level, RT feature set and texture pool, then
	 *  re-apply the user's own GI/reflection/shadow/AA choices on top. */
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void ApplyQualityTier();

	// --- Runtime capability probes (drive menu enable/grey-out) ---

	/** True if the DLSS plugin registered its cvars (r.NGX.DLSS.Enable,
	 *  r.NGX.DLSS.Preset and r.NGX.DLSS.DenoiserMode). Fails OPEN to false:
	 *  a missing cvar means the feature is not there, never a crash and never
	 *  a false positive. */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsDLSSAvailable() const;

	/** True if an FSR upscaler plugin registered its cvar. False on this build. */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsFSRAvailable() const;

	/** True if the selected AA mode can actually be honoured right now. When
	 *  false the frame is running TSR and the menu should say so. */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsSelectedAAModeAvailable() const;

	/**
	 * True if a given row is one the player may be offered at all. This is the
	 * per-row gate a menu greys with, and it is the ONLY place that decides
	 * whether a row is a DLSS row or an FSR row — the writer, the row list and
	 * this predicate all read the same two helpers, so the menu cannot drift
	 * from what the class actually does.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsAAModeSelectable(EGN_AAMode Mode) const;

	/**
	 * The AA rows a menu should actually offer, already filtered by
	 * availability and de-duplicated by delivered behaviour.
	 *
	 * This exists because EGN_AAMode keeps twelve rows for ordinal-compatibility
	 * with configs already on player disks, while only a handful of them are
	 * distinct things the class can do: the six DLSS rows all now write the same
	 * cvar pair and are represented here by ONE row (EGN_AAMode::DLSSQuality,
	 * the first DLSS ordinal), and the FSR rows collapse to one row the same way
	 * once the plugin question is settled. Without this a menu either shows six
	 * identical DLSS entries or has to re-derive the collapse itself and get it
	 * wrong on the next build.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	TArray<EGN_AAMode> GetSelectableAAModes() const;

	/**
	 * The row in GetSelectableAAModes()' list that delivers `Mode`'s behaviour.
	 *
	 * The list is de-duplicated by DELIVERED BEHAVIOUR, so five of the six DLSS
	 * rows and two of the three FSR rows are aliases of a representative that is
	 * the only one in the list. A config can still legitimately store an alias —
	 * the ordinals were kept for exactly that — and a menu that looks only for
	 * the raw ordinal finds nothing, cannot name the mode, and renders its own
	 * "not set" placeholder while that mode is running.
	 *
	 * ⛔ This is here, and not in the menu, because the collapse rule lives here:
	 * GNMenuSystem.cpp re-deriving which rows are one behaviour is the drift the
	 * comment above exists to prevent. Measured defect it closes: a config with
	 * `AAMode=DLSSUltraPerf` (`Saved\Config\WindowsEditor\GameUserSettings.ini:42`)
	 * rendered the Anti-Aliasing value as "not set" (`Saved\shots\gn_settings_full.png`,
	 * audit P1-7) while DLSS Super Resolution was the mode in force.
	 *
	 * Returns `Mode` unchanged for a native row (Off / TAA / TSR) and for a value
	 * that matches nothing, so "not set" survives as the honest answer for a
	 * garbage ordinal.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	EGN_AAMode GetRepresentativeAAMode(EGN_AAMode Mode) const;

	/**
	 * True when the currently selected row's UPSCALING QUALITY is decided by the
	 * render resolution rather than by this class, so the menu should show its
	 * own explanatory line for it. No copy is supplied here on purpose: every
	 * menu string in this project is still [DRAFT] and unapproved
	 * (UI_SPEC.md §2), so writing English prose into the C++ lane would be
	 * inventing copy that the UI lane owns.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsAAModeResolutionDriven() const;

	/** True if hardware ray tracing is usable on this GPU at the current
	 *  settings. Gates the DLSS Ray Reconstruction row. */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsRayReconstructionAvailable() const;

	/**
	 * True only if EGN_GIMode::PathTracing can actually be delivered.
	 *
	 * The menu can never TURN IT ON. r.PathTracing is registered
	 * ECVF_RenderThreadSafe | ECVF_ReadOnly
	 * (Runtime/Renderer/Private/PathTracing.cpp:8), and IConsoleManager's
	 * ProcessUserConsoleInput refuses a read-only cvar outright
	 * (Core/Private/HAL/ConsoleManager.cpp:3221-3224, "Error: %s is read
	 * only!"). The boot log carries four of those errors, one per apply,
	 * including this one. It can only already BE on, if a boot-time source
	 * asked for it — Config/DefaultEngine.ini [SystemSettings]
	 * r.PathTracing=1, which the project currently sets to False at
	 * DefaultEngine.ini:236 and again at :403 (re-measured 2026-12-07; this
	 * cited ":340") — because the ini path goes through
	 * IConsoleVariable::Set directly (ConfigUtilities.cpp:365) and does not
	 * consult the read-only flag. That is the whole difference between config
	 * and menu: config can set it, the menu cannot.
	 *
	 * So this returns false on the shipped configuration, and the menu must
	 * grey the Path Tracing row rather than offer a switch that does nothing.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool IsPathTracingAvailable() const;

	// --- DLSS Frame Generation -------------------------------------------
	// There is no cvar for the FG mode: UStreamlineLibraryDLSSG::SetDLSSGMode
	// is the only control, and it writes the cvars itself. So the mode has to
	// be applied from code, which is why this lives on the settings class
	// rather than in DefaultEngine.ini.
	//
	// ⚠ LOAD ORDER. The StreamlineDLSSGBlueprint module is LoadingPhase
	// PostEngineInit (StreamlineDLSSG.uplugin:20), so the feature query is only
	// meaningful after engine init. Every FG entry point below therefore defers
	// to the plugin's own query rather than caching a capability answer taken
	// before the module existed, and ApplyFrameGenSettings() must be reached from
	// the normal settings apply, which runs after init. It is also a game-thread
	// API: SetDLSSGMode does check(IsInGameThread()) in every non-shipping build
	// (StreamlineLibraryDLSSG.cpp:293).

	/** True when the current GPU can run DLSS Frame Generation at all, asked of
	 *  the plugin (slIsFeatureSupported behind IsDLSSGSupported) rather than
	 *  inferred from a device name. False on this dev box: the boot log records
	 *  SLisFeatureSupported(kFeatureDLSS_G) -> (6, eErrorNoSupportedAdapterFound)
	 *  and "Disabling DLSS-G since it is not supported on current hardware".
	 *  Grey the row on false.
	 *
	 *  ⛔ This deliberately states NO hardware floor. Research/FOR_RESEARCHER.md
	 *  F11 and its addendum record that no NVIDIA primary source — including
	 *  ProgrammingGuideDLSS_G.md, the guide shipped inside this very plugin —
	 *  names a GPU/architecture requirement for DLSS-FG, and that "Ada and
	 *  newer" is SECONDARY blog consensus. The runtime query is the authority;
	 *  a comment that named a chipset would be an unsourced claim. */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	bool IsFrameGenAvailable() const;

	/** True when the GPU supports Dynamic Multi Frame Generation specifically,
	 *  i.e. whether the Dynamic entry of the mode enum can actually be honoured.
	 *  The project default is Dynamic, so this is the check that decides
	 *  whether the default survives or falls back to Auto. */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	bool IsDynamicFrameGenSupported() const;

	/**
	 * The modes the current GPU actually reports, for populating a dropdown.
	 * Never hand the player a mode the hardware will refuse.
	 *
	 * Guaranteed to contain EGN_FrameGenMode::Off and to be non-empty, because
	 * the plugin's own list is empty on a build where Streamline is compiled out
	 * (WITH_STREAMLINE=0, i.e. anything that is not Windows x64 — see
	 * StreamlineDLSSGBlueprint.build.cs:18-21 and the macro at
	 * StreamlineLibraryDLSSG.cpp:41, which returns the still-empty local array
	 * before the enumeration loop ever runs). An empty dropdown with no Off row
	 * is unusable, so the floor is enforced here.
	 *
	 * The authoritative "is this feature usable at all" signal remains
	 * IsFrameGenAvailable() — this list tells you which modes, not whether FG
	 * exists. On a Dynamic-MFG GPU the list will not contain Auto, and on any
	 * other FG GPU it will not contain Dynamic; that is the plugin's design
	 * (StreamlineLibraryDLSSG.cpp:121-122), not a gap here.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	TArray<EGN_FrameGenMode> GetSupportedFrameGenModes() const;

	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	EGN_FrameGenMode GetFrameGenMode() const;

	/** Stores the requested mode. Like every other Set* on this class it is a
	 *  pure field write — it does NOT apply. Frame generation is carried by the
	 *  normal settings apply, exactly like GI, shadows and AA, so a menu that
	 *  changes FG and then calls ApplyGraphicsSettings() sees one consistent
	 *  apply instead of a half-applied one. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|NVIDIA")
	void SetFrameGenMode(EGN_FrameGenMode NewMode);

	/**
	 * Applies the frame generation mode, from the settings apply path.
	 *
	 * THE POLICY, because "downgrade" was ambiguous and the ambiguity is a lie:
	 *
	 *  * An EXPLICIT multiplier (X2..X6) is never substituted. If the hardware
	 *    cannot do the exact multiple, the mode resolves to Off and the refusal
	 *    is reported through GetUnappliedCVarNames() — the same channel the menu
	 *    already reads for "requested but not applied" (UI_SPEC.md §6.9). A
	 *    player who pressed 4X must never silently receive something else.
	 *  * Auto and Dynamic are the engine-chosen modes and ARE substituted for
	 *    each other, because the plugin defines them as exact complements
	 *    (StreamlineLibraryDLSSG.cpp:121-122): if Dynamic is unsupported then
	 *    Auto is supported, and vice versa. That is a proof, not a hope.
	 *  * GetDefaultDLSSGMode() is deliberately NOT used. It returns Auto on a
	 *    non-MFG card and Off on an MFG card (StreamlineLibraryDLSSG.cpp:342-351),
	 *    so as a last resort it switches FG OFF on exactly the hardware that has
	 *    the most of it.
	 */
	void ApplyFrameGenSettings();

	/**
	 * The mode in force, read live from the plugin rather than cached.
	 *
	 * ⚠ WHAT THIS IS NOT: it is not a hardware measurement. The plugin's
	 * GetDLSSGMode() decodes the two cvars SetDLSSGMode() just wrote
	 * (StreamlineLibraryDLSSG.cpp:320-335), so immediately after an apply it
	 * necessarily equals what was requested. A previous revision cached the
	 * result in a member and described it as a read-back that "differs from the
	 * requested mode whenever the hardware could not honour it" — it cannot,
	 * and as a member it also went stale across a restart, claiming Off before
	 * anything had been applied. Querying live removes both problems. The
	 * guarantee this class actually makes about FG is the one that is real:
	 * the request is validated against the plugin's per-mode support query
	 * BEFORE it is written, and any substitution is reported through
	 * GetUnappliedCVarNames().
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	EGN_FrameGenMode GetAppliedFrameGenMode() const;

	// --- NVIDIA Reflex ----------------------------------------------------
	// Reflex is the third Streamline surface this class owns, and it is here for
	// the same reason DLSS-FG is: there is no cvar whose value IS the mode.
	// UStreamlineLibraryReflex::SetReflexMode is the only writer, it translates
	// the Boost ordinal (3, StreamlineLibraryReflex.h:36) into the cvar's own
	// range (0..2, StreamlineReflex.cpp:76-79), and it writes at
	// ECVF_SetByCommandline (StreamlineReflex.cpp:199, :259, :263, :267).
	//
	// ⛔ SetGNCVarInt IS THE WRONG TOOL HERE, and it fails in a way that looks
	// like a flaky control rather than a refused write. It sets at
	// ECVF_SetByGameSetting (0x03); once the library has held these cvars at
	// 0x07, CanChange refuses every 0x03 write. So a raw-cvar implementation
	// works on the FIRST toggle and silently fails on every one after it, while
	// SetFrameGenMode-style callers keep reporting success.
	//
	// ⚠ LOAD ORDER, same caveat as the FG block above: StreamlineReflexBlueprint
	// is LoadingPhase PostEngineInit, so IsReflexAvailable() is only meaningful
	// after engine init, and ApplyReflexSettings() must be reached from the
	// normal settings apply. IsReflexSupported() returns false rather than
	// crashing when WITH_STREAMLINE is 0 (StreamlineLibraryReflex.cpp:110), so
	// every entry point below is safe on any platform.
	//
	// ⛔ EGN_ReflexMode IS DECLARED IN THIS HEADER, which breaks the pattern the
	// Reflex lane originally chose (it was placed in GNMenuSystem.h so the menu
	// layer could see it). It is here because UGNGameUserSettings needs it for
	// the UPROPERTY below, and it cannot include GNMenuSystem.h: that header
	// includes THIS one at :107, and UHT refuses the pair outright. The menu side
	// loses nothing, because GNMenuSystem.h already includes this header. The
	// block comment at the old location in GNMenuSystem.h records the reasoning.

	/** True when the current GPU can run Reflex at all, asked of the plugin
	 *  (IsStreamlineFeatureSupported behind IsReflexSupported) rather than
	 *  inferred from a device name — the rule IsFrameGenAvailable() states.
	 *  Grey the row on false. True on this dev box: the boot log records
	 *  SLisFeatureSupported(kFeatureReflex) -> (0, eOk) and
	 *  FStreamlineLatencyBase::IsStreamlineReflexSupported lowLatencyAvailable=1.
	 *
	 *  ⛔ This deliberately states NO hardware floor, for the same reason the FG
	 *  block does: the runtime query is the only authority, and a comment that
	 *  named a chipset would be an unsourced claim. */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	bool IsReflexAvailable() const;

	/** The modes the current GPU actually reports, for populating a dropdown.
	 *  Never hand the player a mode the hardware will refuse.
	 *
	 *  Guaranteed to contain EGN_ReflexMode::Off and to be non-empty, because the
	 *  plugin's own list is empty on a build where Streamline is compiled out
	 *  (WITH_STREAMLINE=0). An empty dropdown with no Off row is a control the
	 *  player cannot leave, so the floor is enforced here — the same repair, for
	 *  the same reason, that GetSupportedFrameGenModes() applies.
	 *
	 *  On this box it is {Off, On, Boost}: IsReflexModeSupported returns true
	 *  unconditionally for anything that is not Off once the feature query
	 *  passes (StreamlineLibraryReflex.cpp:105-115, whose own comment reads
	 *  "TODO, right now Enabled and Boost"). ⛔ That is the plugin's COARSE gate,
	 *  not proof that Boost engages at runtime — NVIDIA does not distinguish the
	 *  two. Whether Boost visibly lowers latency here is UNVERIFIED.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	TArray<EGN_ReflexMode> GetSupportedReflexModes() const;

	/** The REQUESTED mode: what the player picked, which is what the row shows.
	 *  Not what is in force — that is GetAppliedReflexMode(), and on DLSS-G
	 *  hardware the two genuinely differ. */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	EGN_ReflexMode GetReflexMode() const;

	/** Stores the requested mode. Like every other Set* on this class it is a
	 *  pure field write — it does NOT apply. Reflex is carried by the normal
	 *  settings apply, exactly like FG, GI, shadows and AA, so a menu that
	 *  changes Reflex and then calls ApplyGraphicsSettings() sees one consistent
	 *  apply instead of a half-applied one. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|NVIDIA")
	void SetReflexMode(EGN_ReflexMode NewMode);

	/** The mode IN FORCE, read live through the plugin rather than cached.
	 *
	 *  ⚠ WHAT MAKES THIS DIFFERENT FROM GetAppliedFrameGenMode(), which cannot
	 *  differ from the request by construction: the plugin's own read path is
	 *  NOT a decode of what we just wrote. GetReflexMode() asks the max-tick-rate
	 *  handler for GetEnabled()/GetFlags() (StreamlineLibraryReflex.cpp:79-98),
	 *  and BOTH of those consult t.Streamline.Reflex.Auto
	 *  (StreamlineReflex.cpp:223 and :277) — a cvar that is ECVF_ReadOnly
	 *  (:63) and defaults to 1. Whenever DLSS Frame Generation is active that
	 *  Auto path forces Reflex On regardless of what was asked for. So on a
	 *  40/50-series card a player who picks Off gets On, and a row that showed
	 *  the requested value would be lying. Reading the same path the plugin's own
	 *  tick handler reads is what makes the difference visible instead.
	 *
	 *  On THIS dev box the difference is unreachable: DLSS-G is absent from the
	 *  plugin's LoadedFeatures (SLisFeatureSupported(kFeatureDLSS_G) ->
	 *  eErrorNoSupportedAdapterFound), so IsDLSSGActive() is false and both cvars
	 *  are read honestly. Config/DefaultEngine.ini still sets
	 *  r.Streamline.DLSSG.Enable=1, which is inert on Ampere and would not be on
	 *  a newer card — so this is a forward-looking honesty requirement, not a
	 *  hypothetical one.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
	EGN_ReflexMode GetAppliedReflexMode() const;

	/** Applies the requested Reflex mode, from the settings apply path. Not a
	 *  UFUNCTION, matching ApplyFrameGenSettings(): it is an apply step reached
	 *  by the settings apply and by the tier apply, never by a widget.
	 *
	 *  THE POLICY, mirroring ApplyFrameGenSettings()'s and for its reason: a
	 *  supported mode is never swapped for a different one. A player who pressed
	 *  Boost must never silently receive On; an unsupported request resolves to
	 *  Off (deterministic, and it never enables something nobody asked for) and
	 *  is reported through GetUnappliedCVarNames() — the channel the menu already
	 *  reads for "requested but not applied" (UI_SPEC.md §6.9). Separately, a
	 *  request the plugin's Auto override overrode is ALSO reported, which is the
	 *  only way that case can become sayable at all.
	 */
	void ApplyReflexSettings();

	/**
	 * The sg.* level actually in force, read back from the live registry.
	 *
	 * Research/FOR_RESEARCHER.md F2 records the interlock at
	 * Core/Private/Misc/ConfigUtilities.cpp:337-346: an sg.* key whose target
	 * cvar carries neither ECVF_Scalability nor ECVF_ScalabilityGroup is
	 * silently DROPPED, with `ensureMsgf(false, "Scalability.ini can only set
	 * ECVF_Scalability console variables ...")`. A tier can therefore be
	 * selected and silently not delivered. This is the read-back that lets the
	 * menu tell the player what is in effect instead of what was requested —
	 * the exact gap UI_SPEC.md §6.9 asks to be closed.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	int32 GetAppliedScalabilityLevel() const;

	/**
	 * False when the last apply did not land. Each managed cvar is written and
	 * then read back, because a write at ECVF_SetByGameSetting (0x03) loses
	 * to [SystemSettings] (0x05) and to a device profile (0x07) — and when the
	 * loser is a hand-edited ini the engine only logs the refusal at VERBOSE
	 * (ConsoleManager.cpp:293-297), i.e. not at all in a normal log. The
	 * settings class is therefore the only place that can notice.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	bool DidLastApplyTakeEffect() const { return bLastApplyVerified; }

	/** Names of the cvars the last apply could not confirm, for the menu's
	 *  "requested but not applied" line. Empty after a clean apply.
	 *
	 *  ⚠ "THE LAST APPLY", NOT "THE LAST PASS". Since 2026-10-05 the outermost
	 *  ApplyNonResolutionSettings() brackets every sub-apply, so this reports the
	 *  WHOLE apply. It did not, and the two are different claims: the sub-passes
	 *  each opened their own outermost pass and each overwrote this array, so the
	 *  values the menu saw belonged to whichever sub-pass ran last (the HDR one,
	 *  or the audio-tier one when bAutoApplyHDROutput is false) and every refusal
	 *  the graphics, frame-gen and reflex passes had recorded was discarded by
	 *  the next pass's reset. See ApplyNonResolutionSettings' own comment. */
	UFUNCTION(BlueprintPure, Category = "Graphics")
	const TArray<FString>& GetUnappliedCVarNames() const { return UnappliedCVarNames; }

	/**
	 * Queue a refusal into the next apply pass, by cvar name, so that the verdict
	 * that pass reports can be observed. Returns nothing and writes nothing.
	 *
	 * ⛔ THIS IS A TEST SEAM AND NOTHING ELSE. It is public only so an automation
	 * test can place a refusal INSIDE a specific apply pass, which is the one
	 * thing that makes the 2026-10-05 fix observable.
	 *
	 * WHY A QUEUE AND NOT A DIRECT WRITE, and this is the whole reason the seam
	 * works. Every refusal source in the product depends on something the engine
	 * or a plugin owns — r.PathTracing is ECVF_ReadOnly and pinned False in
	 * DefaultEngine.ini, the DLSS and Reflex refusals need a GPU that lacks the
	 * requested mode — so no test can produce one deterministically on whatever
	 * machine it runs on. A queued refusal is drained by GNBeginApplyVerification
	 * at the START OF EVERY PASS, not only the outermost, which is what lets a
	 * test put it inside a SUB-apply: ApplyGraphicsSettings is pass A of five, and
	 * a refusal recorded there is discarded by the next pass's reset on the
	 * pre-2026-10-05 code because nothing bracketed the five together.
	 *
	 * It queues rather than records immediately because a refusal recorded with
	 * no pass open is in the same staging array the next outermost Begin resets —
	 * it would be erased on the old code AND on the new, and would therefore
	 * prove nothing about the fix.
	 *
	 * ⚠ It bypasses SetGNCVarInt on purpose. It is a test instrument for the
	 * BRACKET, not for the writer; the writer's own refusal bookkeeping is
	 * separately covered by the cvar tests, and a seam that drove the writer
	 * would be testing the wrong layer.
	 */
	void QueueUnappliedCVarForTests(const FString& Name);

	/** Apply everything. Call after changing any setting. */
	UFUNCTION(BlueprintCallable, Category = "Graphics")
	void ApplyGraphicsSettings();

	// --- HDR display output -------------------------------------------------
	// Thin wrappers over the engine's UGameUserSettings HDR API — present and
	// unchanged in 5.9, re-read this pass at GameUserSettings.cpp:1145-1169
	// (SupportsHDRDisplayOutput / the force-off on an unsupported panel). The
	// parent already declares and persists every HDR field as UPROPERTY(config):
	//   bUseHDRDisplayOutput, bUseHDRDisplayCalibration, HDRDisplayOutputNits,
	//   HDRPaperWhiteNits, HDRUILuminanceNits, bIsHDRUILuminanceSeparate
	// (GameUserSettings.h:598-620). They are deliberately NOT redeclared here:
	// shadowing a parent config property desyncs persistence, which is why
	// the first draft of this class would have been wrong. What is new here is
	// the clamping policy and the confirm/revert snapshot the calibration
	// screen needs.

	/** ⚠ ALWAYS TRUE ON WINDOWS — this is not a display check, whatever the
	 *  panels report. UGameUserSettings::SupportsHDRDisplayOutput() is
	 *      #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
	 *      #else                                  return GRHISupportsHDROutput;
	 *      #endif
	 *  (GameUserSettings.cpp:1145-1152), and PLATFORM_USES_DYNAMIC_HDR_SETTING
	 *  is 1 on Windows (Runtime/Core/Public/Windows/WindowsPlatform.h:103),
	 *  overriding the generic 0 at Runtime/Core/Public/HAL/Platform.h:635. The
	 *  macro being 1 is exactly what selects the hard-coded `true`; the
	 *  GRHISupportsHDROutput branch is the console path, where the platform owns
	 *  the setting. A previous version of this comment read "expected to be
	 *  FALSE — both attached panels report no HDR", a value this function
	 *  cannot return on this target.
	 *
	 *  ⚠ KEPT VERBATIM IN NAME, SIGNATURE AND BLUEPRINT EXPOSURE: it is a
	 *  UFUNCTION(BlueprintPure) that a UMG binding references by name, so
	 *  renaming it breaks the asset. It is left callable because other code may
	 *  call it, but nothing new may. The two real gates are below —
	 *  IsHDRDisplayCapable() for "can this display" and IsHDRActive() for "is
	 *  HDR actually being emitted right now". */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDRAvailable() const { return SupportsHDRDisplayOutput(); }

	/**
	 * ⛔ IS HDR ACTUALLY HAPPENING RIGHT NOW. This, and not IsHDRAvailable(), is
	 * what a calibration screen must gate on, and the difference is not a
	 * nicety — it is the difference between the screen working and the screen
	 * lying.
	 *
	 * ⛔ IsHDRAvailable() IS ALWAYS TRUE ON WINDOWS, and the previous version of
	 * this block called it "expected to be FALSE — both attached panels report no
	 * HDR". That was wrong, and it was wrong because the engine's gate does not
	 * return what its callers assume. UGameUserSettings::SupportsHDRDisplayOutput
	 * (GameUserSettings.cpp:1145-1152) is
	 *     #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
	 *     #else                                  return GRHISupportsHDROutput;
	 * and PLATFORM_USES_DYNAMIC_HDR_SETTING is 1 on Windows
	 * (HAL/Windows/WindowsPlatform.h:103), not 0. The #else branch is the
	 * console path, where the platform owns the setting. So on this project's
	 * target the function returns a hard-coded true regardless of the panel, and
	 * Research/hdr_nits_58_2026-09-29.md §5 step 3 — which reads this as
	 * returning GRHISupportsHDROutput "on Windows (PLATFORM_USES_DYNAMIC_HDR_
	 * SETTING)" — has the #if backwards.
	 *
	 * The honest predicate is the one the engine itself uses for the question
	 * "should the UI composite through HDR": RenderCore's free IsHDREnabled()
	 * (declared Runtime/RenderCore/Public/HDRHelper.h:8, body
	 * RenderCore.cpp:433-436), which is
	 *     GRHISupportsHDROutput && r.HDR.EnableHDROutput != 0
	 * and is called under exactly those terms by the UI compositor
	 * (BatchedElements.cpp:450-452). GRHISupportsHDROutput is the DXGI verdict —
	 * it is set solely from whether the display advertises
	 * DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020 (WindowsD3D12Device.cpp:594,
	 * re-read on every display change at :636). The second half is the switch the
	 * engine HARD-FORCES to 0 when the first half is false, logging "Tried to
	 * enable HDR display output but unsupported or disallowed, forcing off."
	 * (GameUserSettings.cpp:1165-1169). So the false cases are covered twice,
	 * which is what makes this answer trustworthy rather than merely plausible.
	 *
	 * ⛔ THERE IS NO WORKAROUND, and this class does not invent one. r.AllowHDR is
	 * ECVF_ReadOnly (RenderCore.cpp:321-327) and so cannot be set from ini or
	 * console; -hdr only satisfies the IsHDRAllowed() half of the engine's
	 * condition (RenderCore.cpp:438-443) and leaves the DXGI half untouched. When
	 * this returns false the correct response is the SDR path below, not a retry.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDRActive() const;

	/**
	 * Could this machine do HDR at all, ignoring what the player has asked for?
	 *
	 * ⚠ NOT THE SAME QUESTION AS IsHDRActive(), and the two must not be merged.
	 * This one is the raw DXGI verdict — GRHISupportsHDROutput, set in exactly one
	 * place from whether the display advertises
	 * DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020 (WindowsD3D12Device.cpp:594) and
	 * re-read on every display change (:636) — so it is true on an HDR panel even
	 * with the game currently running SDR. It is re-evaluated when the player
	 * changes monitor or unplugs a cable, which makes it what a menu shows beside
	 * "HDR unsupported" to distinguish "this display cannot" from "you have it off".
	 *
	 * ⛔ IsHDRAvailable() is NOT this. It calls SupportsHDRDisplayOutput(), which
	 * on Windows returns a hard-coded true (see IsHDRActive()'s block), so it
	 * answers nothing at all on this project's target. It is left in place because
	 * other code may call it, but nothing new may.
	 */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDRDisplayCapable() const;

	/** True when the game is running the SDR trim instead of real HDR. The menu
	 *  shows its "no HDR display" line off this and off nothing else. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsUsingSDRFallback() const { return !IsHDRActive(); }

	/** The single gate a calibration screen should ask before it opens, kept as
	 *  its own name so the widget does not have to know which of the two HDR
	 *  predicates is the real one. Identical to IsHDRActive() by design. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDROutputCalibrationSupported() const { return IsHDRActive(); }

	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDROutputEnabled() const { return IsHDREnabled(); }

	/** Nits actually being emitted right now; 0 when HDR is off/unsupported. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	int32 GetActiveDisplayNits() const { return GetCurrentHDRDisplayNits(); }

	/** Enable/disable HDR output and set peak luminance in one call.
	 *  Silently does nothing when the display reports no HDR support. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetHDROutput(bool bEnable, int32 PeakNits);

	/** Peak luminance in nits, clamped to [MinPeakNits, MaxPeakNits]. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	int32 GetPeakNits() const { return GetMaximumHDRDisplayNits(); }
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetPeakNits(int32 Nits);

	/** Paper white in nits, clamped to [MinPaperWhiteNits, MaxPaperWhiteNits].
	 *  Controls scene brightness (and UI, unless UI luminance is separate). */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	float GetPaperWhiteNits() const { return GetHDRPaperWhiteNits(); }
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetPaperWhiteNits(float Nits);

	/** Give the HUD/subtitles their own luminance so they stay readable when
	 *  the player drags scene paper white down — the horror-night case. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetUILuminance(bool bSeparate, float UINits);
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsUILuminanceSeparate() const { return IsHDRUILuminanceSeparate(); }
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	float GetUILuminanceNits() const { return GetHDRUILuminanceNits(); }

	/** Push the HDR state into the swapchain and persist it. Degrades to a
	 *  no-op on displays without HDR — the SDR path needs no code. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void ApplyHDRSettings();

	/**
	 * The SDR branch of an HDR apply: persist the calibration values, withhold the
	 * output switch, and report the refusal. Called by ApplyHDRSettings() whenever
	 * IsHDRActive() is false, and callable directly.
	 *
	 * @param bHDROutputRequested  what the PLAYER asked for, captured by the caller
	 *        before anything could overwrite it. It is a parameter rather than a
	 *        read of bUseHDRDisplayOutput here because the engine assigns that field
	 *        itself on a force-off (GameUserSettings.cpp:1186): a caller arriving
	 *        through the switch would find the flag already cleared by the very
	 *        refusal it is meant to report, and the report would be silent on the
	 *        one case it exists for. The request is a fact about the player, and
	 *        only the caller still knows it.
	 *        True produces a Warning log and an entry in
	 *        GetUnappliedCVarNames(); false is the ordinary case of a game running
	 *        SDR on an SDR monitor and logs at Verbose only, so a machine with no
	 *        HDR panel does not cry wolf on every apply.
	 *
	 * ⛔ DELIBERATELY NOT A UFUNCTION. The Blueprint-facing switch is
	 * SetHDROutput(), and giving the menu a second way to say "no HDR" is exactly
	 * the drift this class is built to prevent — two rows, two states, and a
	 * player who finds the one that is not wired. It stays public C++ so a test and
	 * a headless commandlet can reach it without a widget.
	 */
	void ApplySDRFallback(bool bHDROutputRequested);

	/** Snapshot current HDR values before the calibration screen edits them. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void BeginHDROutputCalibration();
	/** Restore the snapshot taken by BeginHDROutputCalibration and re-apply.
	 *  Call this on Cancel and on the auto-revert timer — a swapchain
	 *  colorspace change can black-flash, so the revert path must exist. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void RevertHDROutputCalibration();
	/** True while an un-committed calibration session is open. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsHDROutputCalibrationOpen() const { return bHDROutputCalibrationOpen; }

	// --- HDR: the cvar set this class owns ------------------------------------
	//
	// ⛔ EXACTLY THREE CVARS, AND THE SPLIT IS NOT A MATTER OF TASTE. It is
	// forced by what the engine already drives, verified by reading the code that
	// does it rather than by reading the docs:
	//
	// r.HDR.PaperWhite          RenderCore.cpp:417-422  float, ECVF_RenderThreadSafe
	// r.HDR.UI.Luminance        SlateRHIRenderer.cpp:87-91   float, same flags
	// r.HDR.UI.Luminance.Mode   SlateRHIRenderer.cpp:93-100  int32, same flags
	// r.HDR.Display.OverrideOSMaxLuminance  RenderCore.cpp:379-383  BOOL, same flags
	//
	// All four are written UNCONDITIONALLY, before the sink's own change check, by
	// HDRSettingChangedSinkCallback from the GameUserSettings config fields
	// (UnrealEngine.cpp:1105-1120): paper white from GetHDRPaperWhiteNits, UI
	// luminance and its mode from GetHDRUILuminanceNits / IsHDRUILuminanceSeparate,
	// and the OS-max override from IsHDRCalibrationUsed. The sink is registered as
	// a global console-variable sink (UnrealEngine.cpp:1275), so the honest way to
	// move them is to set the CONFIG FIELDS and let CallAllConsoleVariableSinks()
	// push them. Writing them from here as well would be duplicated ownership of
	// the same four values, and the two writes would disagree whenever a device
	// profile or an ini outranked one of them.
	//
	// Which leaves the three that NOTHING in the engine derives from user state:
	//
	// r.HDR.PaperWhite.Mode      RenderCore.cpp:424-431  int32, ECVF_RenderThreadSafe
	//                            "0: Use the platform's paper white if available,
	//                             otherwise r.HDR.PaperWhite (default)
	//                             1: Use r.HDR.PaperWhite"
	//                            Without mode 1 the OS's own paper white wins and
	//                            the player's slider is decorative — this is the
	//                            single cvar a nits calibration exists to drive.
	// r.HDR.UI.CompositeMode     SlateRHIRenderer.cpp:132-138  int32, same flags
	//                            0 = standard compositing, 1 = shader pass for
	//                            better HDR blending. Gated downstream by
	//                            BatchedElements.cpp:450-452, which requires
	//                            GRHISupportsHDROutput && IsHDREnabled() as well,
	//                            so writing it while HDR is off is inert by design.
	// r.HDR.UI.Level             SlateRHIRenderer.cpp:81-85  float, same flags
	//                            UI composite brightness. Epic recommends 1.5 or 2;
	//                            at the 1.0 default the UI reads washed out. Its
	//                            own help text notes it is MULTIPLIED INTO
	//                            r.HDR.UI.Luminance, not a replacement for it.
	//
	// ⛔ AND DELIBERATELY NOT WRITTEN, each because it is owned elsewhere or does
	// not exist:
	//  * r.HDR.Display.OutputDevice — OWNED BY THE WIDGET. EGNCalibStep's
	//    SDR_SetPeakWhite step is the highlight-transfer control and writes exactly
	//    this cvar (GNNitCalibration.h:507-511). Two owners of one cvar in one
	//    settings apply is a fight neither side can win.
	//  * r.Tonemapper — DOES NOT EXIST IN 5.8.3. A whole-source search of
	//    Engine/Source finds zero exact-quoted matches. The tonemapper is a post
	//    process volume property, FPostProcessSettings::TonemappingMethod
	//    (Engine/Classes/Engine/Scene.h:1597-1598), and stock ETonemappingMethod
	//    has exactly two members, Filmic and StandardACES (Scene.h:74-79) — there
	//    is no AgX on this engine. The only surviving tonemapper cvars are
	//    r.Tonemapper.Sharpen (PostProcessTonemap.cpp:34-42) and r.TonemapperGamma
	//    (:44-49), and neither has anything to do with display calibration.
	//  * r.AllowHDR — ECVF_ReadOnly (RenderCore.cpp:321-327), so it cannot be
	//    written from ini, console or here. Not even attempted.
	//  * r.HDR.Display.MinLuminanceLog10 / .MidLuminance / .MaxLuminance — engine
	//    defaults (-4.0, 15.0, 0) that HDRConfigureCVars already consumes
	//    (UnrealEngine.cpp:1077-1079). Overriding them from a settings class would
	//    replace the engine's display model with a guess.
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void ApplyHDROutputCVars();

	/** Force the player's paper-white value to win over the OS-reported one
	 *  (r.HDR.PaperWhite.Mode = 1). True by default; false hands the decision back
	 *  to the platform, which is a legitimate choice on a display whose EDID
	 *  luminance the player trusts more than a slider. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	bool IsPlayerPaperWhiteForced() const { return bHDRForcePlayerPaperWhite; }
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetPlayerPaperWhiteForced(bool bForced);

	/** UI composite brightness (r.HDR.UI.Level). 1.0 is the engine default and
	 *  reads washed out; 1.5-2 is Epic's recommendation. Multiplied into
	 *  r.HDR.UI.Luminance, so it is a gain on UI brightness and NOT a substitute
	 *  for setting UI luminance itself. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	float GetHDRUILevel() const { return HDRUILevel; }
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetHDRUILevel(float Level);

	// --- HDR: the SDR trim, used whenever IsHDRActive() is false -------------
	//
	// ⚠ THIS IS NOT A BRIGHTNESS SLIDER AND IT IS NOT APPLIED AS A CVAR. It is
	// the diffuse-white REFERENCE the SDR path is judged against, and the reason
	// it is 100 and not 203 is the whole point: 203 is HDR Reference White
	// (BT.2408), which only exists on an HDR display, whereas 100 is BT.1886
	// monitor white — the SDR equivalent, and the same number the engine itself
	// uses for a display with no HDR: FRenderTarget::GetMaximumLuminanceInNits()
	// returns 100.f (Engine/Public/UnrealClient.h:82) and D3D12 hard-codes 100.f
	// for both the max and the full-frame value when the panel reports nothing
	// (WindowsD3D12Device.cpp:610-615).
	//
	// So this is the calibration screen's answer to "what does the player's SDR
	// monitor white read as right now", the same way 203 answers it in HDR. It is
	// stored so the two are comparable across a panel swap, and it is clamped on
	// write like every other nits value in this class.
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	float GetSDRDiffuseWhiteNits() const { return HDRSDRDiffuseWhiteNits; }
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetSDRDiffuseWhiteNits(float Nits);

	// --- HDR: the calibration step state -------------------------------------
	//
	// The full contract is on EGN_HDRCalibStep. What matters here is the shape:
	// BeginHDROutputCalibration opens the session and sets the step to its first
	// entry, the caller drives the screen, and CommitHDROutputCalibration is the
	// ONLY thing that persists and closes. A widget that binds to these three
	// needs no knowledge of the cvars, the clamps, or the SDR branch.
	//
	// ⛔ THE STEP IS TRANSIENT, NOT A CONFIG PROPERTY, and that is deliberate for
	// the same reason bHDROutputCalibrationOpen is: a launch must never resume
	// mid-calibration with values the player never finished choosing. Every launch
	// starts at Idle with the last COMMITTED values in force.

	/** Where the calibration has got. Idle at boot and after a revert. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	EGN_HDRCalibStep GetHDROutputCalibrationStep() const { return HDROutputCalibrationStep; }

	/** Jump to a step. Out-of-order jumps are allowed — the step is a position in
	 *  a walkthrough, not a gate — and an unrecognised value (a hand-edited value
	 *  from a future build) resolves to Idle rather than to a step the class would
	 *  then commit. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void SetHDROutputCalibrationStep(EGN_HDRCalibStep Step);

	/** One step forward, saturating at Done. The caller records the value first;
	 *  this only moves the cursor. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void AdvanceHDROutputCalibrationStep();

	/** Persist the calibrated values, push the cvar set, and close the session.
	 *  Idempotent, and safe to call when no session is open. */
	UFUNCTION(BlueprintCallable, Category = "Graphics|HDR")
	void CommitHDROutputCalibration();

	/** The first and last real steps, so a widget can size a progress indicator
	 *  without hardcoding an ordinal. Both are the same function over the enum's
	 *  own order, which is why they cannot drift from the list. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static EGN_HDRCalibStep GetFirstHDROutputCalibrationStep();
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static EGN_HDRCalibStep GetLastHDROutputCalibrationStep();

	/** Clamp bounds the calibration screen must use for its sliders. */
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static int32 GetMinPeakNits() { return MinPeakNits; }
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static int32 GetMaxPeakNits() { return MaxPeakNits; }
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static float GetMinPaperWhiteNits() { return MinPaperWhiteNits; }
	UFUNCTION(BlueprintPure, Category = "Graphics|HDR")
	static float GetMaxPaperWhiteNits() { return MaxPaperWhiteNits; }

	// --- last-apply verification state (transient, never persisted) --------
	// Every cvar this class writes is written and then read back. The reason is
	// a precedence fact, not defensiveness: the write goes in at
	// ECVF_SetByGameSetting (0x03, the engine's own convention for a user
	// preference — GameUserSettings.cpp:439/529/810) and that is WEAKER than
	// [SystemSettings] (0x05) and than a device profile (0x07). IConsoleManager
	// refuses the weaker write in CanChange (ConsoleManager.cpp:275-312) and,
	// when the incumbent is a hand-edited ini, logs the refusal at VERBOSE only
	// (:293-297) — so nothing reaches a normal log and the toggle simply does
	// nothing. Reading the value back is the only way this class can tell the
	// player the truth.
	//
	// Public because the file-local writer in the .cpp drains them at the end of
	// an apply pass. Read them through DidLastApplyTakeEffect() and
	// GetUnappliedCVarNames(), which are the Blueprint-facing surface.
	//
	// Frame generation reports through GetUnappliedCVarNames() too, so one
	// "requested but not applied" line covers cvars and the FG mode alike.
	bool bLastApplyVerified = false;
	TArray<FString> UnappliedCVarNames;

protected:
	/** Engine hook — called whenever settings are applied, which is what makes
	 *  this class live without a game-side caller. */
	virtual void ApplyNonResolutionSettings() override;

	/** Engine hook — the settings menu's "restore defaults" lands here. */
	virtual void SetToDefaults() override;

	/** Binds the post-module re-apply. The engine's own boot apply runs inside
	 *  GEngine->Init, before the DLSS module registers r.NGX.DLSS.* at the
	 *  PostEngineInit phase, so a persisted AA/RR choice cannot be honoured
	 *  there. OnFEngineLoopInitComplete fires after every module phase and
	 *  after GIsRunning is set, which is the first moment it can be.
	 *
	 *  NOT CALLED FOR COMMANDLETS — they never run FEngineLoop::Init, so the
	 *  broadcast (LaunchEngineLoop.cpp:5093) never fires and the binding is
	 *  inert. A commandlet process therefore keeps whatever the boot apply
	 *  resolved; that is the documented behaviour, not a missing re-apply. */
	virtual void PostInitProperties() override;

	/** The post-module-loop re-apply itself. See the definition. */
	void HandleEngineLoopInitComplete();

	/** The OnFEngineLoopInitComplete binding PostInitProperties made. Stored so a
	 *  second bind cannot stack on the same instance.
	 *
	 *  ⛔ THE CLASS HAS NO DESTRUCTOR AND NO BeginDestroy OVERRIDE — it is created
	 *  by the engine and lives for the process — so nothing unbinds it today, and
	 *  that is safe rather than leaky: AddUObject holds a TWeakObjectPtr and the
	 *  multicast broadcast goes through ExecuteIfSafe, so a dead instance is
	 *  skipped. The reason the handle is stored anyway is the OTHER half of
	 *  R1: a settings object is constructed by later game engines (PIE) and by
	 *  tests, and those must not apply over the real one — see the guard in the
	 *  handler. */
	FDelegateHandle EngineLoopInitCompleteHandle;

	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	EGN_GIMode GIMode = EGN_GIMode::LumenHW;

	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	EGN_Reflections ReflectionsMode = EGN_Reflections::RayTraced;

	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	EGN_Shadows ShadowsMode = EGN_Shadows::VSM;

	/** ⛔ DLSSQuality, NOT TSR, and this is the D9 reconciliation with the ini.
	 *  The project SHIPS DLSS Super Resolution on: Config/DefaultEngine.ini:480
	 *  (r.NGX.DLSS.Enable=1), :490 (Preset=12) and :497 (DenoiserMode=1), and
	 *  the 2026-10-01 receipt proves Preset L reaching the renderer. A class
	 *  default of TSR made the menu say TSR while DLSS ran, and made
	 *  SetToDefaults() switch DLSS OFF on a fresh profile. The default now
	 *  names what the project actually runs.
	 *
	 *  Does NOT depend on the plugin being loaded at construction time, which
	 *  the old TSR comment feared: the value is data. The engine's own boot
	 *  apply runs BEFORE the DLSS module registers its cvars, so it leaves this
	 *  surface untouched; the first post-module apply (PostInitProperties binds
	 *  FCoreDelegates::OnFEngineLoopInitComplete for exactly this) then probes
	 *  for real — player-owned applies coerce an undeliverable row to a recorded
	 *  fallback, config-owned applies read the live cvars and set the field from
	 *  them. SetToDefaults() deliberately does NOT probe: at boot the probe
	 *  answers false on every machine, and a TSR default latched there would
	 *  override the ini on the machines that ship DLSS. */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	EGN_AAMode AAMode = EGN_AAMode::DLSSQuality;

	/** Ray Reconstruction, true because the project ships it (ini :497). It is
	 *  only ever authoritative while the AA row is a DLSS row: D10's invariant
	 *  is enforced by both setters and re-checked by every apply, so the row
	 *  cannot read On while r.NGX.DLSS.DenoiserMode is 0. */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	bool bRayReconstruction = true;

	/** Nanite geometry, on by default because that is what the project already
	 *  ships - see the long note on IsNaniteEnabled(). Defaulting it false would
	 *  make the first Apply silently change a setting the player never touched.
	 *  SetToDefaults() must agree with this initialiser, or "Restore Defaults"
	 *  silently drifts. */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	bool bNaniteEnabled = true;

	/** DLSS Frame Generation. Default Dynamic per the project owner: scale the
	 *  FG multiplier to the display refresh rate. On hardware without Dynamic
	 *  MFG this falls back to Auto, which the plugin guarantees is supported
	 *  there; on hardware without FG at all (this dev box) it resolves to Off and
	 *  the row greys out via IsFrameGenAvailable(). An explicitly requested
	 *  multiplier is never substituted — see ApplyFrameGenSettings(). */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|NVIDIA")
	EGN_FrameGenMode FrameGenMode = EGN_FrameGenMode::Dynamic;

	/** NVIDIA Reflex. Default On, and that is not a preference — it is what this
	 *  project already SHIPS: Config/DefaultEngine.ini sets
	 *  t.Streamline.Reflex.Enable=1 and t.Streamline.Reflex.Mode=1, which is
	 *  Reflex on in low-latency mode with no boost, and the boot log confirms
	 *  both reach the console. Defaulting the property to anything else would
	 *  make the first Apply silently change a setting the player never touched.
	 *
	 *  Boost is reachable from this row and is not the default: the project's own
	 *  reasoning on DefaultEngine.ini is that boost is a frame-pacing crutch that
	 *  costs power. This UPROPERTY's initialiser and SetToDefaults() must agree,
	 *  or "Restore Defaults" silently drifts.
	 *
	 *  ⛔ The enum is EGN_ReflexMode from this header, not from GNMenuSystem.h
	 *  where the Reflex lane first put it — see the note on its declaration. */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|NVIDIA")
	EGN_ReflexMode ReflexMode = EGN_ReflexMode::On;

	/** One-click hardware preset. Default Reference = this dev box
	 *  (i7-12700 + RTX 3070 Ampere 8 GB). */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics")
	EGN_QualityTier QualityTier = EGN_QualityTier::Reference;

	/** Re-apply the persisted HDR output on the next settings apply, so a
	 *  player who calibrated once does not have to redo it every launch. */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|HDR")
	bool bAutoApplyHDROutput = true;

	// --- HDR: project-owned config (transient, never persisted) --------------
	//
	// ⛔ NONE OF THE FIVE CORE HDR NUMBERS IS HERE, and that is the design.
	// HDRDisplayOutputNits, HDRPaperWhiteNits, HDRUILuminanceNits,
	// bIsHDRUILuminanceSeparate and bUseHDRDisplayCalibration are UPROPERTY(config)
	// on the PARENT (GameUserSettings.h:604, :608, :612, :616, :620) and are
	// persisted from GameUserSettings.ini. Redeclaring any of them here would
	// shadow the parent's config key, and a shadowed config property desyncs
	// persistence: the parent's ini line would be written by one object and read by
	// another. The class reads and writes the parent's fields directly, which is
	// also what lets the engine's own HDR sink consume them (see
	// ApplyHDROutputCVars()).
	//
	// What is here is only what the engine has NO field for, because no engine
	// feature reads it from user state: the paper-white mode override, the UI
	// composite level, and the SDR diffuse-white reference.

	/**
	 * r.HDR.PaperWhite.Mode — 1 forces the player's paper white over the OS one.
	 *
	 * True by default, and it is the setting the whole nits calibration exists to
	 * make real: at the engine default of 0 the platform's paper white wins
	 * whenever there is one, so the player's paper-white slider would move a cvar
	 * that the frame does not read. False is still offered because a display whose
	 * EDID luminance the player trusts more than a slider is a legitimate reason to
	 * hand the decision back.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|HDR")
	bool bHDRForcePlayerPaperWhite = true;

	/**
	 * r.HDR.UI.Level — UI composite brightness. 1.5 is Epic's recommendation; the
	 * engine default of 1.0 (SlateRHIRenderer.cpp:83) is why a naive HDR setup
	 * reads washed out. It is a GAIN multiplied into r.HDR.UI.Luminance
	 * (SlateRHIRenderer.cpp:90), so the ceiling here is 4.0: past that the UI is
	 * brighter than any content behind it and the composition stops being
	 * readable, which is the opposite of what a calibration is for.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|HDR", meta = (ClampMin = "1.0", ClampMax = "4.0", UIMin = "1.0", UIMax = "2.0"))
	float HDRUILevel = 1.5f;

	/**
	 * The SDR trim: BT.1886 diffuse white, 100 nits.
	 *
	 * ⚠ 100, NOT 203, and the number is not a preference. 203 is HDR Reference
	 * White, meaningful only on a PQ display; 100 is the SDR monitor-white
	 * equivalent, and it is what the engine itself reports for a display with no
	 * HDR — FRenderTarget::GetMaximumLuminanceInNits() returns 100.f
	 * (Engine/Public/UnrealClient.h:82), and D3D12 substitutes 100.f for BOTH the
	 * max and the max-full-frame luminance when DXGI reports none
	 * (WindowsD3D12Device.cpp:610-615). Writing 203 here would claim the SDR
	 * trim is two stops hotter than the engine believes it is.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|HDR", meta = (ClampMin = "1.0", ClampMax = "400.0", UIMin = "80.0", UIMax = "203.0"))
	float HDRSDRDiffuseWhiteNits = 100.0f;

	// --- Audio loudness -------------------------------------------------------
	//
	// User-adjustable LINEAR loudness, in dB, applied as a gain multiplier on
	// the master sound class. "Linear" is the whole point: the slider is a
	// decibel scale, not a perceptual curve, so -6 dB is exactly half the
	// amplitude of 0 dB. Range is -60..+12 dB, which spans mute (-60) to a
	// modest +12 boost; 0 dB means "leave the mix exactly as REAPER rendered
	// it", which is the correct default because the master bus already carries
	// a true-peak limiter at -4 dBFS (see Research/AUDIO_MASTERING.md).
	//
	// Why SetTransientPrimaryVolume and not a cvar or a SoundClass: loudness is
	// not a console variable in UE 5.9. Verified against this install:
	// "AudioCompressionQuality" does not exist in engine source or BaseEngine.ini;
	// FAudioDevice exposes no GetMasterSoundClass(); and the sound-class route
	// (GetSoundClassCurrentProperties) needs a USoundClass asset, of which this
	// project ships none — Content/ has zero SoundClass/SoundMix .uasset. The one
	// sanctioned global gain that needs no asset is
	// FAudioDevice::SetTransientPrimaryVolume, and its setter marshals itself onto
	// the audio thread, so it is safe to call from a menu on the game thread.
	//
	// This is a GAIN, applied after REAPER's -4 dBFS true-peak ceiling. It can
	// push peaks back over -4 dBFS if the user raises it; that is intentional and
	// is why the limiter is the LAST thing on the master bus in REAPER, not this.
	UPROPERTY(Config, EditAnywhere, Category = "Audio", meta = (ClampMin = "-60.0", ClampMax = "12.0", UIMin = "-60.0", UIMax = "12.0"))
	float MasterLoudnessDb = 0.0f;

	/**
	 * Music-lane trim, in dB, on top of the authored mix.
	 *
	 * A SECOND loudness knob, and deliberately not a duplicate of the one above.
	 * `MasterLoudnessDb` scales the whole mixer through the audio device; this
	 * one scales ONLY `EGNVoiceRole::Music`, which is the lane the owner's
	 * listening report was about ("some music is still very loud"). A player who
	 * finds one cue hot needs the music/dialogue RATIO moved, and a master-only
	 * control cannot express that: it moves the ratio by zero.
	 *
	 * Applied by `UGNAudioDirector`, not by the audio device. It is folded into
	 * the gain of every music voice at the single place that gain is finalised,
	 * so a looping bed, a cutscene cue and a stinger all move together, and so
	 * nothing can square against `FActiveSound::GetVolume` the way a
	 * `SetVolumeMultiplier` would.
	 *
	 * Boundary is -24..+6 dB. Above +6 the -4 dBTP ceiling the files were
	 * mastered to stops meaning anything (it is headroom of at most 4.3 dB, and
	 * the limiter that would catch the rest is in REAPER, not in the runtime);
	 * below -24 a cue is effectively gone, and a full mute is the master row's
	 * job, not this one's.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Audio", meta = (ClampMin = "-24.0", ClampMax = "6.0", UIMin = "-24.0", UIMax = "6.0"))
	float MusicLoudnessDb = 0.0f;

	// --- subtitles ------------------------------------------------------------
	//
	// The reading-size knob for the one piece of on-screen text a player cannot
	// turn off. See EGN_SubtitleScale above for why this is discrete and why
	// Normal is the default while Small is ordinal 0. UGNSubtitleWidget reads it
	// at draw time; the menu writes it through SetSubtitleScale, which is the
	// only writer.
	//
	// ⚠ It does NOT go through ApplyGraphicsSettings. There is no cvar: the
	// widget multiplies its own font size and band height, which is why a change
	// takes effect on the next subtitle frame with no apply pass at all. The
	// menu row still saves the config, so the value survives a relaunch.
	UPROPERTY(Config, EditAnywhere, Category = "Interface")
	EGN_SubtitleScale SubtitleScale = EGN_SubtitleScale::Normal;

	/**
	 * The player's difficulty choice, persisted like every other row here.
	 *
	 * ⛔ IT IS NOT READ BY ANY APPLY PASS, and it must not be: there is no cvar
	 * and no world, so there is nothing for ApplyNonResolutionSettings to push.
	 * AGNThreat reads it in BeginPlay — which is after LoadSettings at boot, so
	 * a persisted choice reaches the threat on the first night. A mid-session
	 * change takes effect on the next spawned threat, which is the honest
	 * behaviour for a value the antagonist resolves once.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Gameplay")
	EGNDifficulty DifficultyPreset = EGNDifficulty::Normal;

	// --- input remaps ---------------------------------------------------------
	//
	// The persisted half of the controls rebind screen. One entry per verb the
	// player has changed; a verb with no entry uses the authored default from
	// AGNCharacter::ControlLegend().
	//
	// ⛔ WHY A PERSISTED ARRAY AND NOT UEnhancedInputUserSettings. The engine's
	// own runtime rebinding surface (UEnhancedInputUserSettings) only manages
	// mappings that are PLAYER-MAPPABLE, and player-mappable metadata is
	// editor-authored: FEnhancedActionKeyMapping::IsPlayerMappable() returns
	// true only when GetPlayerMappableKeySettings() is non-null, and the
	// settings object is a protected member of both the mapping and the action
	// with no public setter (EnhancedActionKeyMapping.h:52-71,
	// InputAction.h's protected PlayerMappableKeySettings). This project builds
	// its actions and its mapping context in C++ at runtime
	// (GNCharacter.cpp:233-331), so every mapping is non-mappable and the
	// engine's registry skips it (EnhancedInputUserSettings.cpp:1631-1730:
	// RegisterKeyMappingsToProfile tests IsPlayerMappable() and `continue`s).
	// What the engine DOES support on a runtime-built context is mutation plus a
	// rebuild - UInputMappingContext::GetMapping(Index) returns a mutable
	// FEnhancedActionKeyMapping& (InputMappingContext.h:220), FKey is a public
	// UPROPERTY on it (:105-107), and
	// IEnhancedInputSubsystemInterface::RequestRebuildControlMappings
	// (EnhancedInputSubsystemInterface.h:336) is the sanctioned "this changed,
	// re-apply it" call. That is the mechanism this array feeds. Receipt:
	// _staging/roadmap/w17_ui2_receipt.md.
	UPROPERTY(Config, EditAnywhere, Category = "Input")
	TArray<FGNInputRebind> InputRebinds;

	/**
	 * Which imported audio asset set the game plays from.
	 *
	 * Default Lossless, per the project owner ("we have to have lossless sources
	 * & lossless quality in engine + lossy quality level selectable"), and per
	 * what the project already ships: Config/DefaultEngine.ini:707
	 * DefaultAudioCompressionType=PCM, with the 44 VoxCPM2 voice lines already
	 * bit-exact PCM on disk (DefaultEngine.ini:673-674 — that paragraph still
	 * calls them "XTTS", which is the false provenance of known-false-claims
	 * §33, preserved in Config because this lane does not own it).
	 *
	 * ⚠ THIS PERSISTS AN ASSET CHOICE, NOT A CODEC. Setting it to Lossy does not
	 * re-encode anything; it makes ResolveAudioTierWave() hand back the
	 * counterpart asset from the lossy content root. If that set has not been
	 * imported, the value persists anyway, IsAudioQualitySelectable() reports
	 * the row unavailable, and GetAppliedAudioQuality() reports Lossless — so a
	 * config that says Lossy is never mistaken for a build that is playing
	 * Vorbis. See the EGN_AudioQuality doc block for the engine evidence.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Audio")
	EGN_AudioQuality AudioQuality = EGN_AudioQuality::Lossless;

	// --- audio tier content roots (compile-time constants, deliberately not
	// --- config: these are where content LIVES, not a player preference) ---
	//
	// The tier mapping rule is "same package name, different root", so
	// /Game/Audio/SFX/foo and /Game/Audio_Lossy/SFX/foo are the two tiers of one
	// cue. Both roots are read from one place so a rename is a one-line change
	// rather than a convention that quietly stops matching. Neither is assumed
	// to exist: the lossy root is probed through the asset registry every time
	// the menu asks, and an absent root simply makes the Lossy row unavailable.
	static const FName LosslessAudioRoot;
	static const FName LossyAudioRoot;

	// --- audio tier resolution memo (transient, never persisted) -------------
	//
	// Package names already looked up and found absent, so a caller that probes
	// every frame cannot make StaticLoadObject log a warning every frame.
	// Deliberately a set of STRINGS and not a cache of USoundWave pointers: a
	// raw pointer held outside the GC graph can be collected, and holding a
	// reference here would mean the class owns the lifetime of a content asset
	// for no gain — the engine's own package system already keeps a loaded
	// package hot, and USoundWave is LoadBehavior = "LazyOnDemand"
	// (SoundWave.h:420), so re-resolving a loaded wave is a lookup.
	//
	// Reset by ApplyAudioQuality() and SetAudioQuality() so that a tier change,
	// or a content import during PIE, is re-probed honestly instead of being
	// answered from a stale negative.
	TSet<FString> UnresolvedAudioTierPackages;

	// --- lossy-import probe cache (transient, never persisted) ---------------
	//
	// GetAppliedAudioQuality() asks IsAudioQualitySelectable(), which asks
	// IsLossyAudioTierImported(), which is a RECURSIVE asset-registry query. That
	// is the right query for a menu row the player just clicked, and the wrong
	// one for the resolve path: ResolveAudioTierWave() runs per cue, so an
	// ambience bed re-resolved every frame would walk the content tree 60 times
	// a second to learn something that has not changed since the last apply.
	//
	// So the answer is cached for the lifetime of an apply and invalidated by
	// exactly the two events that can change it — a settings apply, and a tier
	// change. That is the same contract as bLastApplyVerified above, which is
	// explicitly "after an apply", and it is stated on the accessor's doc
	// comment so nobody reads the cache as a live query.
	//
	// The two bools rather than a TOptional because the tri-state has to be
	// "not probed yet", which is different from "probed, and the answer was
	// false" — collapsing those two would make the first call after startup
	// report the default instead of the truth.
	mutable bool bLossyTierImportedCached = false;
	mutable bool bLossyTierImportedCacheValid = false;

	// ⛔ PUBLIC FROM HERE TO THE END OF THE CLASS, and that is the point of it.
	//
	// The whole audio surface below is UFUNCTION(BlueprintCallable/BlueprintPure),
	// which means it is *meant* to be reachable — a UFUNCTION under `protected`
	// is invisible to Blueprint, so accessibility is not a stylistic choice here,
	// it is the difference between a working menu row and a dead one.
	// UGNMenuSystem reads MasterLoudness, the quality tier and the nits bounds
	// from this class and cannot bind a single one of them while this section is
	// protected; see GNMenuSystem.h:86-100, which documents this gap and states
	// that closing it is the ONLY change that file needs.
	//
	// SCOPE, verified rather than assumed: the two members above
	// (bLossyTierImportedCached / bLossyTierImportedCacheValid) stay protected —
	// they are the tier-query cache and nothing outside should touch them. What
	// this specifier newly exposes is: SetMasterLoudnessDb, GetMasterLoudnessDb,
	// GetMasterLoudnessGain, ApplyMasterLoudness, the entire EGN_AudioQuality API
	// (SetAudioQuality, GetAudioQuality, GetAppliedAudioQuality,
	// ApplyAudioQuality, IsAudioQualitySelectable, IsAudioQualityCodecRuntimeSelectable,
	// IsLossyAudioTierImported, GetLosslessAudioRoot, GetLossyAudioRoot,
	// ResolveAudioTierWave, ApplyAudioQualityToComponent), the NoteAudioTierMiss
	// log helper, and the four nits-bounds constants. NoteAudioTierMiss is the one
	// non-UFUNCTION name in the set; it is a logging helper, so exposing it is
	// harmless, and it is left in place rather than split off with a second
	// specifier, because a second `protected:` would have to be maintained by
	// hand and would rot the first time a function was added below it.
	public:

	/** Set and immediately apply master loudness. Clamped to -60..+12 dB.
	 *  Unlike the graphics setters this one has a side effect, because a volume
	 *  slider that needs a separate "apply" press feels broken. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetMasterLoudnessDb(float dB);

	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetMasterLoudnessDb() const { return MasterLoudnessDb; }

	/** Linear gain multiplier for the current MasterLoudnessDb, i.e.
	 *  10^(dB/20). 0 dB -> 1.0, -6 dB -> 0.5. Exposed so the UI can show the
	 *  equivalent percentage and so tests can assert the conversion. */
	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetMasterLoudnessGain() const;

	/** Push MasterLoudnessDb into the audio device. Called by
	 *  SetMasterLoudnessDb and by ApplySettings on startup. Safe to call when
	 *  no audio device exists (headless commandlet, server): it logs and
	 *  returns rather than dereferencing a null mixer. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void ApplyMasterLoudness();

	// --- music-lane loudness --------------------------------------------------
	//
	// See the `MusicLoudnessDb` property block for why this is not the master
	// row: that one scales the mixer, this one scales the music lane, and the
	// ratio between music and dialogue is the thing a listener actually
	// complains about.

	/** Set the music-lane trim, clamped to -24..+6 dB. No device side effect:
	 *  `UGNAudioDirector` reads this value and folds it into the music gain, so
	 *  the effect lands on the next music voice and on the tick that re-levels a
	 *  playing bed. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetMusicLoudnessDb(float dB);

	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetMusicLoudnessDb() const { return MusicLoudnessDb; }

	/** Linear gain for the current MusicLoudnessDb, i.e. 10^(dB/20). Exposed so
	 *  tests can assert the conversion without an audio device. */
	UFUNCTION(BlueprintPure, Category = "Audio")
	float GetMusicLoudnessGain() const;

	static float GetMinMusicLoudnessDb() { return -24.0f; }
	static float GetMaxMusicLoudnessDb() { return 6.0f; }

	// --- subtitle size --------------------------------------------------------
	//
	// See EGN_SubtitleScale and the SubtitleScale property block. The multiplier
	// is a STATIC pure function so the widget can turn an ordinal into a size
	// without a settings object (an editor preview has none), and so a test can
	// pin the table without constructing anything.

	/** Write the persisted subtitle size. Clamped to the enum's range: a config
	 *  from a newer build must not become an out-of-range ordinal that the
	 *  multiplier table silently treats as Normal. */
	UFUNCTION(BlueprintCallable, Category = "Interface")
	void SetSubtitleScale(EGN_SubtitleScale Scale);

	UFUNCTION(BlueprintPure, Category = "Interface")
	EGN_SubtitleScale GetSubtitleScale() const { return SubtitleScale; }

	// --- difficulty selection (G-4) -------------------------------------------
	//
	// ⛔ STORAGE ONLY, the same split SetInputRebind documents: this class owns
	// the SELECTION and its persistence, and AGNThreat::ApplyDifficultyProfile
	// is the only CONSUMER. Nothing here writes a threat, a cvar or a world —
	// this object exists before any of those do, and a setter that reached for
	// them would need a live pawn the main menu does not have.
	//
	// The default is Normal, and it is the shipped night on purpose: a profile
	// with no difficulty key at all (every profile that exists today) loads
	// Normal, and Normal writes every tuning member back to the value it
	// already had — so adding this setting changes nothing until a player
	// chooses otherwise.
	//
	// ⛔ NO UI YET. This is the plumbing the preset table needs in order to be
	// reachable at all; the settings row is a menu-lane follow-up (it needs a
	// localized label in two languages and a row band, and both belong to the
	// menu, not here).
	UFUNCTION(BlueprintCallable, Category = "Gameplay")
	void SetDifficultyPreset(EGNDifficulty Difficulty);

	/** The selected preset. An out-of-range ordinal (a config from a newer
	 *  build) is coerced to Normal by the setter, so a reader never has to
	 *  defend against one. */
	UFUNCTION(BlueprintPure, Category = "Gameplay")
	EGNDifficulty GetDifficultyPreset() const { return DifficultyPreset; }

	/** Font/box multiplier for a scale step. Normal is exactly 1.0 - the
	 *  shipped 28 px line - so a machine that has never seen this setting
	 *  renders the subtitles it always rendered. */
	UFUNCTION(BlueprintPure, Category = "Interface")
	static float GetSubtitleScaleMultiplier(EGN_SubtitleScale Scale);

	/** Convenience: the multiplier for the CURRENT value. Plain C++, NOT a
	 *  UFUNCTION: UHT registers reflected functions by name, so a second
	 *  GetSubtitleScaleMultiplier inside one UCLASS is a UHT error even with a
	 *  different signature. The static overload above is the reflected one;
	 *  every caller of this form is C++ (GNSubtitleWidget.cpp:113, tests). */
	float GetSubtitleScaleMultiplier() const { return GetSubtitleScaleMultiplier(SubtitleScale); }

	// --- persisted input remaps ----------------------------------------------
	//
	// The storage side of the controls rebind screen. NONE of these touches the
	// live mapping context: UGNMenuSystem::ApplyRebindsToMappingContext is the
	// single writer, and it must run after a change for the binding to move.
	// Keeping the split here means a test can exercise persistence without a
	// pawn, and a rebind screen can exercise the binding without a save.

	/** All stored remaps, including entries for verbs this build no longer has
	 *  (a stale entry is ignored by the applier rather than deleted, so a
	 *  temporary removal of a verb does not erase a player's choice).
	 *
	 *  Plain C++ rather than a UFUNCTION: UHT does not support a reference
	 *  return type, and a by-value copy of the whole array on every menu refresh
	 *  is the thing this accessor exists to avoid. */
	const TArray<FGNInputRebind>& GetInputRebinds() const { return InputRebinds; }

	/** Store one remap, replacing any existing entry for the same verb.
	 *  Does NOT save; the caller owns when the ini is written. */
	UFUNCTION(BlueprintCallable, Category = "Input")
	void SetInputRebind(FName ActionName, FKey Key);

	/** The stored key for one verb, or false when the player has not changed
	 *  it. An invalid stored key is NOT returned as a binding. */
	UFUNCTION(BlueprintPure, Category = "Input")
	bool FindInputRebind(FName ActionName, FKey& OutKey) const;

	/** Drop every stored remap, returning every verb to its authored default. */
	UFUNCTION(BlueprintCallable, Category = "Input")
	void ClearInputRebinds();

	// --- audio quality tier ---------------------------------------------------
	//
	// ⛔ READ THE EGN_AudioQuality DOC BLOCK BEFORE USING ANY OF THIS. The short
	// version: a SoundWave's codec is decided when the asset is imported and
	// cooked, and UE 5.9 offers NO runtime codec switch. The engine's only
	// public codec setter, USoundWave::SetSoundAssetCompressionType, has its
	// whole body inside #if WITH_EDITOR (SoundWave.cpp:1810-1834 in the 5.9
	// tree, #if at :1810, #endif at :1834) and is an empty function in a
	// shipped build. So a tier
	// selection here is an ASSET SELECTION between two already-imported asset
	// sets, not a cvar write. Everything below is that and nothing more.
	//
	// WHAT THE OWNER MUST DO AT IMPORT/COOK TIME, which is the part that is not
	// code and therefore cannot be done from here:
	//
	//   1. Lossless tier (the default, and what the project already ships):
	//      import each cue with SoundAssetCompressionType = PCM, or leave it on
	//      ProjectDefined and let Config/DefaultEngine.ini:707
	//      DefaultAudioCompressionType=PCM resolve it. PCM is bit-exact.
	//   2. Lossy tier: import the SAME cue a second time, into the lossy content
	//      root (GetLossyAudioRoot()), with SoundAssetCompressionType = OGG and
	//      CompressionQuality = N where N is 1..100 with 100 the BEST quality
	//      (SoundWave.h:427 — 1 is the smallest file, NOT the best quality;
	//      Config/DefaultEngine.ini:686-688 has that backwards and the Config
	//      lane owns the fix). The two tiers must be DIFFERENT ASSETS, because
	//      one asset can only be one codec.
	//   3. Cook both sets into the same build. The engine does this by itself as
	//      long as both asset sets are reachable and referenced; nothing in this
	//      class can substitute for step 2.
	//
	// Until step 2 is done the Lossy row is NOT offered:
	// IsAudioQualitySelectable() returns false for it and the reason is visible
	// to the player through GetUnappliedCVarNames(), so a half-imported tier can
	// never present as a working setting.

	/** Stores the requested tier. Like SetFrameGenMode this is a pure field
	 *  write — it does NOT apply. The tier is carried by the normal settings
	 *  apply, exactly like GI, shadows and AA, so a menu that changes the tier
	 *  and then calls ApplyGraphicsSettings() sees one consistent apply instead
	 *  of a half-applied one. */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void SetAudioQuality(EGN_AudioQuality Quality);

	UFUNCTION(BlueprintPure, Category = "Audio")
	EGN_AudioQuality GetAudioQuality() const { return AudioQuality; }

	/**
	 * The tier the class would actually deliver right now, which is NOT always
	 * the tier that was requested.
	 *
	 * ⚠ THIS IS NOT A PLAIN ECHO, which is the whole point of it. A player who
	 * picked Lossy while no lossy assets are imported gets Lossless here, and the
	 * menu can therefore render what is in effect rather than what was asked
	 * for — the same gap UI_SPEC.md §6.9 asks to be closed, and the same
	 * treatment GetAppliedFrameGenMode() and GetAppliedScalabilityLevel() get.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio")
	EGN_AudioQuality GetAppliedAudioQuality() const;

	/**
	 * Applies the tier, from the settings apply path.
	 *
	 * There is deliberately almost nothing to write here. A codec cannot be
	 * written (see the top of this block), so applying the tier means: validate
	 * that the selected tier is actually deliverable, clear the resolution memo
	 * so the next resolve is honest, and record a refusal if the tier is not
	 * deliverable. What the tier DOES change is which asset
	 * ResolveAudioTierWave() hands back from that point on.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	void ApplyAudioQuality();

	/**
	 * True if a row is one the player may be offered at all. This is the per-row
	 * gate the menu greys with, and it is the ONLY place that decides whether
	 * Lossy is offered, so the row list and the writer cannot drift apart.
	 *
	 * Lossless is always selectable: it is the tier the project already ships
	 * (Config/DefaultEngine.ini:707) and there is nothing to configure, so
	 * there is nothing that could make it unavailable.
	 *
	 * Lossy is selectable only when the asset registry actually holds at least
	 * one USoundWave under the lossy content root. That is a real query, not an
	 * assumption, and it fails CLOSED — an absent registry, an unmounted
	 * content root or an empty folder all report unavailable rather than
	 * offering a row that resolves to nothing.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio")
	bool IsAudioQualitySelectable(EGN_AudioQuality Quality) const;

	/**
	 * ALWAYS false, and that is the feature.
	 *
	 * The menu keys its explanatory line off this predicate: the answer to "can
	 * this menu change the codec of an already-imported SoundWave?" is no, in
	 * UE 5.9, and it will not start being yes. See the EGN_AudioQuality doc
	 * block for the five pieces of engine evidence.
	 *
	 * It is a constant, and it is deliberately exposed as a callable rather than
	 * left as a comment, because a comment is invisible to the menu: a player
	 * looking at a codec dropdown needs the UI to be able to SAY that the
	 * selection picks an asset set rather than re-encoding anything. No English
	 * copy is supplied here on purpose — every menu string in this project is
	 * still [DRAFT] and unapproved (UI_SPEC.md §2), so writing the sentence
	 * would be inventing copy that the UI lane owns. This mirrors
	 * IsAAModeResolutionDriven() exactly.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio")
	bool IsAudioQualityCodecRuntimeSelectable() const { return false; }

	/**
	 * True when the lossy asset set is actually on disk under the lossy content
	 * root. The menu shows its "import-time only" line off the negation of this
	 * and greys the row with IsAudioQualitySelectable().
	 *
	 * ⚠ THIS IS CACHED, NOT LIVE, and the window is one apply: the underlying
	 * check is a recursive asset-registry query, and this is called per cue from
	 * the resolve path, so a live query would walk the content tree once per
	 * ambience bed per frame. The cache is invalidated by ApplyAudioQuality(),
	 * SetAudioQuality() and SetToDefaults() — the three points at which the
	 * answer is allowed to change. That is the same "valid after an apply"
	 * contract bLastApplyVerified() has, and it is stated here so a caller does
	 * not read a one-apply-stale answer as a live one. A player who imports the
	 * lossy set during PIE sees it on the next apply, not before.
	 */
	UFUNCTION(BlueprintPure, Category = "Audio")
	bool IsLossyAudioTierImported() const;

	/** The content root each tier is authored under, so the menu and the
	 *  import tooling read the real folder instead of hardcoding a string that
	 *  can drift from the code. */
	UFUNCTION(BlueprintPure, Category = "Audio")
	static FName GetLosslessAudioRoot() { return LosslessAudioRoot; }
	UFUNCTION(BlueprintPure, Category = "Audio")
	static FName GetLossyAudioRoot() { return LossyAudioRoot; }

	/**
	 * The asset of the CURRENTLY SELECTED tier for a given cue. This is the
	 * function the whole tier exists to feed.
	 *
	 * @param Wave  the cue's SoundWave in whichever tier the caller already
	 *              holds. Its own path says which tier that is.
	 * @return the same cue in the selected tier, or Wave itself when the swap
	 *         is unnecessary or impossible. NEVER null when Wave is non-null:
	 *         degrading to the wave the caller already has is the only safe
	 *         answer, because a null here would silence a cue outright.
	 *
	 * The counterpart path is derived by swapping the tier root, so
	 * /Game/Audio/SFX/foo and /Game/Audio_Lossy/SFX/foo are the same cue in the
	 * two tiers. A missing counterpart is not an error the caller has to handle:
	 * it is recorded once, reported through GetUnappliedCVarNames(), and the
	 * caller's own wave is returned.
	 *
	 * Loading is LAZY and cached by the engine's package system
	 * (USoundWave is meta LoadBehavior = "LazyOnDemand", SoundWave.h:420), so
	 * resolving a tier costs one load the first time and a lookup afterwards.
	 * Nothing is ever re-imported, re-cooked or reloaded: that is what "applies
	 * at runtime without a full reload" can honestly mean for a codec.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	USoundWave* ResolveAudioTierWave(USoundWave* Wave);

	/**
	 * Records that one cue could not be moved into the selected tier, and
	 * surfaces it through the existing refusal channel.
	 *
	 * ONCE per package, because a caller that resolves every frame must not
	 * make this log a warning every frame — and because a genuine defect that
	 * repeats sixty times a second is a defect nobody reads.
	 *
	 * ⛔ TIMING, stated because the old wording promised delivery it did not
	 * have: a miss happens on the PLAYBACK path, outside any apply pass, and
	 * the apply pass's staging array is reset at the next pass's start. Calling
	 * GNNoteUnapplied here therefore lost the entry before anything could
	 * publish it. The name is now queued in the out-of-pass list, which the
	 * NEXT settings apply seeds into its own verification pass — so the menu's
	 * existing "requested but not applied" line reports the audio tier exactly
	 * as it reports a cvar a stronger source owns, one apply later than the
	 * click that caused it. There is no new reporting channel and no new UI
	 * concept.
	 *
	 * @param PackagePath the cue that stayed on its own asset, for the log line.
	 * @param Reason      why, in the log line's own words — the difference
	 *                    between "not under either content root" and "no asset
	 *                    at /Game/Audio_Lossy/..." is the difference between a
	 *                    content placement mistake and an unfinished import.
	 */
	void NoteAudioTierMiss(const FString& PackagePath, const FString& Reason);

	/**
	 * Puts the selected tier's asset onto a live audio component.
	 *
	 * This is the runtime swap, and it is UAudioComponent::SetSound
	 * (Components/AudioComponent.h:489, body AudioComponent.cpp:362-387): it
	 * stops the current sound, assigns the new one, and re-plays if it was
	 * playing (:383-386).
	 *
	 * ⚠ TWO LIMITATIONS, both of them the engine's and neither fixable here.
	 * Say them out loud rather than let a caller assume otherwise:
	 *
	 *  * IT RESTARTS THE CUE FROM ITS BEGINNING. SetSound re-plays with
	 *    UAudioComponent::Play() and NO StartTime (AudioComponent.cpp:385), and
	 *    UAudioComponent has no playback-position getter in 5.8.3 — Play(float
	 *    StartTime) exists at :499 but nothing reads the current time to feed it
	 *    — so a position-preserving mid-cue retarget is not expressible through
	 *    the public API. THE CORRECT USE IS THEREFORE TO CALL THIS BEFORE
	 *    Play(), or to accept the restart. For a horror game the ambience beds
	 *    are long, so the menu should describe this as applying to cues started
	 *    from now on rather than promising a seamless switch.
	 *  * IT IS NOT A SWAP ON A MULTI-INSTANCE COMPONENT. SetSound only stops the
	 *    outgoing sound when bCanPlayMultipleInstances is false
	 *    (AudioComponent.cpp:370-373), so on a component with "Play Multiple
	 *    Instances" enabled the old instance keeps playing and the new one
	 *    layers on top of it. The bit is a UPROPERTY the engine never touches
	 *    from outside AudioComponent.cpp, so it is not read here; this function
	 *    reports the call as successful and the caller owns the component mode.
	 *
	 * @return false only when it could not do the work at all — a null
	 *         component, or a wave that is already in the selected tier (nothing
	 *         to swap, which is not a failure). A tier whose assets are missing
	 *         returns true and changes nothing, having been reported through
	 *         GetUnappliedCVarNames(); that keeps "the tier you picked" and "the
	 *         asset you are hearing" from being silently different.
	 */
	UFUNCTION(BlueprintCallable, Category = "Audio")
	bool ApplyAudioQualityToComponent(UAudioComponent* Component, USoundWave* Wave);

	// --- calibration session (transient, never persisted) ---
	bool bHDROutputCalibrationOpen = false;
	int32 SavedHDROutputNits = 0;
	float SavedHDRPaperWhiteNits = 0.0f;
	float SavedHDRUINits = 0.0f;
	bool bSavedHDROutputEnabled = false;
	bool bSavedHDRUISeparate = false;
	// The step cursor. Transient for the reason bHDROutputCalibrationOpen is: a
	// launch must not resume a walkthrough the player never finished, and a
	// half-finished set of nits values is worse than the last committed ones.
	// Reset by BeginHDROutputCalibration, RevertHDROutputCalibration and
	// SetToDefaults, and by nothing else.
	EGN_HDRCalibStep HDROutputCalibrationStep = EGN_HDRCalibStep::Idle;

	// --- DLSS surface ownership (PERSISTED, and that is the D9 fix) ----------
	// ⛔ THIS FLAG IS BOTH THE WHO-DLSS-PRECEDENCE FIX AND THE LAUNCH-APPLY
	// CONTRACT. Read it before touching the AA or DLSS cvars.
	//
	// THE MECHANISM. Config/DefaultEngine.ini expresses the project's shipped
	// DLSS default (r.NGX.DLSS.Enable=1, .Preset=12, r.NGX.DLSSRR.Preset=6,
	// r.NGX.DLSS.DenoiserMode=1, .BuiltInDenoiserOverride=0) in [SystemSettings],
	// which SystemSettings.cpp:80 writes at ECVF_SetBySystemSettingsIni (0x05).
	// A user preference belongs at ECVF_SetByGameSetting (0x03), and 0x03 < 0x05,
	// so every write this class made to those cvars was refused. Measured, not
	// assumed — NightWithGrandpa.log:2525:
	//   GN settings: 'r.NGX.DLSS.Preset' did not take - requested 0, effective 12
	// and the same class of refusal is why selecting TSR could not switch DLSS
	// off at 0x03. Full audit in _staging/build/DLSS_PRECEDENCE.md.
	//
	// ⛔ WHY IT IS NOW A Config PROPERTY (it used to be transient, and that was
	// the launch-apply defect). Because it did not survive a restart, every
	// launch began with the ini in sole charge: a player who had chosen TSR got
	// the ini's DLSS on the next boot while the menu still displayed TSR, and a
	// fresh profile got the opposite — SetToDefaults() latched the flag inside
	// ValidateSettings, so the outer apply escalated TSR over the shipped DLSS
	// default. Both failure modes are the same sentence: the persisted choice
	// and the runtime did not agree. Persisting the flag gives the class one
	// unambiguous owner per launch:
	//
	//   false (config owns)  — nobody has chosen: the ini's DLSS default is
	//                          authoritative, ApplyGraphicsSettings writes
	//                          NOTHING to the AA/DLSS cvars, and it reconciles
	//                          AAMode / bRayReconstruction FROM the live cvars
	//                          so the menu can only show what runs.
	//   true  (player owns)  — the class is the authority: every apply writes
	//                          r.AntiAliasingMethod, r.NGX.DLSS.Enable, .Preset
	//                          and .DenoiserMode at ECVF_SetByCode (0x0E), and
	//                          the persisted fields are what the runtime holds.
	//
	// ⛔ ONE EXCEPTION, AND IT IS THE ENGINE'S BOOT ORDER, NOT A CHOICE: the
	// engine's only boot apply (GameEngine.cpp:1252-1253) runs before the
	// PostEngineInit module phase that registers r.NGX.DLSS.* (DLSS.uplugin:31,
	// LaunchEngineLoop.cpp:5005), so at that moment the probe answers false and
	// the cvars do not exist. Every branch above is therefore gated on
	// GIsRunning (ApplyGraphicsSettings, bDLSSProbeTrustworthy); the boot apply
	// leaves the surface exactly as loaded, logs `settings AA deferred …`, and
	// PostInitProperties' FCoreDelegates::OnFEngineLoopInitComplete hook runs
	// the real apply once all module phases are complete. Both bullets describe
	// that post-module apply.
	//
	// Set true by SetAAMode and SetRayReconstruction — the two places a player
	// states an intent — and, MID-SESSION ONLY, by SetToDefaults. ⛔ BUG-1: THE
	// TWO CALLERS OF SetToDefaults NEED OPPOSITE THINGS, and the latch used to
	// serve only one of them.
	//
	//   * The engine's boot construction (UnrealEngine.cpp:17353-17355) calls
	//     SetToDefaults() on a brand-new object BEFORE LoadSettings() on EVERY
	//     profile, fresh or upgraded. Claiming the surface there meant an ini
	//     with no bGNDLSSSurfaceOwned key loaded as player-owned — the exact
	//     opposite of what this block promised — and the owner branch then
	//     applied whatever stale AA row that ini carried.
	//   * A menu "Restore Defaults" runs mid-session and MUST claim it. The ini
	//     is read at boot and never re-asserts, so a player who chose TSR
	//     earlier in the session has 0x0E writes on those cvars, and a reset
	//     that left the latch false would show the DLSS row over a renderer
	//     still running TSR.
	//
	// GIsRunning is the boundary, and it is the same one ApplyGraphicsSettings
	// uses for the DLSS probe: it is still false inside `GEngine->Init`
	// (LaunchEngineLoop.cpp:5068 sets it after every module phase) and true for
	// every menu action. SetToDefaults therefore latches only when GIsRunning;
	// at boot it leaves the flag false and LoadConfig decides.
	//
	// The reset still states the SHIPPED default unconditionally — the DLSS row
	// with RR on, matching Config/DefaultEngine.ini — and does NOT probe: a
	// reset can land before the PostEngineInit module phase has registered
	// r.NGX.DLSS.*, where the probe is false on every machine and a TSR result
	// would override the ini on the very machines that ship DLSS. The RV02-01
	// defect was that the OLD hardcoded default (TSR, DLSS off) was what got
	// owned on a fresh profile; it was the value, not the latch.
	//
	// ⛔ AND A PERSISTED `true` IS NOT PROOF OF INTENT BY ITSELF. The build that
	// shipped before this fix wrote this flag — and the fields above it — from
	// SetToDefaults on every boot and then SaveConfig'd the whole section
	// (ApplyGraphicsSettings), so every profile that ever ran it holds `true`
	// with no player action behind it. GNDLSSOwnershipSchema below is the
	// marker that separates that boot default from a player's choice: ownership
	// is honoured only when the schema is current. The first apply of this
	// build clears an unbacked `true` and logs it, and its own SaveConfig
	// rewrites the section, so the disk heals as well.
	//
	// What remains true of the old text: a pre-fix ini with no ownership key at
	// all loads config-owned, and the post-module apply reconciles the fields to
	// the live cvars, so the menu tells the truth even though a pre-fix menu
	// choice cannot be recovered.
	UPROPERTY(Config, EditAnywhere, Category = "Graphics|NVIDIA")
	bool bGNDLSSSurfaceOwned = false;

	/** Provenance marker for bGNDLSSSurfaceOwned. 0 = the flag was NOT written by
	 *  a player action under this schema (a pre-fix profile, or a boot-time
	 *  default), so it is not honoured and the surface is config-owned. 1 = a
	 *  player action latched ownership: SetAAMode, SetRayReconstruction, or a
	 *  mid-session SetToDefaults (Restore Defaults).
	 *
	 *  It exists because the pre-fix build wrote bGNDLSSSurfaceOwned=true from
	 *  SetToDefaults on every boot, so a persisted `true` cannot by itself
	 *  distinguish a player's choice from that boot default. Bump this value
	 *  only when the persisted fields' meaning changes again; an older value
	 *  then demotes the flag exactly as 0 does today.
	 *
	 *  Deliberately not Blueprint-exposed: bookkeeping, not a setting. */
	UPROPERTY(Config)
	int32 GNDLSSOwnershipSchema = 0;

	/** The schema value a player action writes. See GNDLSSOwnershipSchema. */
	static constexpr int32 GNDLSSOwnershipSchemaCurrent = 1;

	/** Which of the two shared-backend Lumen rows the player chose LAST.
	 *  Transient by design: at boot nobody has chosen, and the documented
	 *  resolution — hardware whenever any row requests it — holds.
	 *
	 *  UE 5.9 registers ONE r.Lumen.HardwareRayTracing for GI and reflections
	 *  (LumenHardwareRayTracingCommon.cpp:18-31), so GIMode=LumenSW together
	 *  with ReflectionsMode=RayTraced is not representable. Without this flag
	 *  the two writers fight inside one apply and the later arm silently wins,
	 *  which is how the persisted GIMode ended up saying LumenSW while the cvar
	 *  held 1 and the menu row was a lie. SetGIMode sets it true,
	 *  SetReflectionsMode sets it false; ApplyGraphicsSettings reconciles the
	 *  losing field and logs the coercion. */
	bool bGILumenBackendChosen = false;

	/** The same handover, for r.Nanite, and it exists because r.Nanite is
	 *  ECVF_Scalability (0x02) while [SystemSettings] and device profiles sit at
	 *  0x05 and above. Set true by SetNaniteEnabled only.
	 *
	 *  A separate flag from bGNDLSSSurfaceOwned rather than a shared one,
	 *  because the hazards are unrelated: Nanite has nothing to do with DLSS, and
	 *  coupling them would let choosing an AA row escalate the Nanite write (and
	 *  switching Nanite escalate the DLSS one).
	 *
	 *  Deliberately NOT a UPROPERTY, unlike bGNDLSSSurfaceOwned: Nanite has no
	 *  launch-apply defect of its own to fix, and a launch must start with the
	 *  project default in force, so a player who never opens the menu cannot
	 *  inherit a stale 0x0E write from a previous session. */
	bool bGNNaniteSurfaceOwned = false;

	// --- nits clamp policy (compile-time constants, deliberately not config:
	// --- these are correctness bounds, not player preferences) ---
	//
	// ⛔ MinPeakNits / MaxPeakNits WERE 300 / 4000 AND WERE REFUTED. The value
	// 4000 does not exist in this engine generation: r.HDR.Display.OutputDevice's
	// own table (RenderCore.cpp:342-356) offers 0 sRGB, 1 Rec709, 2 explicit gamma,
	// 3 ACES-1000-nit PQ, 4 ACES-2000-nit PQ, 5 ACES-1000-nit ScRGB, 6
	// ACES-2000-nit ScRGB, 7 Linear EXR, 8 linear no tone curve, 9 linear with
	// tone curve — and the only PQ output nit values anywhere in it are 1000 and
	// 2000. A 4000-nit "setting" is a label on a frame the renderer cannot encode,
	// and 600/1400 are equally fictional. The plan's 300-4000 slider was therefore
	// not a range this engine could honour at all, and the constant has been
	// narrowed to the two stops that exist rather than left as a promise.
	//
	// The names are unchanged and the accessors above still return them, so
	// GNNitCalibration.cpp:873 and :1156 — which build the widget's peak clamp from
	// GetMinPeakNits() / GetMaxPeakNits() — pick the corrected range up with no
	// edit to that file. That is the reason the constants were narrowed in place
	// instead of being replaced by a new pair: a second pair would have left the
	// widget clamping to 300..4000 and this class clamping to 1000..2000, and the
	// two would disagree at runtime with nothing logging it.
	//
	// 1000 is also the engine's own default for EnableHDRDisplayOutput's second
	// argument (GameUserSettings.h:391) and the value D3D12 assumes when DXGI
	// reports no MaxLuminance (WindowsD3D12Device.cpp:610-612), so the low stop
	// costs nothing and the high stop is the largest realisable one.
	static constexpr int32 MinPeakNits = 1000;
	static constexpr int32 MaxPeakNits = 2000;
	// ⚠ UNCHANGED, AND STILL CORRECT, unlike the peak pair above. 100..400 nits
	// brackets BT.2408 reference white (203) with room either side, and 100 is not
	// arbitrary — it is BT.1886 SDR monitor white, the same number the engine
	// reports for a display with no HDR (UnrealClient.h:82). Do not "align" these
	// to the peak stops.
	static constexpr float MinPaperWhiteNits = 100.0f;
	static constexpr float MaxPaperWhiteNits = 400.0f;
};
