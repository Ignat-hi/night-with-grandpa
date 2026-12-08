// Night with Grandpa — player character implementation.

#include "GNCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Math/RotationMatrix.h"
#include "GameFramework/PlayerController.h"
#include "GNAudioDirector.h"
#include "GNMenuSystem.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"
#include "Hide/GNHideVolume.h"
#include "Narrative/GNNoteActor.h" // TryInteract / GetNearestNoteInRange / RegisterNoteActor
#include "Hide/GNPuddleVolume.h"
#include "Perception/AISense_Hearing.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
// Complete types the non-unity build needs: ULocalPlayer::GetSubsystem at :413,
// UGameInstance::GetSubsystem at :927. Unity blobs included both for this file.
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"

// Stable, greppable band name, and the same construction — with the same
// reason — as GNThreatStateName in GNThreat.cpp: UEnum::GetValueAsString
// resolves StaticEnum<EGNBatteryBand>(), which does not link in this module. A
// hand-rolled table also pins one fixed string per band for the PIE evidence,
// so a UHT rename of the enumerator cannot silently rewrite what
// `grep "\[GNLog\] flashlight"` returns from last night's log.
static const TCHAR* GNBatteryBandName(EGNBatteryBand Band)
{
	switch (Band)
	{
	case EGNBatteryBand::Full:     return TEXT("full");
	case EGNBatteryBand::Low:      return TEXT("low");
	case EGNBatteryBand::Critical: return TEXT("critical");
	case EGNBatteryBand::Empty:    return TEXT("empty");
	default:                       return TEXT("unknown");
	}
}

AGNCharacter::AGNCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// Boy height. Small capsule, low camera.
	GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(0.0f, 0.0f, 58.0f));
	FirstPersonCamera->bUsePawnControlRotation = true;
	FirstPersonCamera->PostProcessSettings.bOverride_MotionBlurAmount = true;
	FirstPersonCamera->PostProcessSettings.MotionBlurAmount = 0.2f;

	Flashlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flashlight"));
	Flashlight->SetupAttachment(FirstPersonCamera);
	Flashlight->SetRelativeLocation(FVector(18.0f, 12.0f, -6.0f));
	// Toggled at runtime; off at start of the night.
	Flashlight->SetIntensity(0.0f);
	Flashlight->SetAttenuationRadius(2800.0f);
	Flashlight->SetInnerConeAngle(7.0f);
	Flashlight->SetOuterConeAngle(13.5f);
	Flashlight->SetCastShadows(true);

	// Soft kid walk speed. Sprint is not part of this game's vocabulary — that
	// rule governs the base СЛУШАЙ -> ДВИГАЙСЯ -> ОБОРОНЯЙСЯ loop. GDD §12
	// ("стамина-спринт (Shift только в chase)") carves out exactly one
	// exception, the chases, and it is gated on bChaseGateOpen in UpdateSprint,
	// which AGrandpaNightGameMode is the only thing allowed to open. Do not
	// turn this into a general sprint.
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->MaxWalkSpeedCrouched = 110.0f;

	// --- CROUCH IS THE PAWN'S ONLY STEALTH VERB, AND IT WAS DEAD ON ARRIVAL ---
	//
	// A live PIE night under the then-shipped 360 s clock logged, verbatim:
	//   "GNCharacter_0 is trying to crouch, but crouching is disabled on this
	//    character! (check CharacterMovement NavAgentSettings)"
	// and `gait=crouch loudness=0.2475` occurred zero times. The log line is
	// Character.cpp:480, which fires only when `!CanEverCrouch()`.
	//
	// The chain, from the engine source:
	//   Character.cpp:466   ACharacter::CanCrouch() requires
	//                       CharacterMovement->CanEverCrouch().
	//   NavMovementInterface.h:149  CanEverCrouch() returns
	//                       GetNavAgentPropertiesRef().bCanCrouch.
	//   NavMovementComponent.h:151/153  GetNavAgentPropertiesRef() returns the
	//                       component's OWN NavAgentProps member.
	//   NavigationTypes.h:405  FMovementProperties() initialises bCanCrouch to
	//                       FALSE.
	//
	// So it was false by engine default and nothing in this module set it.
	//
	// ⛔ NOT THE INI. Config/DefaultEngine.ini:896 carries `bCanCrouch=False`, but
	// that is inside `+SupportedAgents=(...)` on
	// [/Script/NavigationSystem.NavigationSystemV1] - the FNavDataConfig agent list
	// the RECAST NAVMESH is built for. It is a different struct from the movement
	// component's FNavAgentProperties and a different property path: the component's
	// NavAgentProps is declared UPROPERTY(EditAnywhere, BlueprintReadWrite) at
	// NavMovementComponent.h:60, with NO `config` specifier, so no value in
	// DefaultEngine.ini can reach it. Editing that ini line would have looked like
	// the fix and changed nothing. Hence C++.
	//
	// CONSEQUENCE, and it is the reason this is not cosmetic: at the time this
	// line was written the header recorded that the HideVolume did not exist yet
	// (on JumpAction) and that cover/hide was a reserved verb with no action
	// behind it (on SetPeeking, then as `E` / GNIA_Interact). Crouch was
	// therefore the ONLY way to move quietly, and with bCanCrouch false the
	// crouch half of the sound table (0.2475, below StalkHearingThreshold) was
	// unreachable - the whole loudness gradient collapsed to walk-or-get-seen.
	// Both verbs are built now (GNIA_Hide on E, GNIA_Interact on R); this line
	// stands on its own reason - the crouch noise row is design, not a stand-in.
	GetCharacterMovement()->NavAgentProps.bCanCrouch = true;

	// --- Jump / fall (GDD.md:232 «прыгает по настилам», «падение = смерть») ---
	//
	// This used to be JumpZVelocity = 0, AirControl = 0, bCanWalkOffLedges =
	// false. All three together meant the pawn could not leave Z at all and
	// could not step off an edge either, so every gap in the Tower blockout was
	// a hard wall rather than a soft-lock.
	//
	// Gravity is 980 cm/s^2 downward. It is NOT set in this project's
	// Config/DefaultEngine.ini — I checked; the file has no DefaultGravityZ key
	// at all. The value is inherited from the engine's own
	// Engine/Config/BaseEngine.ini:3407 (DefaultGravityZ=-980.0), which is the
	// same number, so the derivation below holds. [PROPOSED] JumpZVelocity.
	//
	// Ballistic airtime T = 2*v0/g, apex h = v0^2/(2g), horizontal reach =
	// T * horizontal speed. Speeds are WalkSpeed 240 and SprintSpeed 400 above.
	//
	//   v0=420 (engine default) T=0.857  walk 206 cm  sprint 343 cm
	//   v0=450 (GAMEPLAY_LOOP.md §6.3 B) T=0.918  walk 220 cm  sprint 367 cm
	//   v0=480 (chosen)                  T=0.980  walk 235 cm  sprint 392 cm
	//
	// 480 and not 450, on two constraints from
	// LEVELS_TOWER_HOMEDAWN_SPEC.md §3.2 that pull in opposite directions:
	//
	//   :400 "Spec the gaps at <= 2.2 m so a jump is a real but not desperate
	//         act"  -> the 2.2 m gap must clear at a WALK.
	//   :400 "make ONE gap per route exceed standing jump range so the player
	//         must find a ladder", and :158 sizes the Z7 window at a 2.4 m gap
	//         -> the 2.4 m gap must NOT clear at a walk.
	//
	// At 450 a walk jump covers 220.4 cm against a 220 cm gap: 0.4 cm of margin,
	// which is not a jump, it is a coin toss — and it collapses the ladder gate,
	// because the 2.2 m gap would be as unclearable as the 2.4 m one and the
	// level loses its two-route design. At 480 a walk covers 235.1 cm: 15 cm of
	// margin on the 2.2 m gap, and still 5 cm short of the 2.4 m gap, so both
	// constraints hold at once. 480 dominates 450; that is the whole argument.
	//
	// These reaches are lower bounds. AirControl is 0.30, so the player keeps
	// accelerating horizontally in flight and typically beats them. The 2.4 m
	// gate therefore depends on the player not sprinting across it — which holds
	// in practice because sprint is gated on bChaseGateOpen (GDD §12), and on
	// traversal the player is at 240. UNVERIFIED in PIE; both numbers want a
	// measured confirmation on the real blockout.
	GetCharacterMovement()->JumpZVelocity = 480.0f;

	// Air control makes the arc aimable, which is what the level spec assumes
	// when it calls the gaps "aimed jumps across decking". The honest cost is
	// that a mistimed jump becomes rescuable, which softens the fall-death —
	// countered by the geometry being unforgiving, not the arc, per
	// GAMEPLAY_LOOP.md §6.3 option B. Engine default is 0.05, i.e. effectively
	// none. [PROPOSED]
	GetCharacterMovement()->AirControl = 0.30f;

	// Falls have to be possible for "падение = смерть" to be reachable by
	// walking, and the engine default is already true. [PROPOSED]
	GetCharacterMovement()->bCanWalkOffLedges = true;

	bUseControllerRotationYaw = true;

	// Must precede SetupPlayerInputComponent, which runs after the constructor
	// but before BeginPlay. See the ordering contract in the implementation.
	InitializeInputBootstrap();
}

void AGNCharacter::InitializeInputBootstrap()
{
	// --- Self-contained Enhanced Input bootstrap, step 1 of 2 ---
	//
	// ORDERING CONTRACT. This used to live in BeginPlay, which made input
	// impossible. The engine calls, in sequence:
	//
	//   Constructor
	//     -> PawnClientRestart          (possesses the pawn)
	//        -> SetupPlayerInputComponent   <-- BindAction() calls happen here
	//     -> BeginPlay
	//
	// Creating the actions in BeginPlay therefore meant every pointer was still
	// nullptr when SetupPlayerInputComponent bound them, so all 7 bindings were
	// registered against null and no key ever reached HandleMove/HandleLook/etc.
	// Nothing re-bound afterwards, and PawnClientRestart runs *before* BeginPlay
	// so it could not rescue it either. Symptom: the pawn is immovable in PIE
	// even though EnhancedInput is correctly wired in DefaultInput.ini.
	//
	// Fix: create the assets here, in the constructor, so they exist before any
	// binding can reference them. AddMappingContext still cannot move here
	// because it needs a LocalPlayer, which does not exist until BeginPlay --
	// that half stays put (see step 2).
	//
	// MUST use ObjectInitializer.CreateDefaultSubobject, NOT NewObject. NewObject
	// with an empty name inside a UObject-derived constructor is a hard fatal in
	// UE 5.8 (UObjectGlobals.cpp:4880, "NewObject with empty name can't be used
	// to create default subobjects ... Use ObjectInitializer.CreateDefaultSubobject
	// instead") and it takes the editor down at startup. Named subobjects are also
	// what makes these survive as real subobjects rather than orphans.
	//
	// THE CONTEXT IS ALWAYS BUILT HERE. This used to open with
	// `if (DefaultMappingContext) { return; }`, and that branch was dead: this
	// runs from the constructor, where DefaultMappingContext is always null (its
	// native default - Blueprint class defaults are applied after the native
	// constructor), and no C++ subclass sets it first. A Blueprint that assigned
	// one would have overwritten it AFTER SetupPlayerInputComponent had already
	// bound these runtime actions, i.e. dead bindings rather than a working
	// override, so there was no override path to preserve. Removed rather than
	// left as a comment claiming a feature that cannot exist.
	UInputMappingContext* IMC = CreateDefaultSubobject<UInputMappingContext>(TEXT("GNRuntimeIMC"));

	auto MakeAction = [this](const TCHAR* Name, EInputActionValueType ValueType) -> UInputAction*
	{
		UInputAction* Action = CreateDefaultSubobject<UInputAction>(Name);
		Action->ValueType = ValueType;
		return Action;
	};

	MoveAction = MakeAction(TEXT("GNIA_Move"), EInputActionValueType::Axis2D);
	LookAction = MakeAction(TEXT("GNIA_Look"), EInputActionValueType::Axis2D);
	FlashlightAction = MakeAction(TEXT("GNIA_Flashlight"), EInputActionValueType::Boolean);
	ListenAction = MakeAction(TEXT("GNIA_Listen"), EInputActionValueType::Boolean);
	PeekAction = MakeAction(TEXT("GNIA_Peek"), EInputActionValueType::Boolean);
	HideAction = MakeAction(TEXT("GNIA_Hide"), EInputActionValueType::Boolean);
	// The tenth gameplay verb. See the header's InteractAction block for the key
	// measurement: R is bound to nothing else in the live table.
	InteractAction = MakeAction(TEXT("GNIA_Interact"), EInputActionValueType::Boolean);
	CrouchAction = MakeAction(TEXT("GNIA_Crouch"), EInputActionValueType::Boolean);
	SprintAction = MakeAction(TEXT("GNIA_Sprint"), EInputActionValueType::Boolean);
	JumpAction = MakeAction(TEXT("GNIA_Jump"), EInputActionValueType::Boolean);

	// W/S/A/D AND the arrows, one mapping per key, each carrying its own sign and
	// axis.
	//
	// WHY THE MODIFIERS ARE NOT OPTIONAL. A key mapped to an Axis2D action with NO
	// modifiers emits (1, 0) - the key is a button, not an axis. The previous loop
	// mapped all eight keys bare, so W, A, S, D, Up, Down, Left and Right were
	// LITERALLY THE SAME INPUT: "push along +X". That is half of the 2026-11-01
	// playtest report ("any movement key moves you the same way"), and it cannot be
	// repaired in HandleMove, because by the time the handler runs the two
	// directions have already collapsed into one value.
	//
	// Swizzle YXZ moves a key's 1 onto Y, so W/S live on the forward axis; Negate
	// flips it for S and A. Enhanced Input sums the per-key values of one action,
	// which is what makes W+D a diagonal rather than a race.
	//
	// The modifier objects MUST be CreateDefaultSubobject: this runs inside the
	// constructor, where an empty-named NewObject is a hard fatal (see the ordering
	// note above).
	auto MapMoveKey = [this, IMC](const FKey& Key, bool bNegate, bool bSwizzleToY)
	{
		FEnhancedActionKeyMapping& Mapping = IMC->MapKey(MoveAction, Key);

		if (bSwizzleToY)
		{
			// (1,0,0) -> (0,1,0).
			UInputModifierSwizzleAxis* Swizzle = CreateDefaultSubobject<UInputModifierSwizzleAxis>(
				*FString::Printf(TEXT("GNMoveSwizzle_%s"), *Key.ToString()));
			Swizzle->Order = EInputAxisSwizzle::YXZ;
			Mapping.Modifiers.Add(Swizzle);
		}

		if (bNegate)
		{
			UInputModifierNegate* Negate = CreateDefaultSubobject<UInputModifierNegate>(
				*FString::Printf(TEXT("GNMoveNegate_%s"), *Key.ToString()));
			Mapping.Modifiers.Add(Negate);
		}
	};

	MapMoveKey(EKeys::W,     /*bNegate*/ false, /*bSwizzleToY*/ true);
	MapMoveKey(EKeys::S,     /*bNegate*/ true,  /*bSwizzleToY*/ true);
	MapMoveKey(EKeys::A,     /*bNegate*/ true,  /*bSwizzleToY*/ false);
	MapMoveKey(EKeys::D,     /*bNegate*/ false, /*bSwizzleToY*/ false);
	MapMoveKey(EKeys::Up,    /*bNegate*/ false, /*bSwizzleToY*/ true);
	MapMoveKey(EKeys::Down,  /*bNegate*/ true,  /*bSwizzleToY*/ true);
	MapMoveKey(EKeys::Left,  /*bNegate*/ true,  /*bSwizzleToY*/ false);
	MapMoveKey(EKeys::Right, /*bNegate*/ false, /*bSwizzleToY*/ false);
	// ONE mapping, not three. Mouse2D is the engine's PAIRED axis: UPlayerInput
	// copies MouseX's delta into its X and MouseY's into its Y (PlayerInput.cpp
	// :348-357), so a single Mouse2D mapping already carries both axes.
	//
	// ⛔ MouseX and MouseY were ALSO mapped to this action until 2026-12-06, and
	// that was a real defect, not a redundancy: a 1D key stores its delta in the
	// raw value's X component, and Enhanced Input merges several mappings of one
	// action per component with TakeHighestAbsoluteValue. A pure vertical move
	// (dx=0, dy=10) therefore arrived as (10,10), and HandleLook added dy to YAW
	// as well as pitch - every look up or down turned the player sideways. Recorded
	// as history rather than deleted: it is the shape a future "add the missing
	// axis" edit would naturally reintroduce.
	IMC->MapKey(LookAction, EKeys::Mouse2D);
	IMC->MapKey(FlashlightAction, EKeys::F);
	IMC->MapKey(ListenAction, EKeys::LeftControl);
	// Peek. The 9th action, and the only MapKey here for a verb that had a full
	// implementation, six tests, an FOV offset and a camera move — and no way in.
	//
	// Q, not E: README §3 reserves E for "укрытие / задержать дыхание" (cover /
	// hold-breath). That row is struck through because the verb is unbuilt, not
	// because it is abandoned, so taking E would spend a key a future verb is
	// already holding. Q is bound to nothing and appears nowhere in the project.
	IMC->MapKey(PeekAction, EKeys::Q);
	// E, the reserved key, finally spent. GDD.md:92 «Укрытия (E)»; the volume
	// that makes it mean something is AGNHideVolume (Hide/GNHideVolume.h) and
	// Space inside it is breath instead of jump (HandleJumpStart). This is the
	// 17th MapKey entry.
	IMC->MapKey(HideAction, EKeys::E);
	// R, the read verb. This is the 18th MapKey entry, and the key is free:
	// nothing in the live table above binds R, README §3's only reservation was
	// E (spent on Hide two lines up), and R is the conventional read key. The
	// note actor reads this same binding back through GetInteractKey() so its
	// prompt cannot name a different key than the pawn listens for.
	IMC->MapKey(InteractAction, GetInteractKey());
	IMC->MapKey(CrouchAction, EKeys::C);
	// GDD §2.2 / §12: Shift. Bound here so the chase sprint is testable
	// before todo #0 lands real IMC assets.
	IMC->MapKey(SprintAction, EKeys::LeftShift);
	// GDD.md:232 «прыгает по настилам». This is the 7th action — the set was
	// F / Ctrl / C / Shift with no jump key at all, which was survivable only
	// because JumpZVelocity was 0.
	IMC->MapKey(JumpAction, EKeys::SpaceBar);

	// The 8th action: Esc, the pause menu. It is the one action whose key is not
	// gameplay, and the one that most obviously has to exist - UI_SPEC.md §5
	// specifies a Pause screen and there was previously no way to reach any menu
	// mid-night at all.
	MenuAction = MakeAction(TEXT("GNIA_Menu"), EInputActionValueType::Boolean);
	IMC->MapKey(MenuAction, EKeys::Escape);

	DefaultMappingContext = IMC;
}

FKey AGNCharacter::GetInteractKey()
{
	// ONE owner of the key. The MapKey above and AGNNoteActor::GetPromptText
	// both read this, so "Read (R)" on screen and the key the pawn listens for
	// are the same fact; a second literal is how a prompt starts lying.
	return EKeys::R;
}

const TArray<FGNControlLegendRow>& AGNCharacter::ControlLegend()
{
	// ? THIS TABLE IS THE SETTINGS SCREEN'S ONLY SOURCE, AND IT SITS UNDER THE
	// MapKey CALLS ABOVE ON PURPOSE. Two copies of the key list - one that binds
	// and one that prints - is the classic "the help screen lies" defect, and it
	// is invisible until a player presses a key that is not on the screen.
	// NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings walks the
	// mapping context the constructor above actually built and compares it to
	// MappedKeys here, so the two cannot drift without a red test.
	//
	// Each row also carries ActionName, the same "GNIA_..." name its MakeAction
	// call above passes. That is the identity the test pairs each row's keys with,
	// and it is not decoration: the old comparison was a set of keys, which cannot
	// tell the crouch line from the sprint line, so swapping their MappedKeys left
	// it green (M4).
	//
	// Keys is the key CAP, not the verb: "Ctrl" and "Shift" rather than
	// "LeftControl" and "LeftShift", because a player reads a keyboard, not an
	// FKey enum. The FKey truth lives in MappedKeys.
	//
	// Order is reading order, most-used first: a player who reads one line reads
	// "move".
	static const TArray<FGNControlLegendRow> Rows = []()
	{
		TArray<FGNControlLegendRow> Out;
		// (the input action it describes, caps, the same caps in Russian or
		// nullptr, the verb in both languages, and the FKeys). The action name is
		// the one its MakeAction call in the constructor above uses, so the row
		// says whose keys these are and the test can compare them to THAT action
		// rather than to the union of every key the legend claims.
		// KeysRu is nullptr for every label that is a key CAP - "F" is "F" in
		// both languages - and carries a word only where the label IS a word:
		// "arrows" and "mouse" were the two English words that shipped on a
		// Russian page in the first frame of this section.
		auto Add = [&Out](const TCHAR* ActionName, const TCHAR* Keys, const TCHAR* KeysRu,
			const TCHAR* VerbRu, const TCHAR* VerbEn, TArray<FKey> BoundKeys)
		{
			FGNControlLegendRow Row;
			Row.ActionName = ActionName;
			Row.Keys = Keys;
			Row.KeysRu = (KeysRu != nullptr) ? KeysRu : TEXT("");
			Row.VerbRu = VerbRu;
			Row.VerbEn = VerbEn;
			Row.MappedKeys = MoveTemp(BoundKeys);
			Out.Add(MoveTemp(Row));
		};

		// The arrows are the same verb and the same eight mappings as WASD
		// (:271-278). One line, because they are one verb to the player.
		Add(TEXT("GNIA_Move"), TEXT("W A S D / arrows"), TEXT("W A S D / стрелки"), TEXT("идти"), TEXT("move"),
			{ EKeys::W, EKeys::S, EKeys::A, EKeys::D,
			  EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right });
		// Look is ONE mapping: Mouse2D already carries both axes (:279-292).
		// MouseX/MouseY were removed with the double mapping they described.
		Add(TEXT("GNIA_Look"), TEXT("mouse"), TEXT("мышь"), TEXT("смотреть"), TEXT("look"),
			{ EKeys::Mouse2D });
		Add(TEXT("GNIA_Flashlight"), TEXT("F"), nullptr, TEXT("фонарь"), TEXT("flashlight"), { EKeys::F });
		Add(TEXT("GNIA_Listen"), TEXT("Ctrl"), nullptr, TEXT("слушать"), TEXT("listen"), { EKeys::LeftControl });
		Add(TEXT("GNIA_Crouch"), TEXT("C"), nullptr, TEXT("присесть"), TEXT("crouch"), { EKeys::C });
		Add(TEXT("GNIA_Sprint"), TEXT("Shift"), nullptr, TEXT("бежать"), TEXT("sprint"), { EKeys::LeftShift });
		Add(TEXT("GNIA_Peek"), TEXT("Q"), nullptr, TEXT("выглянуть"), TEXT("peek"), { EKeys::Q });
		// E, the key README §3 held open for this verb. «укрыться» and not the
		// noun: the legend lists what the key DOES, and the same key is what you
		// press to leave.
		Add(TEXT("GNIA_Hide"), TEXT("E"), nullptr, TEXT("укрыться"), TEXT("hide"), { EKeys::E });
		// The 1979 work notes (Narrative/GNNoteActor.h). "прочитать" and not
		// "взаимодействовать": the legend lists what the key does, and what it
		// does is read a note.
		Add(TEXT("GNIA_Interact"), TEXT("R"), nullptr, TEXT("прочитать"), TEXT("read"), { EKeys::R });
		Add(TEXT("GNIA_Jump"), TEXT("Space"), nullptr, TEXT("прыгнуть"), TEXT("jump"), { EKeys::SpaceBar });
		Add(TEXT("GNIA_Menu"), TEXT("Esc"), nullptr, TEXT("меню"), TEXT("menu"), { EKeys::Escape });

		return Out;
	}();
	return Rows;
}

void AGNCharacter::AddRuntimeMappingContext()
{
	if (!DefaultMappingContext)
	{
		return;
	}

	APlayerController* const PC = Cast<APlayerController>(GetController());
	if (PC == nullptr)
	{
		return;
	}

	// The pause-tick flag is NOT set here. bShouldPerformFullTickWhenPaused
	// is protected on APlayerController with no public setter, so writing
	// it from this pawn is C2248; a derived class may write it, which is
	// the entire reason AGNMenuPlayerController exists. See
	// GNMenuPlayerController.h.

	UEnhancedInputLocalPlayerSubsystem* const Subsystem =
		ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer());
	if (Subsystem == nullptr)
	{
		return;
	}

	// Idempotent across the two callers. AddMappingContext has no duplicate guard
	// of its own for an Untracked context - it would simply overwrite the applied
	// entry (EnhancedInputSubsystemInterface.cpp:260-280) - and the second add
	// would also request a needless control-mapping rebuild.
	if (!Subsystem->HasMappingContext(DefaultMappingContext))
	{
		Subsystem->AddMappingContext(DefaultMappingContext, 0);
	}
}

void AGNCharacter::BeginPlay()
{
	Super::BeginPlay();

	// bCanCrouch re-applied here for the same reason HearingRange is re-applied in
	// AGNThreat::BeginPlay: a Blueprint's CDO properties are written onto the
	// instance AFTER the native constructor, so a BP that carried the engine's
	// default (NavigationTypes.h:405, bCanCrouch(false)) would silently undo the
	// constructor assignment and the pawn would return to logging "trying to crouch,
	// but crouching is disabled". BeginPlay is the first frame that runs after all
	// property initialisation. Full derivation on the constructor block.
	GetCharacterMovement()->NavAgentProps.bCanCrouch = true;

	// --- Self-contained Enhanced Input bootstrap, step 2 of 2 ---
	// The assets themselves were built in the constructor (InitializeInputBootstrap)
	// because SetupPlayerInputComponent binds them before BeginPlay runs. The
	// subsystem registration lives in AddRuntimeMappingContext, which is ALSO
	// called from SetupPlayerInputComponent: a pawn spawned into an already-begun
	// world runs BeginPlay during SpawnActor, BEFORE possession, so GetController()
	// is null here in exactly the case the retry exists for. SetupPlayerInputComponent
	// runs on PawnClientRestart, when the controller is available by construction.
	// Whichever call lands first adds the context; HasMappingContext makes the
	// other one a no-op.
	//
	// There is no "a Blueprint assigned real IMC assets" case. InitializeInputBootstrap
	// always builds the runtime context and actions; see its own comment.
	AddRuntimeMappingContext();

	LastFootstepLocation = GetActorLocation();
	Stamina = SprintStaminaPool;

	// Filled rather than defaulted, for the same reason as Stamina above: the
	// shipped value has to track the tunable, so a designer lowering
	// FlashlightBatteryCapacity does not find a character that still believes in
	// 480 s of torch. Starting at Full and starting at full charge are the same
	// fact stated twice, which is what stops the first UpdateFlashlightBattery
	// from reporting a phantom band transition.
	FlashlightBatterySeconds = FlashlightBatteryCapacity;
	bBatteryExhausted = false;

	// The camera's rest pose, captured rather than assumed. Both abilities
	// COMPOSE onto this instead of writing over it, so a level that poses the
	// camera in its own Blueprint keeps that pose. Capturing the FOV here is
	// also why ListenFOV is an absolute target and not a delta: the engine
	// default is 90, but a level is allowed to have a different one.
	if (FirstPersonCamera)
	{
		BaseCameraRelativeLocation = FirstPersonCamera->GetRelativeLocation();
		BaseCameraFOV = FirstPersonCamera->FieldOfView;
		LastWrittenCameraLocation = BaseCameraRelativeLocation;
		LastWrittenCameraFOV = BaseCameraFOV;
	}
}

void AGNCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// 0. FLOOR CONTAINMENT FIRST, before anything that can read or move the
	// pawn. Every other step in this Tick is about deciding what the player
	// wants; this one is about whether there is still a world to want it in. A
	// pawn 4 km below the park has a battery to drain and a sprint to run, and
	// a containment step that ran last would spend this frame doing all three
	// before noticing.
	UpdateFloorContainment(DeltaSeconds);

	// 1. Abilities, because both of them change what the later two read.
	// UpdateAbilities ends a peek whose timer ran out, and UpdateFlashlightBattery
	// can kill the light — and a sprint or a footstep that resolved before those
	// facts were known would be a sprint or a footstep on a frame the player had
	// already left. This is the same ordering lesson as UpdateSprint's move, one
	// step earlier in the same chain.
	UpdateAbilities(DeltaSeconds);
	UpdateFlashlightBattery(DeltaSeconds);

	// ORDER IS LOAD-BEARING, and it was wrong until 2026-09-27. UpdateSprint ran
	// AFTER the footstep block, so EmitFootstepNoise read the PREVIOUS frame's
	// bSprintActive. The first footstep after Shift went down therefore went out
	// at walk loudness (0.55), and only the second — a full FootstepIntervalDistance
	// (120 cm at SprintSpeed 400, i.e. 0.30 s later) — was at sprint loudness.
	// That is not a rounding detail: 0.55 is below ChargeHearingThreshold 0.75
	// and 1.65 is above it, so the sprint's first and loudest announcement was
	// exactly the one that failed to reach him. Sprint now resolves first, in
	// the same frame the key goes down.
	UpdateSprint(DeltaSeconds);

	// Walking makes noise at fixed distance intervals. Noise drives Grandpa.
	//
	// GROUNDED IS PART OF "WALKING". Until 2026-12-06 this gate was velocity-only
	// and the interval measured a 3D distance, so a jump (480 cm/s, ~0.98 s of
	// airtime, ~350-400 cm of 3D path against a 120 cm interval) emitted two to
	// three footstep noises in mid-air, each at walk loudness 0.55 - above
	// StalkHearingThreshold 0.30 - and then Landed() priced the same fall again at
	// 0.9. Walking off a ledge emitted one per 120 cm of descent. The landing case
	// already has its own owner (Landed), so the regular cadence must stop at the
	// rim of the ground, not at the top of the arc.
	const UCharacterMovementComponent* const Move = GetCharacterMovement();
	if (!bDead && !bHiding && Move != nullptr && Move->IsMovingOnGround() && GetVelocity().Size() > 40.0f)
	{
		const float DistSinceLastStep = FVector::Dist(GetActorLocation(), LastFootstepLocation);
		if (DistSinceLastStep >= FootstepIntervalDistance)
		{
			LastFootstepLocation = GetActorLocation();
			EmitFootstepNoise();
			OnFootstepTaken(IsCrouched());
		}
	}
}

void AGNCharacter::UpdateSprint(float DeltaSeconds)
{
	// The gait decision and the walk/sprint speed live in ApplySprintGait, and
	// this function arbitrates the pool that decision spends. The split is
	// because they have TWO callers, and the second one is the fix for a
	// production defect: SetChaseGateOpen has to re-resolve the gait on the frame
	// a chase RESOLVES, not on the frame after. See ApplySprintGait's own header.
	//
	// bChaseGateOpen remains the master gate and nothing but ApplySprintGait may
	// set bSprintActive. Adding a second path re-opens sprint to the base loop,
	// which GDD §12 explicitly does not want. Crouching, listening AND peeking all
	// refuse sprint: they are the three states the game is actually about, and
	// they all anchor the body.
	if (bDead)
	{
		return;
	}

	// The exhaustion latch. Checked BEFORE the want, not after, so a locked-out
	// body cannot sprint on the one frame its bar crosses the resume line while
	// the gate is closed for some other reason. See the bStaminaExhausted comment
	// in the header for why a bare `Stamina > 0` was not good enough.
	const bool bWasExhausted = bStaminaExhausted;
	const float ResumeAt = SprintStaminaPool * SprintResumeStaminaFraction;
	if (bStaminaExhausted && Stamina >= ResumeAt)
	{
		bStaminaExhausted = false;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase sprint recovered stamina=%.2f resumeAt=%.2f"),
			Stamina, ResumeAt);
	}

	// The gait itself, delegated rather than decided here. The want-test, the
	// one write of MaxWalkSpeed and the [GNLog] edges are all in there, so a
	// caller cannot take half of the decision and leave the other half for the
	// next Tick to finish.
	ApplySprintGait();

	// The pool has THREE claimants now, and this is the only place that
	// arbitrates: sprint spends it, listening spends it, and neither spends it
	// while the other does. Recovery is the remaining case.
	//
	// The sprint branch keeps its 1:1 rate and its own latch check verbatim — the
	// exhaustion logic in there is load-bearing and is not being touched. The new
	// listening branch is a plain drain with the same clamp, for the same reason
	// a per-frame `> 0` test was rejected for sprint: a partial frame of drain
	// must floor at zero rather than carry a negative balance into the HUD.
	if (bSprintActive)
	{
		// One stamina unit is one second of sprint, so the pool reads
		// directly in seconds and needs no separate drain rate.
		Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds);

		// The latch trips on the frame the bar empties, and the gait must be
		// RE-DECIDED here rather than on the next Tick.
		//
		// ApplySprintGait() at the top of this function ran before the pool was
		// spent, so on the exhausting frame its want-test still saw Stamina > 0
		// and left bSprintActive true and MaxWalkSpeed at SprintSpeed 400. The
		// player would have kept sprinting for one whole frame after the bar
		// read empty, and anything reading the character on that frame — the
		// HUD, the footsteps, the chase tests — would disagree with the latch
		// that had already engaged. The intended contract is that a chase
		// RESOLVES on the frame it resolves and not the frame after, and
		// NightWithGrandpa.GNChase.Stamina.
		// ExhaustionBlocksSprintUntilReserveReturns asserts it directly.
		//
		// Only the transition calls it, so this is not a second per-frame gait
		// evaluation: an ordinary frame drains normally and keeps the single
		// write. Both [GNLog] edges on the exhausting frame are genuine, and
		// both are wanted — engaged, then disengaged by exhaustion.
		if (Stamina <= 0.0f)
		{
			bStaminaExhausted = true;
			ApplySprintGait();
		}
	}
	else if (bHoldingBreath)
	{
		// BREATH IS THE FOURTH CLAIMANT, and it is here rather than in a second
		// pool because ui_spec §4.4 is explicit: no second bar, no second
		// widget. 1.2/s against the 6 s pool is exactly the 5.0 s hold
		// GAMEPLAY_LOOP.md §5.3 specifies.
		//
		// IT DOES NOT SET THE EXHAUSTION LATCH, for the same reason the listen
		// branch below does not: latching here would mean one long hold could
		// silently disable sprint for a whole chase. The breath's own failure
		// mode is the forced exhale, priced by BreathRecoveryLock.
		BreathHoldElapsed += DeltaSeconds;
		Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * BreathStaminaDrainRate);

		if (Stamina <= 0.0f)
		{
			// FORCED EXHALE. The pool emptying is the failure, and it is audible
			// on purpose: the loudness is exactly AGNThreat::StalkHearingThreshold
			// (derived, not typed), so the failure stalks and never charges.
			const float ExhaleLoudness = ResolveForcedExhaleLoudness();
			bHoldingBreath = false;
			LatchedHideBreathLoudness = 0.0f;
			BreathHoldElapsed = 0.0f;
			BreathRecoveryLock = BreathRecoveryLockSeconds;
			EmitBreathNoise(ExhaleLoudness);
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] breath forced exhale loudness=%.3f lock=%.1fs stamina=%.2f"),
				ExhaleLoudness, BreathRecoveryLock, Stamina);
			OnBreathHoldChanged(false);
		}
	}
	else if (bListening)
	{
		// LISTENING SPENDS THE SPRINT POOL. That is the whole point of pricing
		// the two abilities against different resources: listening is free of the
		// torch, so the only thing it can cost is your escape reserve, and every
		// second spent with your eyes shut is a second of the chase bar you will
		// not have later. No second bar, no second widget (ui_spec §4.4) — one
		// pool, two claimants, and the tension is free.
		//
		// It does NOT set the exhaustion latch. A listen session is bounded by
		// the pool (6 / 0.35 = 17.1 s) and the player chose to spend it; the
		// latch exists for the sprint case, where the failure mode is a player
		// too tired to run being repeatedly announced by their own 1.65-loudness
		// footsteps. See bStaminaExhausted's comment in the header. Latching here
		// would mean that listening once, anywhere in the base loop, could
		// silently disable sprint for a whole chase.
		Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * ListenStaminaDrainRate);
	}
	else
	{
		// Recovery runs whenever neither sprint, breath nor listening is. Gated
		// on a zero-safe divisor so a designer setting the recovery time to 0
		// cannot divide by zero.
		//
		// AND GATED ON THE BREATH LOCK. A forced exhale denies recovery for
		// BreathRecoveryLockSeconds, which is the failure's real cost: the
		// exhale itself is only Stalk-loud, so without the lock one failed hold
		// would be free the instant it ended.
		BreathRecoveryLock = FMath::Max(0.0f, BreathRecoveryLock - DeltaSeconds);
		if (BreathRecoveryLock <= 0.0f)
		{
			const float RecoveryRate = SprintStaminaPool / FMath::Max(SprintStaminaRecovery, KINDA_SMALL_NUMBER);
			Stamina = FMath::Min(SprintStaminaPool, Stamina + DeltaSeconds * RecoveryRate);
		}
	}

	// The sprint edges are NOT logged here: they belong to the decision that
	// caused them, so ApplySprintGait owns them. Two owners of one log line is
	// the exact class of bug this file is arranged to prevent — a widget that
	// ends up amber while the beam is still steady is the same shape.

	// Exhaustion is its own line because it is a STATE the HUD renders and the
	// automation test asserts against, so it has to be greppable on its own and
	// not only as the reason on a sprint-ended line. It stays here rather than
	// moving to ApplySprintGait because it is a property of the POOL, and the
	// pool is what this function arbitrates.
	if (bStaminaExhausted && !bWasExhausted)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase stamina exhausted stamina=%.2f resumeAt=%.2f"),
			Stamina, ResumeAt);
	}


	// Quantised to 20 steps so a Blueprint is not called every frame.
	const int32 StaminaStep = FMath::FloorToInt(GetStaminaNormalized() * 20.0f);
	if (StaminaStep != LastStaminaStep)
	{
		LastStaminaStep = StaminaStep;
		OnStaminaChanged(GetStaminaNormalized());
	}
}

// ===========================================================================
// THE GAIT. The walk-or-sprint decision, the one write of MaxWalkSpeed, and the
// [GNLog] edges of both.
//
// WHY IT IS NOT INSIDE UpdateSprint: it has two callers, and the second one is
// the whole point.
//
// Before this was extracted, the ONLY thing SetChaseGateOpen(false) did was drop
// a held Shift. bSprintActive and MaxWalkSpeed were then still whatever the last
// Tick had decided, because both are written in exactly one place and that place
// is the per-frame path. So for the rest of that frame — up to a full 16 ms at
// 60 fps, and for the whole of the frame in a test that never ticks — the
// character reported IsChaseSprintActive() == true and moved at SprintSpeed 400
// with the gate shut. That is a state lie, not a rounding detail:
//
//   * the GameMode closes a beat and then asks the player whether he is still
//     sprinting, and is told yes;
//   * the chase HUD draws a sprint bar for a chase that no longer exists;
//   * a body at 400 cm/s does not get slower for the frame the danger ends.
//
// The obvious fix — write MaxWalkSpeed from SetChaseGateOpen too — is exactly
// what the comment above this function used to forbid ("One writer for the walk
// speed ... a speed that is set in one branch and not the other is a bug that
// only shows up on the frame a state changes"), and it would be right to forbid
// it: two writers means the opening edge and the closing edge could disagree
// about what "sprint" means, and only one of them would be right.
//
// So the writer is NAMED, and both callers go through it. One writer, two
// callers — which is the difference between a second writer and a second entry
// point, and is why the decision and the speed write had to move together.
// ===========================================================================
void AGNCharacter::ApplySprintGait()
{
	const bool bWantsSprint = bChaseGateOpen
		&& bSprintHeld
		&& !bStaminaExhausted
		&& !bListening
		&& !bPeeking
		// Belt and braces. D4 forces the hide open when a chase starts, so this
		// pair cannot be true through the public API - and that is exactly why
		// the term stays: a future caller that opens the gate by another route
		// must not hand a hidden body a sprint.
		&& !bHiding
		&& !IsCrouched();

	const bool bWasSprintActive = bSprintActive;
	bSprintActive = bWantsSprint && Stamina > 0.0f;

	// One writer for the walk speed, whatever the decision above. The two
	// identical assignments this replaces could not both be right, and a speed
	// that is set in one branch and not the other is a bug that only shows up on
	// the frame a state changes.
	GetCharacterMovement()->MaxWalkSpeed = bSprintActive ? SprintSpeed : WalkSpeed;

	// --- [GNLog] the sprint edges ---
	//
	// Every one of these is a TRANSITION, never a per-frame line, because the
	// evidence requirement is "did sprint engage and why did it end", and a
	// per-frame line would bury that in ~60 lines per second of chase. The
	// reason string is why the sprint stopped for a reason OTHER than the player
	// letting go of Shift, which is the only part that is not obvious from the
	// surrounding state.
	//
	// ⛔ THE STAMINA FIGURE ON THESE TWO LINES IS NOW THE PRE-DRAIN BALANCE,
	// because this function runs before UpdateSprint spends the pool, where the
	// log used to be. It is a one-frame difference (5.9 where it used to print
	// 6.0 on the engaging frame) and it is an improvement rather than a loss:
	// the printed number is now the balance the want-test above was actually
	// decided against, instead of one that had already been charged for the
	// frame being reported.
	if (bSprintActive != bWasSprintActive)
	{
		if (bSprintActive)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase sprint engaged stamina=%.2f pool=%.2f speed=%.0f"),
				Stamina, SprintStaminaPool, SprintSpeed);
		}
		else
		{
			const TCHAR* Reason = !bChaseGateOpen		? TEXT("chase-ended")
								 : bStaminaExhausted	? TEXT("exhausted")
								 : bListening		? TEXT("listening")
								 : bPeeking			? TEXT("peeking")
								 : bHiding			? TEXT("hiding")
								 : IsCrouched()		? TEXT("crouched")
								 : !bSprintHeld		? TEXT("shift-released")
													  : TEXT("pool-empty");
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase sprint ended stamina=%.2f reason=%s"),
				Stamina, Reason);
		}
	}
}

void AGNCharacter::UpdateAbilities(float DeltaSeconds)
{
	// ⛔ NO `if (bDead) return;` HERE, and its absence is deliberate. The blends
	// below have to keep running after death precisely so they can UNWIND:
	// TriggerDeath clears bPeeking and bListening directly (their setters
	// early-return on bDead, which is right for a player-initiated change and
	// wrong for a forced release), and if this function also stopped on bDead
	// then ListenBlend and PeekBlend would freeze at whatever they were and the
	// corpse would be left with the camera 40 cm to the right and the FOV at 74
	// forever. Unwinding costs one lerp per frame and is the only thing standing
	// between a death screen and a stuck camera.
	//
	// What IS gated on life is the peek's own deadline: a dead body does not
	// finish a lean it will never be using.
	if (bDead)
	{
		ListenBlend = FMath::FInterpConstantTo(ListenBlend, 0.0f, DeltaSeconds,
			1.0f / FMath::Max(ListenReleaseSeconds, KINDA_SMALL_NUMBER));
		PeekBlend = FMath::FInterpConstantTo(PeekBlend, 0.0f, DeltaSeconds,
			1.0f / FMath::Max(PeekReleaseSeconds, KINDA_SMALL_NUMBER));
		HideBlend = FMath::FInterpConstantTo(HideBlend, 0.0f, DeltaSeconds,
			1.0f / FMath::Max(HideReleaseSeconds, KINDA_SMALL_NUMBER));
		UpdateCameraForAbilities();
		return;
	}

	// The peek's own deadline. Checked here, before anything reads bPeeking, so
	// a peek that has run its course is over on the frame it expires rather than
	// on the frame after — and UpdateFlashlightBattery, which runs next, sees
	// the real state when it decides whether the torch is still being paid for.
	if (bPeeking)
	{
		PeekElapsed += DeltaSeconds;
		if (PeekElapsed >= PeekMaxDuration)
		{
			SetPeeking(false);
		}
	}

	// Both blends advance by the same mechanism and for the same reason:
	// FMath::FInterpConstantTo with the rate as the RECIPROCAL of an authored
	// duration reaches the target in exactly that many seconds. An exponential
	// FInterpTo would never arrive, which for a 0.18 s vignette is the
	// difference between a designed 90 -> 74 and a slow drift that stalls at 79.
	// UnrealMathUtility.h:1490 is the declaration.
	const float SafeEngageListen = FMath::Max(ListenEngageSeconds, KINDA_SMALL_NUMBER);
	const float SafeReleaseListen = FMath::Max(ListenReleaseSeconds, KINDA_SMALL_NUMBER);
	ListenBlend = FMath::FInterpConstantTo(ListenBlend,
		bListening ? 1.0f : 0.0f, DeltaSeconds,
		bListening ? 1.0f / SafeEngageListen : 1.0f / SafeReleaseListen);

	const float SafeEngagePeek = FMath::Max(PeekEngageSeconds, KINDA_SMALL_NUMBER);
	const float SafeReleasePeek = FMath::Max(PeekReleaseSeconds, KINDA_SMALL_NUMBER);
	PeekBlend = FMath::FInterpConstantTo(PeekBlend,
		bPeeking ? 1.0f : 0.0f, DeltaSeconds,
		bPeeking ? 1.0f / SafeEngagePeek : 1.0f / SafeReleasePeek);

	// The hide's eye drop, same mechanism and the same reciprocal-duration rate
	// as the two above. It composes onto the camera's Z while peek writes Y and
	// listen writes the FOV, so the three never arbitrate.
	const float SafeEngageHide = FMath::Max(HideEngageSeconds, KINDA_SMALL_NUMBER);
	const float SafeReleaseHide = FMath::Max(HideReleaseSeconds, KINDA_SMALL_NUMBER);
	HideBlend = FMath::FInterpConstantTo(HideBlend,
		bHiding ? 1.0f : 0.0f, DeltaSeconds,
		bHiding ? 1.0f / SafeEngageHide : 1.0f / SafeReleaseHide);

	if (bHiding)
	{
		// A volume can be destroyed or streamed out under the player (level
		// transition, a Blueprint that deletes cover). The weak pointer going
		// invalid is the `volume-lost` exit, and it has to be checked here or
		// the pawn stays "hidden" in a place that no longer exists.
		if (!CurrentHideVolume.IsValid())
		{
			ExitHide(TEXT("volume-lost"));
		}
		else
		{
			HideElapsed += DeltaSeconds;

			// QUIET BREATHING IS THE ONLY EMITTER WHILE HIDDEN, and it is what
			// makes cover a stance rather than an invisibility cloak: he keeps
			// the fix fresh at the derived 3 m loudness, below the stalk gate,
			// so a wanderer tracks you without promoting and a stalker creeps
			// to the last breath.
			if (!bHoldingBreath)
			{
				BreathNoiseTimer += DeltaSeconds;
				if (BreathNoiseTimer >= FMath::Max(BreathNoiseIntervalSeconds, KINDA_SMALL_NUMBER))
				{
					BreathNoiseTimer = 0.0f;
					EmitBreathNoise(LatchedHideBreathLoudness);
				}
			}
		}
	}

	UpdateCameraForAbilities();
}

void AGNCharacter::UpdateCameraForAbilities()
{
	if (!FirstPersonCamera)
	{
		return;
	}

	// Two independent effects on two independent properties, so they compose
	// rather than compete: listening narrows the FIELD OF VIEW, peeking slides
	// the camera SIDEWAYS. There is no frame in which both write the same value,
	// which is the only reason one function can own both without an arbitration
	// rule.
	//
	// The lean is +Y, which is the character's right in Unreal's convention (X
	// forward, Y right, Z up). It is deliberately one-sided: a two-sided lean
	// would need a key to choose the side, and peek has one key (Q) that is
	// already spoken for by the verb itself.
	// Three independent effects on three independent components, so they
	// compose rather than compete: listening narrows the FIELD OF VIEW, peeking
	// slides SIDEWAYS, hiding drops the eye. The drop is cached at hide entry
	// (CurrentHideCameraDropCm) rather than read live off the volume, so a
	// volume destroyed mid-hide cannot make the camera jump.
	const FVector ComposedLocation = BaseCameraRelativeLocation
		+ FVector(0.0f, PeekLeanDistance * PeekBlend, 0.0f)
		+ FVector(0.0f, 0.0f, -CurrentHideCameraDropCm * HideBlend);

	// ListenFOV is an absolute target, blended from the camera's own rest FOV, so
	// a level with a base FOV other than 90 narrows toward 74 rather than toward
	// 90-74=16. That mistake would render the game unplayable and is the reason
	// the blend is written as a lerp between two absolutes and never as a delta.
	const float ComposedFOV = FMath::Lerp(BaseCameraFOV, ListenFOV, ListenBlend);

	// Write only on a real change. Both blends are held at their endpoints once
	// they arrive, so without this the function would set two properties on the
	// camera 60 times a second for the whole night, waking the renderer for a
	// value that did not move.
	if (!ComposedLocation.Equals(LastWrittenCameraLocation, 0.01f))
	{
		LastWrittenCameraLocation = ComposedLocation;
		FirstPersonCamera->SetRelativeLocation(ComposedLocation);
	}

	if (!FMath::IsNearlyEqual(ComposedFOV, LastWrittenCameraFOV, 0.01f))
	{
		LastWrittenCameraFOV = ComposedFOV;
		FirstPersonCamera->FieldOfView = ComposedFOV;
	}
}

void AGNCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AGNCharacter::HandleMove);
		EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AGNCharacter::HandleLook);
		EIC->BindAction(FlashlightAction, ETriggerEvent::Started, this, &AGNCharacter::HandleFlashlight);
  		EIC->BindAction(ListenAction, ETriggerEvent::Started, this, &AGNCharacter::HandleListenStart);
  		EIC->BindAction(ListenAction, ETriggerEvent::Completed, this, &AGNCharacter::HandleListenEnd);
  		// Q. Started/Completed like Listen, not Started alone: peek is a held
  		// posture with a PeekMaxDuration timer and an OnPeekingChanged broadcast,
  		// so releasing the key has to end it the same way the timer does. Bind
  		// only Started and the verb would run to 2.5 s every time, which is a
  		// different verb with the same key.
  		EIC->BindAction(PeekAction, ETriggerEvent::Started, this, &AGNCharacter::HandlePeekStart);
  		EIC->BindAction(PeekAction, ETriggerEvent::Completed, this, &AGNCharacter::HandlePeekEnd);
		// E. Started only, like the menu and unlike listen/peek: hiding is a
		// TOGGLE, so a Completed binding would leave cover on key release and
		// the verb would last exactly as long as the keypress. This is the
		// fourteenth BindAction.
		EIC->BindAction(HideAction, ETriggerEvent::Started, this, &AGNCharacter::HandleHideToggle);
		// R. Started only, for the same reason as hide: a held key autorepeats,
		// and a Triggered binding would re-read the note at the frame rate.
		EIC->BindAction(InteractAction, ETriggerEvent::Started, this, &AGNCharacter::HandleInteract);
		EIC->BindAction(CrouchAction, ETriggerEvent::Started, this, &AGNCharacter::HandleCrouch);
		EIC->BindAction(SprintAction, ETriggerEvent::Started, this, &AGNCharacter::HandleSprintStart);
		EIC->BindAction(SprintAction, ETriggerEvent::Completed, this, &AGNCharacter::HandleSprintEnd);
	EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &AGNCharacter::HandleJumpStart);
	EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &AGNCharacter::HandleJumpEnd);
	// Esc. Started, not Triggered: a held key autorepeats, and Triggered would
	// re-open the menu on the very frame it closes.
	EIC->BindAction(MenuAction, ETriggerEvent::Started, this, &AGNCharacter::HandleMenuToggle);
	}

	// THE RETRY. BeginPlay adds this context too, but a pawn spawned into an
	// already-begun world runs BeginPlay BEFORE it is possessed, so GetController()
	// is null there and the add is skipped - with no error and no second attempt.
	// SetupPlayerInputComponent is called on PawnClientRestart, after possession,
	// so it is the one place the controller exists by construction. Before this
	// call, such a pawn bound fifteen actions that no mapping context mapped:
	// every keypress silently dropped, and nothing in the log said so.
	AddRuntimeMappingContext();
}

void AGNCharacter::HandleJumpStart()
{
	if (bDead)
	{
		return;
	}

	// SPACE DEFERS TO BREATH INSIDE COVER. GAMEPLAY_LOOP.md §6.5 option iii and
	// the promise the JumpAction doc made when the hide volume did not exist.
	// The action count is unaffected: this is the same key, re-read by the state
	// the body is in, and outside a hide it is still a 480 jump.
	if (bHiding)
	{
		SetHoldingBreath(true);
		return;
	}

	Jump();
}

void AGNCharacter::HandleJumpEnd()
{
	// Releasing early cuts the rise short (variable-height jump). Left off, every
	// jump would be a full 480 arc, which is what makes a mistimed gap feel
	// unrecoverable rather than merely hard.
	//
	// NOT while holding breath: the key-up that ends a hold is not a jump
	// release, and StopJumping on a body that never jumped is a no-op that
	// still clears the jump buffer for the NEXT real jump.
	if (!bHoldingBreath)
	{
		StopJumping();
	}
}

void AGNCharacter::HandleHideToggle()
{
	SetHiding(!bHiding);
}

void AGNCharacter::HandleInteract()
{
	// The input layer resolves to the same verb a Blueprint or a sequencer
	// calls; the handler owns no rule of its own, for the same reason
	// HandleHideToggle is one line over SetHiding.
	TryInteract();
}

bool AGNCharacter::TryInteract()
{
	if (bDead)
	{
		// A note is a thing the living read. Refused, not silently ignored:
		// the SetPeeking/SetHiding pattern, one line per reason.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] interact refused reason=dead"));
		return false;
	}

	AGNNoteActor* const Note = GetNearestNoteInRange();
	if (Note == nullptr)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] interact refused reason=no-note in_range=%d"),
			NoteActorsInRange.Num());
		return false;
	}

	// The actor owns the text, the language and the collection call; this verb
	// only chose the target. ReadNote returns false solely for an unknown table
	// id, which the actor has already logged by name.
	return Note->ReadNote();
}

AGNNoteActor* AGNCharacter::GetNearestNoteInRange() const
{
	AGNNoteActor* Best = nullptr;
	float BestDistSq = TNumericLimits<float>::Max();
	for (const TWeakObjectPtr<AGNNoteActor>& Weak : NoteActorsInRange)
	{
		AGNNoteActor* const Note = Weak.Get();
		if (Note == nullptr)
		{
			continue;
		}
		// 2D: a note on a table and a crouched player differ by eye height, not
		// by reach, and the trigger sphere has already decided what "in range"
		// means. This only breaks ties between two in-range notes.
		const float DistSq = FVector::DistSquared2D(GetActorLocation(), Note->GetActorLocation());
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Best = Note;
		}
	}
	return Best;
}

void AGNCharacter::HandleMenuToggle()
{
	// UGNMenuSystem owns the real pause, the input-mode switch, the refusal
	// reasons (GNMenuSystem.h:19-23) AND the per-screen Escape policy
	// (GNMenuSystem.h:620-649). This
	// function resolves the subsystem and reports the outcome; it writes no
	// cvar and holds no copy of "is the menu open" - IsMenuOpen() is that fact,
	// and a second copy here would be a second owner.
	UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
	if (GameInstance == nullptr)
	{
		// A commandlet or a headless test world. Not an error and not worth a
		// Warning: there is no menu to toggle and nothing to report.
		UE_LOG(LogGNLog, Verbose, TEXT("[GNLog] menu toggle ignored reason=no-game-instance"));
		return;
	}

	UGNMenuSystem* const Menu = GameInstance->GetSubsystem<UGNMenuSystem>();
	if (Menu == nullptr)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] menu toggle ignored reason=no-UGNMenuSystem-subsystem"));
		return;
	}

	// ⛔ THE PER-SCREEN POLICY IS NOT HERE. UGNMenuSystem::ToggleMenuFromEscape
	// is the one owner of what Escape does on each screen (Settings -> back,
	// PauseMenu -> resume, MainMenu -> dismiss/start the night, NightResult ->
	// inert). Keeping "if open, close" in this function is exactly how the two
	// paths drifted apart: RV06-01 found Esc on the settings page closing the
	// whole menu and starting the night instead of going back. A second copy
	// here would recreate that the moment either side changed.
	Menu->ToggleMenuFromEscape();

	// Report the RESULT, not the attempt: which screen is up, whether a menu is
	// still open, and why a pause would be refused right now. This one line
	// replaces the old two-branch pair ("menu closed by player ..." / "menu
	// pause requested ..."), neither of which could represent "went back to the
	// pause menu".
	UE_LOG(LogGNLog, Display, TEXT("[GNLog] menu toggle screen=%s open=%d blocker=%s"),
		*UEnum::GetValueAsString(Menu->GetActiveScreen()),
		Menu->IsMenuOpen() ? 1 : 0,
		*UEnum::GetValueAsString(Menu->GetPauseBlocker()));
}

void AGNCharacter::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);

	// IsFalling() is the public accessor for MOVE_Falling (and any custom falling
	// mode); MovementMode itself is not exposed on the component.
	if (GetCharacterMovement()->IsFalling())
	{
		// Every fall gets its reference height here, whether it began with a
		// jump, a walk off a ledge or a stair. Landed() then measures the true
		// drop against it.
		FallStartZ = GetActorLocation().Z;
	}
}

void AGNCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	// A jump that lands back on its own origin drops ~0 cm, so this cannot
	// misfire on normal jumping; a deliberate drop of less than FallDeathHeight
	// survives, which is the stair-misstep tolerance the Tower spec asks for.
	const float DropHeight = FallStartZ - GetActorLocation().Z;
	if (DropHeight > FallDeathHeight)
	{
		TriggerDeath();
		return;
	}

	// A hard landing is a noise at a place, which is precisely the signature
	// MakeNoiseForAI takes and precisely why it was written. This is its caller.
	//
	// NOT WHILE HIDDEN: a hidden body cannot jump (Space is breath), but a fall
	// INTO a volume would otherwise emit 0.9 from cover. Rain masks an impact
	// like any other step (0.9 x 0.75 = 0.675, still Stalk and not Charge), and
	// the puddle multiplier applies because a landing in standing water is the
	// loudest thing a body can do quietly.
	if (!bDead && !bHiding)
	{
		MakeNoiseForAI(ComposeFootstepLoudness(LandingNoiseLoudness, RainMaskingFactor,
			IsInPuddle(), PuddleNoiseMultiplier), GetActorLocation());
	}
}

// ============================================================================
// FLOOR CONTAINMENT
//
// The measured defect this exists to end, quoted from the log rather than
// paraphrased (_staging/pie_L_ParkNight_223254.log, 3 529 lines):
//
//   :3425  chase start CHASE_1  player=(-4090,  4400,    101)
//   :3455  chase end   CHASE_1  player=(-8282,  4400, -14142)
//   :3481  chase start CHASE_2  player=(-27251, 4400, -427516)
//   :3490  chase end   CHASE_2  player=(-27251, 4400, -435547)
//
// Y is CONSTANT at 4400 across 23 161 cm of X and 435 546 cm of Z. The pawn was
// not teleported and not shoved; it walked west until the ground ran out, and
// then it fell for four kilometres without ever landing.
//
// WHY Landed() NEVER SAW IT, which is the part that made this a week-long
// blind spot: `FallDeathHeight` (150 cm, GNCharacter.h) is checked in Landed(),
// and Landed() runs ON LANDING. A pawn that leaves the world never lands. So
// the product's own fall-death contract is structurally incapable of catching
// this, and the night then resolved `OnNightSurvived` - a SURVIVAL RECEIPT BUILT
// ON A PAWN THAT WAS NO LONGER IN THE GAME.
//
// WHERE THE GROUND ENDS, measured this session from the level itself rather
// than inferred from the fall. One pass over every actor of L_ParkNight, map
// asserted three ways (loaded World object's name; EditorLevelLibrary's editor
// world name; its full path), 314 actors, 289 StaticMeshActors
// (_staging/w13_park_census.json):
//
//   SM_Ground_Park (mesh SM_Ground_Park_Geo) world AABB  X[-6000, +6000]
//                                                            Y[-6000, +6000]
//
// A 120 m square. The spawn the game used, (-2500, 4400), is therefore 3500 cm
// from the west edge and 1600 cm from the north edge - and a stepping-out probe
// from x=-2000 west in 250 cm steps finds its first uncovered x at -6250, which
// is the -6000 face on a 250 cm grid. Two instruments, one answer, and it is
// the same number the fall triangulates.
//
// WHY NOT A RECTANGULAR CLAMP. A hardcoded play rect was rejected, on
// measurement rather than taste: the authored park content already spans
// X[-2154, +2154] Y[-2355, +1574] (chain fence, 17 wall segments, gate), so any
// rect that contains it must be authored per level; and there is no per-level
// pawn asset to author it on - DefaultGame.ini sets no DefaultPawnClass override,
// GrandpaNightGameMode.cpp:80 sets AGNCharacter::StaticClass() directly, and
// there is NO GNCharacter Blueprint anywhere under Content/. A rectangle would
// therefore be a single C++ default silently applied to four levels, three of
// which have multi-floor geometry (the tower climbs 0 -> 1960 cm, the home has
// a stairwell). Instead the boundary IS the walkable surface the level actually
// has: prevention probes ahead of the pawn, so the rim is where the geometry
// stops and not where a number says.
// ============================================================================

namespace GNFloorContainmentPrivate
{
	/**
	 * One downward LINE TRACE and nothing else. Shared by both halves so the
	 * datum and the probe can never disagree about the same world on the same
	 * tick - the reason the driver's own note insists on one shared trace.
	 *
	 * @param OutFloorZ  the hit's impact Z on success, untouched on failure.
	 * @return false when there is no blocking hit. A FALSE IS THE MEASUREMENT:
	 *         this is a void, and the callers treat it as one.
	 */
	bool TraceDown(const UWorld& World, const FVector& From, double ReachCm,
		FCollisionQueryParams& Query, float& OutFloorZ)
	{
		const FVector To = From - FVector(0.0, 0.0, ReachCm);
		FHitResult Hit;
		if (!World.LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Query))
		{
			return false;
		}
		// `Hit.ImpactPoint.Z` is a double in UE5 and OutFloorZ is a float
		// throughout this class (it is a UPROPERTY-typed field and a
		// BlueprintPure return), so this is an explicit narrowing and not an
		// accident. The trip test further down does its own arithmetic in double
		// for the reason GNVerbDriver.cpp gives: the value is four orders of
		// magnitude away from zero.
		OutFloorZ = static_cast<float>(Hit.ImpactPoint.Z);
		return true;
	}
}

bool AGNCharacter::TraceFloorUnder(const FVector& At, float& OutFloorZ) const
{
	const UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return false;
	}
	FCollisionQueryParams Query(SCENE_QUERY_STAT(GNCharacterFloorArm), /*bTraceComplex*/ false);
	Query.AddIgnoredActor(this);
	return GNFloorContainmentPrivate::TraceDown(
		*World, At, FloorArmingTraceCm, Query, OutFloorZ);
}

bool AGNCharacter::TraceFloorAhead(const FVector& From, float& OutFloorZ) const
{
	const UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return false;
	}
	FCollisionQueryParams Query(SCENE_QUERY_STAT(GNCharacterFloorAhead), /*bTraceComplex*/ false);
	Query.AddIgnoredActor(this);
	// The probe starts at the pawn's origin height and reaches DOWN from a point
	// already placed FloorProbeAheadCm ahead, so a probe point that is itself
	// below the floor cannot happen.
	return GNFloorContainmentPrivate::TraceDown(
		*World, From, FloorProbeDownCm, Query, OutFloorZ);
}

void AGNCharacter::UpdateFloorContainment(float DeltaSeconds)
{
	(void)DeltaSeconds;

	// A dead pawn is out of the game and its corpse is not a defect to police.
	if (bDead)
	{
		return;
	}

	const FVector Location = GetActorLocation();
	const FRotator Rotation = GetActorRotation();
	UCharacterMovementComponent* const Move = GetCharacterMovement();

	// `IsFalling()`, NOT `MovementMode == MOVE_Falling`. MovementMode is a public
	// member (CharacterMovementComponent.h:230), so the old claim that it "is not
	// exposed" was false; the real reason is narrower and holds: IsFalling() also
	// returns true for custom falling modes, which a raw enum comparison would
	// miss. The same choice is made in GNVerbDriver::EnforceFloorGuard.
	const bool bFalling = (Move != nullptr) && Move->IsFalling();

	// One trace, one answer, reused by every decision below.
	float ProbedFloorZ = 0.0f;
	const bool bFloorUnderPawn = TraceFloorUnder(Location, ProbedFloorZ);

	// ---- PREVENTION ---------------------------------------------------------
	// A separate block and deliberately NOT nested inside the invariant below:
	// the probe must still be able to arm on a tick when the datum is already
	// latched, because a pawn may spawn airborne and find ground a frame later.
	if (!bFloorProbeArmed && bFloorUnderPawn)
	{
		bFloorProbeArmed = true;
		if (!bFloorProbeArmLogged)
		{
			bFloorProbeArmLogged = true;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] character floor probe ARMED floor_z=%.1f pawn_origin_z=%.1f "
					 "gap=%.1fcm - movement input is now gated on a floor %.1fcm ahead"),
				ProbedFloorZ, Location.Z, Location.Z - ProbedFloorZ, FloorProbeAheadCm);
		}
	}

	// ---- THE DATUM ----------------------------------------------------------
	//
	// The safety property, and it is this: THE DATUM NEVER FOLLOWS THE PAWN DOWN
	// WHILE THE PAWN IS IN THE AIR. A datum that follows the pawn cannot catch
	// the pawn. GNVerbDriver reached this the hard way - its own receipt records
	// that a pawn PLACED off-world (bad spawn, level script, physics shove) is
	// not in MOVE_Falling and so dragged an earlier re-following datum down with
	// it, and the guard then measured the fall against itself and stayed silent.
	//
	// The rule here, stated once so it can be tested:
	//
	//   the datum moves DOWN only on a GROUNDED sample that has a CONFIRMED
	//   floor under the pawn, and it never moves UP.
	//
	// Each clause is load-bearing:
	//   * "grounded"     - a falling pawn's origin is not a floor, and latching
	//                       one would set the datum in mid-air.
	//   * "confirmed"    - this is the clause that a placed off-world pawn fails.
	//                       It is 4 km down with nothing beneath it, so there is
	//                       no floor to confirm and the datum stays put.
	//   * "never up"     - ratcheting up on a jump would make every subsequent
	//                       jump a fall, and the driver's tests already proved
	//                       that shape fires on every jump in every night.
	//
	// The cost is stated rather than hidden, exactly as GNVerbDriver states its
	// own: a level that descends more than the margin in one continuous stretch
	// steps the datum down on its first grounded sample there, so unlike a
	// strictly frozen datum this is correct on a multi-floor level - the tower
	// (0 -> 1960 cm) and the home stairwell both work without a setter.
	if (!bFalling && bFloorUnderPawn)
	{
		if (!bFloorDatumSet)
		{
			bFloorDatumSet = true;
			// Set BEFORE the log, not after: the receipt prints the datum, and a
			// datum that reads 0 on the one line that says it was latched is a
			// receipt that disagrees with the object it was printed from.
			FloorDatumZ = static_cast<float>(Location.Z);
			FloorSafeLocation = Location;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] character floor datum latched floor_z=%.1f margin=%.1f "
					 "probe_ahead=%.1f floor_under_pawn=1 from pawn origin at "
					 "loc=(%.1f,%.1f,%.1f)"),
				FloorDatumZ, FloorContainmentMarginCm, FloorProbeAheadCm,
				Location.X, Location.Y, Location.Z);
		}
		else if (Location.Z < FloorDatumZ)
		{
			// A real, confirmed, grounded descent. Stepping the datum down here is
			// what keeps the tower's upper deck and the home's stairwell legal.
			FloorDatumZ = static_cast<float>(Location.Z);
		}
	}

	// ---- THE RESCUE POINT ---------------------------------------------------
	//
	// Refreshed on every grounded, in-bounds sample, and separate from the datum
	// for the reason it has to be: a rescue point that is only ever the spawn
	// teleports the pawn back to t=0 and throws away wherever it had walked.
	//
	// ⛔ "In-bounds" used to mean `Z >= datum - margin` and nothing else, and that
	// was the defect, not a tolerance. Height is not evidence of a floor: a pawn
	// that has just stepped into a hole is ABOVE `datum - margin` for several
	// frames while `IsFalling()` has not flipped yet, so those frames - the ones
	// with no ground under them at all - were recorded as the place to rescue to.
	// The guard then restored the pawn into the void and re-tripped 1-2 s later,
	// 23 times in one packaged night (`_staging\w53_devnight.log:2007`-`:2048`,
	// `restore=(6043.9,-2260.1,64.5)` against `floor_z=99.4`).
	//
	// So the rescue point is now held to the SAME standard the datum is: a
	// confirmed floor under the pawn (`bFloorUnderPawn`, the one trace already
	// taken above) and a narrow band around the datum (`FloorSafeBandCm`), because
	// a rescue point even one step below the floor is a rescue into a fall. A
	// legitimate descent still records here - the datum steps down first, two
	// blocks above, so the band moves with it.
	if (!bFalling && bFloorUnderPawn
		&& Location.Z >= FloorDatumZ - FloorSafeBandCm)
	{
		FloorSafeLocation = Location;
	}

	// ---- THE INVARIANT ------------------------------------------------------
	//
	// Arithmetic, not a trace: it has to hold in a world with no geometry at
	// all, which is what makes it testable headlessly and what makes it an
	// invariant rather than a heuristic.
	//
	// `double`, not `float`: FVector is FVector3d in UE5, so Location.Z is a
	// double and the depth here is four orders of magnitude away from zero.
	const double Depth = (static_cast<double>(FloorDatumZ) - FloorContainmentMarginCm) - Location.Z;

	if (Depth <= 0.0)
	{
		// ---- prevention fires on the way out ---------------------------------
		//
		// Only while the pawn is trying to move and is not already falling: a
		// deliberate jump is not an attempt to walk off a ledge, and a falling
		// pawn has no input left to drop.
		//
		// `Move->ConsumeInputVector()` rather than zeroing a field, because the
		// accumulated input is the movement component's own `PawnInputVector` and
		// ConsumeInputVector is the engine's own way to take it back: it returns
		// the accumulated vector AND clears it, so the drop is complete rather
		// than partial. (It is `UPawnMovementComponent::ConsumeInputVector`;
		// there is no `APawn`/`AActor` function of that name, which the compiler
		// reports as C3861 if you reach for one.)
		//
		// It is also ORDER-INDEPENDENT: whether this runs before or after the
		// movement component consumes the vector, the pawn loses this tick's
		// input, so it decelerates AT the rim. At WalkSpeed 240 cm/s one frame
		// is ~4 cm, and at the rim it loses the input again every tick - which is
		// the property that matters.
		if (Move != nullptr && !bFalling && bFloorProbeArmed
			&& !FloorSafeLocation.IsNearlyZero())
		{
			const FVector Ahead = Location + Rotation.Vector() * FloorProbeAheadCm;
			float ProbeFloorZ = 0.0f;
			if (!TraceFloorAhead(Ahead, ProbeFloorZ))
			{
				Move->ConsumeInputVector();
				++FloorProbeBlocks;
				UE_LOG(LogGNLog, Verbose,
					TEXT("[GNLog] character floor probe BLOCKS blocks=%d floor_ahead=0 "
						 "ahead=(%.1f,%.1f,%.1f) loc=(%.1f,%.1f,%.1f)"),
					FloorProbeBlocks, Ahead.X, Ahead.Y, Ahead.Z,
					Location.X, Location.Y, Location.Z);
			}
		}
		return;
	}

	// ---- TRIP ---------------------------------------------------------------
	//
	// One Error line, carrying the whole receipt: the transform, the falling
	// flag, the depth, the datum it was judged against, the restore point, and
	// the velocity. A rescue that logs only "rescued" cannot be checked by a
	// reader afterwards, and this is a line a run is quoted from.
	++FloorContainmentTrips;

	LastFloorContainmentLine = FString::Printf(
		TEXT("[GNLog] character PAWN_BELOW_FLOOR trips=%d loc=(%.1f,%.1f,%.1f) "
			 "rot=(pitch=%.2f,yaw=%.2f,roll=%.2f) vel=(%.1f,%.1f,%.1f) falling=%d "
			 "floor_z=%.1f margin=%.1f below_by=%.1f restore=(%.1f,%.1f,%.1f)"),
		FloorContainmentTrips,
		Location.X, Location.Y, Location.Z,
		Rotation.Pitch, Rotation.Yaw, Rotation.Roll,
		GetVelocity().X, GetVelocity().Y, GetVelocity().Z,
		bFalling ? 1 : 0,
		FloorDatumZ, FloorContainmentMarginCm, Depth,
		FloorSafeLocation.X, FloorSafeLocation.Y, FloorSafeLocation.Z);

	UE_LOG(LogGNLog, Error, TEXT("%s"), *LastFloorContainmentLine);

	// TeleportPhysics, not TeleportNone: the capsule must end the move outside
	// the geometry it was in, not swept through it. The four-argument overload
	// is `(Location, bSweep, OutSweepHitResult, TeleportType)` - the two-argument
	// form takes a BOOL there, not an ETeleportType, and the compiler reports the
	// mismatch as C2664 rather than saying so.
	SetActorLocation(FloorSafeLocation, /*bSweep*/ false, /*OutSweepHitResult*/ nullptr,
		ETeleportType::TeleportPhysics);

	// StopMovement immediately, and then leave MOVE_Falling if we are in it. The
	// second call is not belt-and-braces: a pawn rescued into MOVE_Falling with
	// a cleared velocity falls again on the next movement tick, and the guard
	// re-trips every frame - a log flood that gets the one Error line ignored.
	if (Move != nullptr)
	{
		Move->StopMovementImmediately();
		if (Move->IsFalling())
		{
			Move->SetMovementMode(MOVE_Walking);
		}

		// Drop this frame's input as well, so the rescue is not immediately
		// undone by an input vector that was queued before the restore.
		Move->ConsumeInputVector();
	}
}

void AGNCharacter::HandleMove(const FInputActionValue& Value)
{
	// THE HIDDEN BODY IS ANCHORED. No pending input at all: cover is a place you
	// stay, and a hide you can walk out of is a stance, not cover. The look axis
	// is a separate action, so the head is still free.
	if (bHiding)
	{
		if (UPawnMovementComponent* const MoveComp = GetMovementComponent())
		{
			MoveComp->ConsumeInputVector();
		}
		return;
	}

	// Listening is standing still. Any move breaks the trance.
	if (bListening)
	{
		SetListening(false);
	}

	// Same rule for a peek, and for the same reason: a lean you can walk out of
	// is not a lean, and leaving a lean mid-way would leave the camera sliding
	// back while the body walked on. Ended BEFORE the zero-axis early-out below,
	// because the axis test is about this frame's input and a released stick
	// genuinely fires Triggered with a zero value while a key is still down.
	if (bPeeking)
	{
		SetPeeking(false);
	}

	const FVector2D Axis = Value.Get<FVector2D>();
	if (Axis.IsNearlyZero())
	{
		return;
	}

	// CAMERA-RELATIVE. The shipped body added input along the WORLD axes:
	//
	//     AddMovementInput(FVector(1.0f, 0.0f, 0.0f), Axis.X);
	//     AddMovementInput(FVector(0.0f, 1.0f, 0.0f), Axis.Y);
	//
	// so "forward" was +X no matter where the player was looking. At the park's
	// authored PlayerStart_0 the view faces roughly -X, which is why the
	// 2026-11-01 playtest report reads as "every key walks BACKWARDS" rather than
	// "walks the wrong way": the direction was fixed in the world, and the world
	// happened to be behind him. The mapping half of the same report is fixed in
	// InitializeInputBootstrap, and neither half alone is enough - that one made
	// all eight keys one value, this one ignored the camera.
	AddMovementInput(ComputeCameraRelativeMove(Axis, GetControlRotation().Yaw), 1.0f);
}

FVector AGNCharacter::ComputeCameraRelativeMove(const FVector2D& Axis, float ControlYawDegrees)
{
	// Yaw only. bUseControllerRotationYaw (constructor) keeps the capsule facing
	// the same yaw, so this is the body's frame as well as the eye's. Pitch is
	// deliberately dropped: a walk that tilted with the camera would lift the pawn
	// off the floor the moment the player looked at the sky.
	const FRotator YawOnly(0.0f, ControlYawDegrees, 0.0f);
	const FVector Forward = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawOnly).GetUnitAxis(EAxis::Y);

	// Axis.Y is W/S and Axis.X is A/D - the per-key modifiers in
	// InitializeInputBootstrap swizzle W/S onto Y and negate A/S, so this function
	// is the only place that has to know which component means what.
	//
	// Clamped to 1 so W+D is not 1.41x faster than W. UCharacterMovementComponent's
	// ScaleInputAcceleration clamps the same way, but relying on that would leave
	// the helper's own contract untestable, and this one is asserted directly.
	return (Forward * Axis.Y + Right * Axis.X).GetClampedToMaxSize(1.0f);
}

void AGNCharacter::HandleLook(const FInputActionValue& Value)
{
	AddControllerYawInput(Value.Get<FVector2D>().X);
	AddControllerPitchInput(Value.Get<FVector2D>().Y);
}

void AGNCharacter::HandleFlashlight()
{
	SetFlashlight(!bFlashlightOn);
}

void AGNCharacter::SetFlashlight(bool bOn)
{
	if (bFlashlightOn == bOn || bDead)
	{
		return;
	}

	// THE HIDE REFUSAL, and it comes FIRST because it is the cause: a light in
	// cover defeats the verb. On entry the torch was forced off (SetHiding), so
	// without this line F would put it straight back on and the hide would be a
	// crouch with extra steps. Checked before the battery refusal so a hidden
	// player with a flat battery is told the real reason.
	if (bOn && bHiding)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] flashlight refused reason=hiding stamina=%.2f"),
			Stamina);
		return;
	}

	// THE REFUSAL, and it is the battery's one hard rule. A player pressing F on
	// a dead battery gets nothing and is told why, rather than getting a light
	// that works. The alternative — letting the switch click and lighting nothing
	// — is indistinguishable from the F key being broken, which is a bug report
	// instead of a design consequence.
	//
	// The latch rather than a live `Seconds > 0` test, exactly like
	// bStaminaExhausted: a sliver of charge would otherwise let the player
	// machine-gun the switch and get a beam that stutters at the frame rate,
	// which is both a strobe and a nonsense-looking flicker. Recovery past
	// BatteryRearmFraction is the only way back, and it is silent in the sense
	// that it happens in UpdateFlashlightBattery without a keypress.
	if (bOn && bBatteryExhausted)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] flashlight refused battery=%.2f reason=exhausted rearmAt=%.2f"),
			FlashlightBatterySeconds, FlashlightBatteryCapacity * BatteryRearmFraction);
		return;
	}

	// LISTEN AND LIGHT ARE MUTUALLY EXCLUSIVE IN BOTH DIRECTIONS. SetListening(true)
	// already turns the torch off; this is the other half, and without it Ctrl
	// followed by F produced bListening && bFlashlightOn simultaneously - the beam
	// notified the GameMode while the player was supposedly using his ears, not his
	// eyes. The light wins, with its own line, because the player pressed the light
	// key and a refusal here would be indistinguishable from a broken F key. Ended
	// BEFORE the state write below, so no frame ever has both true.
	if (bOn && bListening)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] listen ended by flashlight (light and ears are exclusive) stamina=%.2f"),
			Stamina);
		SetListening(false);
	}

	bFlashlightOn = bOn;

	// Peek requires the light, so the light going out ends the peek. Ordered
	// BEFORE the intensity write so a single frame never has both states true.
	if (!bOn && bPeeking)
	{
		SetPeeking(false);
	}

	// The spot light was never lit. FlashlightIntensity was declared and then
	// read NOWHERE, so the component sat at the constructor's 0.0 for the entire
	// game. The AI dilemma still behaved, because AGNThreat reads the *boolean*
	// (bIsFlashlightOn), which is exactly why every state-level test passed while
	// nothing appeared on screen and the level read as unlit.
	//
	// Set to the STEADY value here, never to a flicker: the flicker is a
	// per-frame modulation owned by UpdateFlashlightBattery, and seeding it from
	// a toggle would make the beam jump to a random point of its own cycle every
	// time the switch was thrown.
	if (Flashlight)
	{
		Flashlight->SetIntensity(bOn ? FlashlightIntensity : 0.0f);
	}

	// Tell the GameMode on BOTH transitions. This hop used to live only inside
	// ForceFlashlightOff, so AGNThreat::OnPlayerFlashlight was only ever entered
	// with bOn == false — and its whole body is gated on bOn. The "the click is
	// a free tell" mechanic (GAMEPLAY_LOOP.md:277) was therefore unreachable code
	// that read as a working feature.
	//
	// ForceFlashlightOff is deliberately NOT called from here any more: it
	// already notifies and fires OnFlashlightToggled, so routing the OFF case
	// through it double-fired the event.
	if (UWorld* World = GetWorld())
	{
		if (AGrandpaNightGameMode* GM = World->GetAuthGameMode<AGrandpaNightGameMode>())
		{
			GM->NotifyFlashlightToggled(bOn, GetActorLocation(), GetActorForwardVector());
		}
	}

	// [GNLog] the toggle, the charge behind it, and the two rates that decide
	// what happens next. All three are on one line because the evidence question
	// is always the same three-part one: did it change, from what, at what price.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] flashlight %s battery=%.2f/%.2f (%.0f%%) band=%s drain=%.2f/s recover=%.2f/s"),
		bOn ? TEXT("on") : TEXT("off"),
		FlashlightBatterySeconds,
		FlashlightBatteryCapacity,
		GetFlashlightBatteryNormalized() * 100.0f,
		GNBatteryBandName(GetBatteryBand()),
		FlashlightBatteryDrainRate,
		FlashlightBatteryCapacity / FMath::Max(FlashlightBatteryRecovery, KINDA_SMALL_NUMBER));

	OnFlashlightToggled(bOn);
}

void AGNCharacter::ForceFlashlightOff()
{
	if (Flashlight)
	{
		Flashlight->SetIntensity(0.0f);
	}

	if (UWorld* World = GetWorld())
	{
		if (AGrandpaNightGameMode* GM = World->GetAuthGameMode<AGrandpaNightGameMode>())
		{
			GM->NotifyFlashlightToggled(false, GetActorLocation(), GetActorForwardVector());
		}
	}

	OnFlashlightToggled(false);
}

void AGNCharacter::SetListening(bool bActive)
{
	if (bListening == bActive || bDead)
	{
		return;
	}
	bListening = bActive;

	// While listening, the flashlight stays off: you need your ears, not eyes.
	if (bActive && bFlashlightOn)
	{
		SetFlashlight(false);
	}

	// Mutual exclusion with peek, and the order matters in both directions.
	// Starting to listen ends a peek first, because listening is about to kill
	// the light and a peek cannot outlive the torch; and SetFlashlight(false)
	// above already ends any peek, so ending it here as well is idempotent
	// rather than a second exit. Two verbs that both claim the body, the FOV
	// and the lean cannot both be true, and the cheapest place to enforce that
	// is the one that has to give way.
	if (bActive && bPeeking)
	{
		SetPeeking(false);
	}

	// Listening anchors you in place.
	if (UPawnMovementComponent* MoveComp = GetMovementComponent())
	{
		MoveComp->StopMovementImmediately();
	}

	// [GNLog] the verb, the resource and the rate, and — on the way out — what
	// the session actually cost. The cost is only knowable at the end, so it
	// cannot be on the start line; carrying the opening balance in a member
	// would be one more piece of state to keep in step, and the stamina pool is
	// the only thing that moved, so the end line reads it directly.
	if (bActive)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] listen start stamina=%.2f/%.2f drain=%.2f/s poolBuys=%.1fs fov=%.0f"),
			Stamina, SprintStaminaPool, ListenStaminaDrainRate,
			ListenStaminaDrainRate > 0.0f ? SprintStaminaPool / ListenStaminaDrainRate : 0.0f,
			ListenFOV);
	}
	else
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] listen end stamina=%.2f/%.2f battery=%.2f (listening is free of the torch)"),
			Stamina, SprintStaminaPool, FlashlightBatterySeconds);
	}

	OnListeningChanged(bActive);
}

void AGNCharacter::SetPeeking(bool bActive)
{
	if (bPeeking == bActive || bDead)
	{
		return;
	}

	// THE THREE REFUSALS, each with its own line. Every one is a NO-OP rather
	// than a partial entry, because a peek that half-happened — camera leaning,
	// no cost being paid — is a bug the player cannot report.
	if (bActive)
	{
		// Hiding claims the eyes: the torch is forced off on entry, so a peek
		// while hidden reports the cause rather than the symptom the light test
		// below would report. Same cause-first ordering as the listen refusal.
		if (bHiding)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek refused reason=hiding stamina=%.2f"),
				Stamina);
			return;
		}

		// Listening claims the eyes as well as the ears - SetListening forces the
		// torch off - so a peek while listening is refused before the light test
		// below, which would otherwise report the symptom (light-off) instead of
		// the cause. Reachable from a Blueprint even though the key path cannot
		// produce it: turning the light on now ends listening, so F-then-Q never
		// arrives here with bListening true.
		if (bListening)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek refused reason=listening stamina=%.2f"),
				Stamina);
			return;
		}

		// Peeking is looking, and looking here means the torch. Refused rather
		// than auto-enabling the light, because switching a light on behind the
		// player's back is a state change they never asked for and it fires the
		// GameMode notification — i.e. it tells Grandpa something.
		if (!bFlashlightOn)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek refused reason=light-off battery=%.2f"),
				FlashlightBatterySeconds);
			return;
		}
		if (bBatteryExhausted)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek refused reason=battery-exhausted rearmAt=%.2f"),
				FlashlightBatteryCapacity * BatteryRearmFraction);
			return;
		}
		// Belt and braces. SetPeeking is reachable from a Blueprint, and a
		// Blueprint that sets this before a light is assigned would otherwise
		// open an ability nothing is paying for.
		if (FlashlightBatterySeconds <= 0.0f)
		{
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek refused reason=no-charge"));
			return;
		}
	}

	bPeeking = bActive;

	if (bActive)
	{
		PeekElapsed = 0.0f;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek start battery=%.2f/%.2f drain=%.2f/s max=%.1fs lean=%.0fcm"),
			FlashlightBatterySeconds, FlashlightBatteryCapacity, FlashlightBatteryDrainRate,
			PeekMaxDuration, PeekLeanDistance);
	}
	else
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] peek end held=%.2fs battery=%.2f"),
			PeekElapsed, FlashlightBatterySeconds);
	}

	// Peek anchors you in place, for the same reason listening does: a lean you
	// can walk out of is not a lean.
	if (UPawnMovementComponent* MoveComp = GetMovementComponent())
	{
		MoveComp->StopMovementImmediately();
	}

	OnPeekingChanged(bActive);
}

void AGNCharacter::HandleListenStart()
{
	SetListening(true);
}

void AGNCharacter::HandleListenEnd()
{
	SetListening(false);
}

void AGNCharacter::HandlePeekStart()
{
	SetPeeking(true);
}

void AGNCharacter::HandlePeekEnd()
{
	SetPeeking(false);
}

void AGNCharacter::HandleCrouch()
{
	if (IsCrouched())
	{
		UnCrouch();
	}
	else
	{
		Crouch();
	}
}

void AGNCharacter::HandleSprintStart()
{
	SetSprintHeld(true);
}

void AGNCharacter::HandleSprintEnd()
{
	SetSprintHeld(false);
}

void AGNCharacter::SetChaseGateOpen(bool bOpen)
{
	// Idempotent on purpose. The GameMode calls this from a Tick that runs every
	// frame, and re-opening a gate that is already open must not re-clear the
	// lockout or re-broadcast the HUD step.
	if (bChaseGateOpen == bOpen)
	{
		return;
	}

	// D4: A CHASE FORCES THE HIDE OPEN. Entering cover during a beat would make
	// the beat toothless - the antagonist is hearing-only, so a hidden player
	// would simply be invisible to a Charge - and the design resolves the
	// interaction at the opening edge rather than teaching the threat about
	// cover. Called BEFORE the gate write so no frame has bHiding && open.
	if (bOpen)
	{
		ForceExitHide(TEXT("chase"));
	}

	bChaseGateOpen = bOpen;

	// Drop a held key when the chase ends so a chase that finishes mid-sprint
	// cannot leave the gate latched open on the next frame's state. The
	// exhaustion latch deliberately SURVIVES the gate: a player who emptied the
	// bar in CHASE_1 is still out of breath when the beat ends, and a chase that
	// restored full stamina on its way out would make the pool free.
	//
	// ⛔ AND THEN RE-RESOLVE THE GAIT, because dropping the key is only half of
	// what "the chase has ended" means. The old code stopped here, and the block
	// above delivers exactly what it promises and no more: the NEXT frame cannot
	// re-sprint. The frame the gate closed on was left holding whatever the last
	// Tick decided — bSprintActive stayed true and MaxWalkSpeed stayed 400, so
	// the character reported IsChaseSprintActive() == true and moved at sprint
	// speed with the gate shut. A state that is only corrected on the following
	// tick is a state that is briefly a lie, and the caller that just closed the
	// beat is entitled to ask the player whether he is still sprinting.
	//
	// ApplySprintGait is the same function UpdateSprint calls, NOT a second
	// write of MaxWalkSpeed. That is the whole reason it was extracted: one
	// writer, two entry points.
	//
	// This is deliberately the CLOSING edge only. The opening edge is left to the
	// next Tick on purpose — re-resolving there would engage bSprintActive
	// before UpdateSprint has run, UpdateSprint would then see no transition,
	// and the "[GNLog] chase sprint engaged" line would never print for a chase
	// that begins while Shift is already held. A one-frame delay on opening
	// delays the verb the player is trying to use, in the direction that costs
	// them nothing; a one-frame delay on closing leaves them moving at 400 cm/s
	// after the danger has ended, which is the defect this fixes.
	if (!bOpen)
	{
		bSprintHeld = false;

		// Unconditional, with no bDead guard, so the postcondition is
		// unconditional: after this returns, IsChaseSprintActive() is false and
		// the speed is the walk speed. A dead body reporting a live sprint is the
		// same class of lie, and UpdateSprint's bDead early-out would otherwise
		// leave bSprintActive stuck true forever for a pawn that died mid-sprint.
		ApplySprintGait();
	}
}

void AGNCharacter::SetSprintStaminaProfile(float InPoolSeconds, float InRecoverySeconds)
{
	// Both values are divisors somewhere: SprintStaminaPool in
	// GetStaminaNormalized, SprintStaminaRecovery in the recovery rate. A
	// designer or a data-driven beat that hands either a zero hands the HUD a
	// NaN or divides by zero mid-chase, so both are floored here rather than
	// trusted. KINDA_SMALL_NUMBER is the same floor the recovery rate already
	// used, so there is one number in the file rather than two.
	const float NewPool = FMath::Max(InPoolSeconds, KINDA_SMALL_NUMBER);
	const float NewRecovery = FMath::Max(InRecoverySeconds, KINDA_SMALL_NUMBER);

	// Rescale rather than refill. A beat that starts with a bigger pool should
	// hand the player proportionally more stamina, not a free top-up on top of
	// whatever they had left — otherwise changing the profile becomes the
	// cheapest way to recover, which is a second, invisible stamina source.
	const float PreviousNormalized = GetStaminaNormalized();
	SprintStaminaPool = NewPool;
	SprintStaminaRecovery = NewRecovery;
	Stamina = FMath::Clamp(PreviousNormalized * NewPool, 0.0f, NewPool);
}

void AGNCharacter::RefillSprintStamina()
{
	Stamina = SprintStaminaPool;
	bStaminaExhausted = false;
}

void AGNCharacter::SetSprintHeld(bool bHeld)
{
	// Intentionally does NOT check bChaseGateOpen. Holding Shift outside a chase
	// has to be a no-op rather than an error, because the player will do it
	// constantly; the gate is enforced in UpdateSprint where the speed is applied.
	bSprintHeld = bHeld;
}

// ===========================================================================
// HIDE / BREATH / PUDDLE - the DEFEND verbs.
//
// The state machine, the pool arbitration and the loudness derivations live on
// this side of the fence; AGNHideVolume and AGNPuddleVolume are dumb overlap
// reporters and hold no state, so "am I hidden" has exactly one answer and it
// is on the pawn. Design: _staging/roadmap/design_defend.md §2-§4.
// ===========================================================================

void AGNCharacter::RegisterHideVolume(AGNHideVolume* Volume)
{
	if (IsValid(Volume))
	{
		HideVolumesInRange.AddUnique(TWeakObjectPtr<AGNHideVolume>(Volume));
	}
}

void AGNCharacter::UnregisterHideVolume(AGNHideVolume* Volume)
{
	// Drop the volume AND every stale entry. Pruning here rather than in a
	// per-frame sweep keeps the list honest at the only moment it changes.
	HideVolumesInRange.RemoveAll([Volume](const TWeakObjectPtr<AGNHideVolume>& Weak)
	{
		return !Weak.IsValid() || Weak.Get() == Volume;
	});

	// Leaving the volume you are hiding in ends the hide. That is the
	// `left-volume` exit reason, and it is the difference between cover and a
	// buff you carry around the level.
	if (bHiding && CurrentHideVolume.Get() == Volume)
	{
		ExitHide(TEXT("left-volume"));
	}
}

void AGNCharacter::RegisterPuddleVolume(AGNPuddleVolume* Volume)
{
	if (IsValid(Volume))
	{
		PuddleVolumesInRange.AddUnique(TWeakObjectPtr<AGNPuddleVolume>(Volume));
	}
}

void AGNCharacter::UnregisterPuddleVolume(AGNPuddleVolume* Volume)
{
	PuddleVolumesInRange.RemoveAll([Volume](const TWeakObjectPtr<AGNPuddleVolume>& Weak)
	{
		return !Weak.IsValid() || Weak.Get() == Volume;
	});
}

void AGNCharacter::RegisterNoteActor(AGNNoteActor* Note)
{
	if (IsValid(Note))
	{
		NoteActorsInRange.AddUnique(TWeakObjectPtr<AGNNoteActor>(Note));
	}
}

void AGNCharacter::UnregisterNoteActor(AGNNoteActor* Note)
{
	// Same pruning contract as UnregisterHideVolume: drop the actor AND every
	// stale entry, so the list is honest at the only moment it changes.
	NoteActorsInRange.RemoveAll([Note](const TWeakObjectPtr<AGNNoteActor>& Weak)
	{
		return !Weak.IsValid() || Weak.Get() == Note;
	});
}

bool AGNCharacter::HasHideVolumeInRange() const
{
	for (const TWeakObjectPtr<AGNHideVolume>& Weak : HideVolumesInRange)
	{
		if (Weak.IsValid())
		{
			return true;
		}
	}
	return false;
}

float AGNCharacter::GetPuddleStrength() const
{
	// MAX, not sum: a shallow patch inside a deep one cannot lower the step,
	// and two overlapping puddles cannot add up past the authored 0..1 range.
	float Strength = 0.0f;
	for (const TWeakObjectPtr<AGNPuddleVolume>& Weak : PuddleVolumesInRange)
	{
		const AGNPuddleVolume* const Volume = Weak.Get();
		if (IsValid(Volume))
		{
			Strength = FMath::Max(Strength, FMath::Clamp(Volume->PuddleStrength, 0.0f, 1.0f));
		}
	}
	return Strength;
}

void AGNCharacter::SetRainMaskingFactor(float InFactor)
{
	// 0..1. Zero is a legal authored value ("total masking") and a negative
	// factor is not, because a negative loudness is clamped to zero by the
	// engine and would read as an invisibility bug rather than a typo.
	RainMaskingFactor = FMath::Clamp(InFactor, 0.0f, 1.0f);
}

void AGNCharacter::SetHiding(bool bActive)
{
	if (bHiding == bActive)
	{
		return;
	}

	if (!bActive)
	{
		ExitHide(TEXT("toggle"));
		return;
	}

	// THE REFUSALS, each a no-op with its own line (the SetPeeking pattern).
	if (bDead)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] hide refused reason=dead"));
		return;
	}
	if (bChaseGateOpen)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] hide refused reason=chase stamina=%.2f"),
			Stamina);
		return;
	}
	if (HideVolumesInRange.Num() == 0)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] hide refused reason=no-volume"));
		return;
	}

	// The nearest live volume, so a player standing between two covers enters
	// the one he is actually at.
	AGNHideVolume* Best = nullptr;
	float BestDistSq = TNumericLimits<float>::Max();
	for (const TWeakObjectPtr<AGNHideVolume>& Weak : HideVolumesInRange)
	{
		AGNHideVolume* const Volume = Weak.Get();
		if (!IsValid(Volume))
		{
			continue;
		}
		const float DistSq = FVector::DistSquared(GetActorLocation(), Volume->GetActorLocation());
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Best = Volume;
		}
	}
	if (Best == nullptr)
	{
		// The registry is non-empty but every entry is a destroyed actor.
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] hide refused reason=volume-lost"));
		return;
	}

	bHiding = true;
	HideElapsed = 0.0f;
	BreathNoiseTimer = 0.0f;
	CurrentHideVolume = Best;
	CurrentHideCameraDropCm = FMath::Max(Best->CameraDropCm, 0.0f);
	// The quiet-breath loudness is latched for the whole stay, from the LIVE
	// threat's hearing range. Re-latched at every hold start, so a range change
	// between stays is picked up by the next one.
	LatchedHideBreathLoudness = ResolveHideBreathLoudness();

	// The body anchors. Same call listen and peek use.
	if (UPawnMovementComponent* const MoveComp = GetMovementComponent())
	{
		MoveComp->StopMovementImmediately();
	}

	// A held peek cannot outlive the torch, and the torch is about to go off;
	// ending it here reports the real cause instead of the light test's symptom.
	if (bPeeking)
	{
		SetPeeking(false);
	}

	// A held sprint is dropped and the gait re-resolved, so the frame the hide
	// begins already moves at walk speed instead of waiting for the next Tick.
	bSprintHeld = false;
	ApplySprintGait();

	// A light in cover defeats the verb: it is the one thing that tells the
	// whole level where you are. This notifies the GameMode through the normal
	// path, so the click is not a silent state change.
	if (bFlashlightOn)
	{
		SetFlashlight(false);
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] hide enter volume=%s loc=%s drop=%.0fcm breath=%.4f stamina=%.2f"),
		*Best->HideId.ToString(), *GetActorLocation().ToCompactString(),
		CurrentHideCameraDropCm, LatchedHideBreathLoudness, Stamina);

	OnHidingChanged(true);
}

void AGNCharacter::ForceExitHide(FName Reason)
{
	if (bHiding)
	{
		ExitHide(Reason);
	}
}

void AGNCharacter::ExitHide(FName Reason)
{
	// Idempotent: TriggerDeath and a chase can both resolve on one frame, and
	// the hooks must fire exactly once.
	if (!bHiding && !bHoldingBreath)
	{
		return;
	}

	const bool bWasHolding = bHoldingBreath;
	const float HeldSeconds = HideElapsed;

	bHiding = false;
	bHoldingBreath = false;
	LatchedHideBreathLoudness = 0.0f;
	BreathHoldElapsed = 0.0f;
	BreathNoiseTimer = 0.0f;
	CurrentHideVolume = nullptr;
	CurrentHideCameraDropCm = 0.0f;

	// A VOLUNTARY RELEASE IS SILENT. No noise is emitted here on purpose: the
	// penalty noise is the forced exhale's, and only the forced exhale's.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] hide exit reason=%s held=%.2fs stamina=%.2f"),
		*Reason.ToString(), HeldSeconds, Stamina);

	OnHidingChanged(false);
	if (bWasHolding)
	{
		OnBreathHoldChanged(false);
	}
}

void AGNCharacter::SetHoldingBreath(bool bActive)
{
	if (bHoldingBreath == bActive)
	{
		return;
	}

	if (!bActive)
	{
		// VOLUNTARY RELEASE: silent, and the meter starts recovering on the
		// next Tick. No MakeNoiseForAI call, no counter, no lock.
		const float HeldSeconds = BreathHoldElapsed;
		bHoldingBreath = false;
		BreathHoldElapsed = 0.0f;
		BreathNoiseTimer = 0.0f;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] breath hold end held=%.2fs stamina=%.2f"),
			HeldSeconds, Stamina);
		OnBreathHoldChanged(false);
		return;
	}

	if (bDead)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] breath refused reason=dead"));
		return;
	}
	if (!bHiding)
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] breath refused reason=not-hiding"));
		return;
	}
	// The stutter-hold exploit: without a floor, hold 0.05 s, release, repeat
	// would make the meter free. 0.6 = 10 % of the pool.
	if (Stamina < MinBreathToHoldSeconds)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] breath refused reason=low-stamina stamina=%.2f min=%.2f"),
			Stamina, MinBreathToHoldSeconds);
		return;
	}

	// Holding breath is the deeper freeze: two drains must not stack, so a
	// listen ends here. Listening does NOT end the hide (see SetListening).
	if (bListening)
	{
		SetListening(false);
	}

	bHoldingBreath = true;
	BreathHoldElapsed = 0.0f;
	LatchedHideBreathLoudness = ResolveHideBreathLoudness();

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] breath hold start stamina=%.2f/%.2f drain=%.2f/s buys=%.1fs loudness=%.4f"),
		Stamina, SprintStaminaPool, BreathStaminaDrainRate,
		BreathStaminaDrainRate > 0.0f ? Stamina / BreathStaminaDrainRate : 0.0f,
		LatchedHideBreathLoudness);

	OnBreathHoldChanged(true);
}

float AGNCharacter::ResolveHideBreathLoudness() const
{
	// THE LIVE THREAT, not the CDO, when there is one: BP_Threat may override
	// HearingRange, and the chase lure already reads it live for that reason.
	// The CDO fallback exists for a headless fixture, where the GameMode was
	// spawned rather than installed as the world's AuthorityGameMode.
	if (const UWorld* const World = GetWorld())
	{
		if (const AGrandpaNightGameMode* const GM = World->GetAuthGameMode<AGrandpaNightGameMode>())
		{
			return GM->GetHideBreathLoudness();
		}
	}
	return ComputeHideBreathLoudness(HideBreathAudibleCm, GetDefault<AGNThreat>()->HearingRange);
}

float AGNCharacter::ResolveForcedExhaleLoudness() const
{
	// EXACTLY the stalk gate. The failure stalks and never charges, so it is
	// recoverable in principle; 1.0 (GAMEPLAY_LOOP.md:579) would be a 40 m
	// Charge trigger for one failed hold. Read off the live threat when there
	// is one, the CDO otherwise - the value has ONE owner and it is AGNThreat.
	if (const UWorld* const World = GetWorld())
	{
		if (const AGrandpaNightGameMode* const GM = World->GetAuthGameMode<AGrandpaNightGameMode>())
		{
			if (const AGNThreat* const Threat = GM->Threat)
			{
				return Threat->StalkHearingThreshold;
			}
		}
	}
	return GetDefault<AGNThreat>()->StalkHearingThreshold;
}

void AGNCharacter::EmitBreathNoise(float Loudness)
{
	// Record first (so a test reads what the pawn was ASKED to report, not a
	// recomputation of the formula), then forward to the real sense. Same
	// two-statement shape as ReportChaseLureNoise.
	++BreathNoiseCount;
	LastBreathNoiseLoudness = Loudness;
	MakeNoiseForAI(Loudness, GetActorLocation());
}

float AGNCharacter::GetStaminaNormalized() const
{
	// A designer zeroing the pool would divide by zero and hand the HUD a NaN.
	if (SprintStaminaPool <= 0.0f)
	{
		return 1.0f;
	}

	return FMath::Clamp(Stamina / SprintStaminaPool, 0.0f, 1.0f);
}

float AGNCharacter::ComputeGaitLoudness(float BaseLoudness, float CrouchedMultiplier,
	float SprintMultiplier, bool bSprinting, bool bCrouched)
{
	// GDD §2.2: "Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство."
	// 120/40 = 3.0, so sprinting triples the emitted footstep loudness.
	//
	// ORDER IS THE CONTRACT: crouch first, then sprint. A crouch-sprint (a table
	// bug, or a future verb) therefore pays both multipliers, and the emitted
	// number is the product. Both callers below go through THIS function, so the
	// getter cannot drift from the emit path - the failure GNCharacter.h's noise
	// section used to claim was impossible while it was two hand-copied blocks.
	const float GaitLoudness = bCrouched
		? BaseLoudness * CrouchedMultiplier
		: BaseLoudness;

	return bSprinting ? GaitLoudness * SprintMultiplier : GaitLoudness;
}

float AGNCharacter::GetGaitNoiseLoudness(bool bSprinting, bool bCrouched) const
{
	// Forwards to the one implementation. EmitFootstepNoise calls the same
	// function, so asserting through this getter is asserting the shipped path -
	// not a mirror of it.
	//
	// Two multipliers compose on top of the gait, and they are applied HERE so
	// there is one ladder and not a second: rain masks every step, and standing
	// water betrays it. At the defaults this getter returns the authored
	// 0.2475 / 0.55 / 1.65 unchanged - RainMaskingFactor is 1.0 on the
	// character and the authored 0.75 is the GameMode's, pushed at night start.
	// IsInPuddle() is max-over-volumes, so a shallow patch inside a deep one
	// cannot lower the step.
	return ComposeFootstepLoudness(
		ComputeGaitLoudness(FootstepNoiseLoudness, CrouchedNoiseMultiplier,
			SprintNoiseLoudnessMultiplier, bSprinting, bCrouched),
		RainMaskingFactor, IsInPuddle(), PuddleNoiseMultiplier);
}

float AGNCharacter::ComposeFootstepLoudness(float GaitLoudness, float InRainMaskingFactor,
	bool bInPuddle, float InPuddleNoiseMultiplier)
{
	// Order is the contract, same as ComputeGaitLoudness: rain first, then the
	// puddle. A negative or absurd factor is clamped rather than trusted,
	// because a designer -1 would emit a negative loudness that the engine
	// clamps to 0, i.e. a magic invisibility cloak that reads as a typo.
	const float Rain = FMath::Clamp(InRainMaskingFactor, 0.0f, 1.0f);
	const float Puddle = bInPuddle ? FMath::Max(InPuddleNoiseMultiplier, 0.0f) : 1.0f;
	return GaitLoudness * Rain * Puddle;
}

float AGNCharacter::ComputeHideBreathLoudness(float AudibleCm, float HearingRangeCm)
{
	// GDD.md:92: «В укрытии дыхание Игната слышно Деду, если тот в 3 м». The
	// engine's model is linear (audible = HearingRange * Loudness), so the
	// emitted loudness that makes that sentence true is audibleCm / range.
	// 300 / 4000 = 0.075 at the shipped defaults, which is BELOW
	// StalkHearingThreshold 0.30 - breathing refreshes his fix, it does not
	// start a hunt. The floor keeps a zeroed range from dividing by zero; a
	// zero range already means a deaf threat, and the loudness it produces is
	// deliberately clamped by the engine, not by a second rule here.
	return AudibleCm / FMath::Max(HearingRangeCm, KINDA_SMALL_NUMBER);
}

// ===========================================================================
// THE BATTERY. Pure model first, then the one stateful step that runs it.
// ===========================================================================

float AGNCharacter::IntegrateBatteryCharge(float InCharge, float InCapacity, float InRecoverSeconds,
	float InDrainRate, bool bSpending, bool bRecovering, float DeltaSeconds)
{
	// A frame that is zero, negative or not finite is not a frame. A paused game
	// hands 0, a dilated first frame can hand something large, and a NaN from
	// upstream would otherwise propagate into the charge and then into every
	// clamped value derived from it — a NaN survives FMath::Clamp, so the
	// "never negative, never above capacity" guarantees below are exactly the
	// guarantees that a NaN would break. FMath::IsFinite is the engine's own
	// check, and the SprintStaminaProfile comment already established
	// KINDA_SMALL_NUMBER as this file's floor for "a designer typed zero".
	if (!FMath::IsFinite(DeltaSeconds) || DeltaSeconds <= 0.0f)
	{
		return FMath::Clamp(InCharge, 0.0f, FMath::Max(InCapacity, 0.0f));
	}

	// A capacity of zero or less means there is no battery to model. Returning
	// the clamped input rather than a bare 0 is deliberate: the caller stores
	// the result in FlashlightBatterySeconds and every consumer divides it by
	// the capacity, so a 0 there is a NaN at the HUD.
	const float Capacity = FMath::Max(InCapacity, 0.0f);
	float Charge = FMath::Clamp(InCharge, 0.0f, Capacity);

	// Priority is spending, then recovering, then neither. A caller that passes
	// both true is asking for both; draining and refilling in the same step
	// would let a torch that is somehow both lit and idle make progress, and the
	// honest resolution is that spending wins because it is the one the player
	// is paying for.
	//
	// DRAIN AND RECOVERY RATES ARE BOTH FLOORED HERE rather than trusted. A
	// tunable is a designer-facing number and a designer-facing number can be
	// zero or negative: a negative drain would mean the torch CHARGES while it is
	// burning, which is strictly worse than one that drains too fast, because it
	// is invisible in a short session. KINDA_SMALL_NUMBER is the floor this file
	// already applies for exactly this in SetSprintStaminaProfile.
	if (bSpending)
	{
		Charge -= FMath::Max(InDrainRate, 0.0f) * DeltaSeconds;
	}
	else if (bRecovering)
	{
		// RECOVERY IS DERIVED HERE, from the capacity and the authored recovery
		// time, rather than passed in as a rate. That is the point of taking
		// InRecoverSeconds: a caller cannot hand a rate that disagrees with the
		// FlashlightBatteryRecovery it also exposes to designers, so the 50 %
		// break-even duty cycle in the header cannot be broken by a bad call.
		//
		// The divisor is floored for the same reason the stamina recovery rate is
		// (see UpdateSprint): a recovery time of 0 is a divide by zero, not an
		// infinite refill speed.
		const float RecoverRate = Capacity / FMath::Max(InRecoverSeconds, KINDA_SMALL_NUMBER);
		Charge += FMath::Max(RecoverRate, 0.0f) * DeltaSeconds;
	}

	// The two clamps the tests pin, and the reason the bounds are ordered after
	// the capacity is floored rather than trusted from the caller: a NEGATIVE
	// capacity would turn the upper bound negative and invert the interval.
	return FMath::Clamp(Charge, 0.0f, Capacity);
}

EGNBatteryBand AGNCharacter::ClassifyBattery(float Normalized, float LowThreshold, float CriticalThreshold)
{
	// Not finite is treated as EMPTY rather than Full. A HUD that renders a
	// NaN-backed bar paints an arbitrary colour; a HUD that renders "empty" for
	// a value it cannot read is merely conservative, and the band edge it fires
	// is a cue for the audio layer to play the warning, which is the right guess.
	if (!FMath::IsFinite(Normalized))
	{
		return EGNBatteryBand::Empty;
	}

	// The two boundaries are ordered against EACH OTHER, for the same reason
	// IntegrateBatteryCharge floors its capacity: a designer who sets Low below
	// Critical would otherwise get a band that is unreachable, and an
	// unreachable band is a state the code can enter but the HUD cannot render.
	//
	// The previous version only clamped both to >= 0 and never compared them,
	// while the comment above claimed they were "ordered before they are
	// compared". With the SHIPPED values - Low 0.20, Critical 0.05
	// (GNCharacter.h:886/:891) - that happened to be correct, so the bug was
	// invisible until a test swept all 100 bands: with the pair written the other
	// way round (Low 0.05, Critical 0.20) the mask came back 0x5 - only Full and
	// Critical reachable, and the entire Low band was dead. This paragraph used to
	// quote the shipped pair backwards, which made the sort's own justification
	// unreadable in exactly the way the paragraph is warning about.
	//
	// Ordered by VALUE, not by argument position: Critical is the lower
	// boundary, so the smaller of the two becomes Critical and the larger
	// becomes Low. That keeps all four bands reachable whatever a designer types.
	const float LowRaw = FMath::Max(LowThreshold, 0.0f);
	const float CriticalRaw = FMath::Max(CriticalThreshold, 0.0f);
	const float Low = FMath::Max(LowRaw, CriticalRaw);
	const float Critical = FMath::Min(LowRaw, CriticalRaw);

	if (Normalized <= 0.0f)
	{
		return EGNBatteryBand::Empty;
	}
	if (Normalized < Critical)
	{
		return EGNBatteryBand::Critical;
	}
	if (Normalized < Low)
	{
		return EGNBatteryBand::Low;
	}
	return EGNBatteryBand::Full;
}

float AGNCharacter::ComputeFlashlightIntensity(float BaseIntensity, float FlickerFloor, float FlickerPhase01)
{
	if (!FMath::IsFinite(BaseIntensity) || BaseIntensity <= 0.0f)
	{
		return 0.0f;
	}

	// The phase is wrapped rather than trusted, so a caller that passes seconds
	// instead of a 0..1 sawtooth gets a still image rather than a beam pinned to
	// a constant. FMath::Frac is negative-input safe by wrapping, and the range
	// is the reason the output is reproducible: the same phase always gives the
	// same intensity, which is what lets the test sweep it.
	const float Phase = FMath::Frac(FMath::IsFinite(FlickerPhase01) ? FlickerPhase01 : 0.0f);

	// A half-cosine, not a sine and not a random value. A sine spends half its
	// cycle bright and half dim, which reads as a slow swell; a half-cosine
	// spends most of its cycle near full with fast, narrow dropouts, which is
	// what a bulb losing contact actually looks like. FMath::Cos is in radians.
	//
	// UE_TWO_PI and not PI: UE 5.8 does not define a bare PI at all. The macros
	// that exist in UnrealMathUtility.h are UE_PI (:129), UE_TWO_PI (:152) and
	// UE_PI_SQUARED (:153), and 2*PI is literally what UE_TWO_PI is for, so
	// writing `2.0f * PI` would be a compile error rather than a style note.
	const float Dip = 0.5f - 0.5f * FMath::Cos(UE_TWO_PI * Phase);

	// The floor is clamped into 0..1 AND the result is clamped again at the end.
	// Either alone is insufficient: a floor above 1 would make the "dimmest" beam
	// brighter than the steady one, and a negative floor would drive the beam
	// negative and invert its attenuation.
	const float Floor = FMath::Clamp(FlickerFloor, 0.0f, 1.0f);
	const float Scaled = FMath::Lerp(1.0f, Floor, Dip);

	return FMath::Clamp(BaseIntensity * Scaled, 0.0f, BaseIntensity);
}

float AGNCharacter::GetFlashlightBatteryNormalized() const
{
	// The same zero-safe contract as GetStaminaNormalized, and for the same
	// reason: FlashlightBatteryCapacity is a divisor, a designer can set it to
	// zero, and a NaN in a BlueprintPure is unrecoverable on screen.
	// "Full" is the right answer for a zero capacity, matching that function:
	// nothing is draining a battery that does not exist, and 0 would render as
	// «you are out of charge», which is a gameplay statement with no evidence.
	if (FlashlightBatteryCapacity <= 0.0f)
	{
		return 1.0f;
	}

	return FMath::Clamp(FlashlightBatterySeconds / FlashlightBatteryCapacity, 0.0f, 1.0f);
}

EGNBatteryBand AGNCharacter::GetBatteryBand() const
{
	return ClassifyBattery(GetFlashlightBatteryNormalized(), BatteryLowFraction, BatteryCriticalFraction);
}

void AGNCharacter::AddFlashlightCharge(float Seconds)
{
	// A negative pickup is a mis-wired trigger, not a feature. Ignored with a
	// line rather than clamped, because silently turning a -480 into a +480
	// would be worse than refusing: a trigger volume that fires with a negative
	// literal would otherwise be a battery *drain* nobody could see.
	if (!FMath::IsFinite(Seconds) || Seconds <= 0.0f)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] battery pickup refused seconds=%.2f (must be finite and positive)"),
			Seconds);
		return;
	}

	// GDD.md:91 «батарейки собираются по уровню». Clamped at the capacity rather
	// than allowed to overflow, so a generous pickup wastes its surplus instead
	// of banking it — otherwise the optimal play is to hoard, and the battery
	// stops being a budget.
	const float Before = FlashlightBatterySeconds;
	FlashlightBatterySeconds = FMath::Min(FlashlightBatteryCapacity, FlashlightBatterySeconds + Seconds);

	// A pickup is the one thing besides recovery that clears the latch, and it
	// clears it ONLY if the charge it left behind is actually above the re-arm
	// line. A 1-second pickup into an empty battery must not be a free full
	// battery, so the same predicate recovery uses is applied here.
	const float RearmAt = FlashlightBatteryCapacity * BatteryRearmFraction;
	if (bBatteryExhausted && FlashlightBatterySeconds >= RearmAt)
	{
		bBatteryExhausted = false;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] battery re-armed by pickup charge=%.2f rearmAt=%.2f"),
			FlashlightBatterySeconds, RearmAt);
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] battery pickup added=%.2f charge=%.2f/%.2f (%.0f%%) wasted=%.2f"),
		FlashlightBatterySeconds - Before,
		FlashlightBatterySeconds, FlashlightBatteryCapacity,
		GetFlashlightBatteryNormalized() * 100.0f,
		FMath::Max(0.0f, (Before + Seconds) - FlashlightBatteryCapacity));
}

void AGNCharacter::UpdateFlashlightBattery(float DeltaSeconds)
{
	if (bDead)
	{
		return;
	}

	// A CAPACITY OF ZERO MEANS THERE IS NO BATTERY TO MODEL, and the state machine
	// below must not run on it. With capacity 0, charge is 0 from BeginPlay, so
	// the exhaustion test fired on the first update - reporting "battery exhausted"
	// and OnBatteryExhausted while the gauge read Full (GetFlashlightBatteryNormalized
	// returns 1.0 for capacity <= 0) - and the re-arm test `charge >= 0` cleared the
	// latch on the next frame, i.e. a ~30 Hz strobe of both log lines and a torch
	// that could not stay lit. Zero capacity is already defended in three other
	// places (GetStaminaNormalized, GetFlashlightBatteryNormalized,
	// SetSprintStaminaProfile); this is the fourth and it was the missing one.
	if (FlashlightBatteryCapacity <= 0.0f)
	{
		return;
	}

	const EGNBatteryBand BandBefore = GetBatteryBand();

	// THE SPENDING PREDICATE. A peek spends the battery even though the beam is
	// a separate concern, because peeking IS looking and looking is paid for out
	// of the same charge. The converse also holds and is the important half: a
	// lit torch with no peek still spends. There is no third case — the player
	// either has eyes in use or does not.
	const bool bSpending = bFlashlightOn || bPeeking;
	const bool bRecovering = !bSpending;

	FlashlightBatterySeconds = IntegrateBatteryCharge(
		FlashlightBatterySeconds, FlashlightBatteryCapacity, FlashlightBatteryRecovery,
		FlashlightBatteryDrainRate, bSpending, bRecovering, DeltaSeconds);

	// --- recovery re-arm, and the hard cutoff ---
	//
	// Both directions are here rather than split across the two call sites, so
	// there is exactly one place that can clear bBatteryExhausted and exactly one
	// that can set it. The recovery test runs BEFORE the exhaustion test on
	// purpose: a player who lets the battery recover past the re-arm line and
	// then, on the same frame, a huge DeltaSeconds drained it again should not be
	// told they are out of charge when they have charge. In practice that needs a
	// one-frame hitch at exactly the wrong moment, and "needs a hitch" is not a
	// reason to ship an order that is wrong on a normal frame.
	const float RearmAt = FlashlightBatteryCapacity * BatteryRearmFraction;

	if (bBatteryExhausted)
	{
		if (FlashlightBatterySeconds >= RearmAt)
		{
			bBatteryExhausted = false;
			UE_LOG(LogGNLog, Log, TEXT("[GNLog] battery re-armed charge=%.2f/%.2f (%.0f%%) rearmAt=%.2f"),
				FlashlightBatterySeconds, FlashlightBatteryCapacity,
				GetFlashlightBatteryNormalized() * 100.0f, RearmAt);
		}
	}
	else if (FlashlightBatterySeconds <= 0.0f)
	{
		// THE HARD CUTOFF, and the consequence is DELIBERATE and it is
		// opportunity cost rather than death. Grandpa does not get stronger and
		// the player is not killed: the torch goes out and stays out until the
		// charge climbs back to BatteryRearmFraction, which from empty is
		// 0.20 * 480 = 96 units at 480/240 = 2.0 units/s, i.e. 48 s of enforced
		// dark out of a 480 s night — 10 %.
		//
		// It has to be a window and not a penalty. An instant death would be a
		// deathtrap with no counterplay, and the objective's own evidence list
		// wants the failure mode PROVABLE, which a death is not: a window is
		// measurable (48 s), a death is a boolean. And 48 s is survivable only
		// because listening costs no battery, so the two rules are one design:
		// the torch is the pressure, the ears are the floor.
		bBatteryExhausted = true;

		// Peek first, then the light. Both log, and both would otherwise log
		// "the light went out" without saying the peek also ended — the order
		// makes the two lines read in the order the player experienced them.
		if (bPeeking)
		{
			SetPeeking(false);
		}
		if (bFlashlightOn)
		{
			bFlashlightOn = false;
			ForceFlashlightOff();
		}

		// The one-shot sting, distinct from OnFlashlightToggled(false) because the
		// player did not turn anything off.
		OnBatteryExhausted();

		// DarkSeconds is the enforced dark window, computed rather than asserted,
		// so retuning the capacity, the recovery or the re-arm fraction moves the
		// number in the log with them. It is the SAME rate IntegrateBatteryCharge
		// derives (capacity / recovery), so the line can never quote a window the
		// simulation does not actually impose. At the shipped 480 / 240 that is
		// 2.0 units/s, so 96 units of re-arm is 48 s.
		const float RecoveryRate = FlashlightBatteryCapacity
			/ FMath::Max(FlashlightBatteryRecovery, KINDA_SMALL_NUMBER);
		const float DarkSeconds = RecoveryRate > KINDA_SMALL_NUMBER
			? RearmAt / RecoveryRate
			: 0.0f;

		UE_LOG(LogGNLog, Log, TEXT("[GNLog] battery exhausted darkFor=%.0fs (rearm at %.0f%%) listenIsStillAvailable=1"),
			DarkSeconds, BatteryRearmFraction * 100.0f);
	}

	// --- the band edge ---
	//
	// Driven off two CLASSIFICATIONS of the same instant, not off a cached
	// "last band" member: BandBefore and BandAfter are both recomputed here, one
	// before the integration step and one after, so the edge is a pure comparison
	// with no stored state that can desynchronise from the charge. (A cached
	// LastBatteryBand is what this replaced, and it was write-only — the value
	// was assigned on every edge and read by nothing, because BandBefore already
	// carried the information. Dead state in a resource model is how a gauge ends
	// up a frame behind the thing it is measuring.)
	//
	// It is also what stops the beam, the noise and the HUD gauge from changing
	// state on three different frames: three independent threshold tests in three
	// places is exactly how a widget ends up amber while the beam is still steady.
	const EGNBatteryBand BandAfter = GetBatteryBand();
	if (BandAfter != BandBefore)
	{
		OnBatteryBandChanged(BandAfter, BandBefore);
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] battery band %s -> %s charge=%.2f/%.2f (%.0f%%)"),
			GNBatteryBandName(BandBefore), GNBatteryBandName(BandAfter),
			FlashlightBatterySeconds, FlashlightBatteryCapacity,
			GetFlashlightBatteryNormalized() * 100.0f);
	}

	// --- the dying bulb ---
	//
	// Two things happen in the low bands, and they are separate because they have
	// different rates: the BEAM is modulated every frame, the NOISE is emitted on
	// a timer. A per-frame ReportNoiseEvent would be 60 events/s at 0.35
	// loudness, which is louder than a walk in aggregate and would make a dying
	// battery the most dangerous thing in the game.
	//
	// The intensity is written directly and NEVER through SetFlashlight, because
	// SetFlashlight re-notifies the GameMode and re-fires OnFlashlightToggled.
	// Routing the flicker through it would call AGNThreat::OnPlayerFlashlight
	// sixty times a second, and that function primes his target
	// (GNThreat.cpp:1914-1930; the priming block is :1926-1928), so a low
	// battery would hand him the player's
	// position as a strobe.
	const bool bFlickering = bFlashlightOn && (BandAfter == EGNBatteryBand::Low || BandAfter == EGNBatteryBand::Critical);
	// The beam is written EVERY FRAME while it is lit, and the value is
	// recomputed rather than compared against the component's current one.
	//
	// The reason there is no `Flashlight->Intensity` read and no "only write on a
	// change" guard here: ULightComponent has SetIntensity (LightComponent.h:286)
	// but NO GetIntensity in 5.8, so a change-detecting write would have to read
	// the UPROPERTY member (LightComponentBase.h:36-37) directly, and the
	// steady case would then depend on a value written by some other function.
	// Recomputing is one float write per lit frame, which any animated light
	// already costs, and it makes the steady beam correct by construction instead
	// of by a restore branch that can be forgotten.
	//
	// Nothing is written while the light is off: SetFlashlight(false) and
	// ForceFlashlightOff() already put 0 there, and re-asserting it every frame
	// would be a write whose only effect is to dirty the render state.
	if (Flashlight && bFlashlightOn)
	{
		// ui_spec §4.3 fixes both rates: ~7 Hz in the low band, ~12 Hz in the
		// critical one, and requires the UI strip to share the beam's rate so the
		// player learns one signal. The widget must therefore read these two
		// properties and not own a copy of the numbers.
		const float Hz = bFlickering
			? ((BandAfter == EGNBatteryBand::Critical) ? BatteryFlickerHzCritical : BatteryFlickerHz)
			: 0.0f;

		// Driven off the world clock rather than an accumulated float, so the
		// flicker is frame-rate independent: at 30 fps and 144 fps the bulb
		// stutters at the same 7 Hz instead of at half or five times the rate.
		const float Seconds = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0f;
		Flashlight->SetIntensity(bFlickering
			? ComputeFlashlightIntensity(FlashlightIntensity, BatteryFlickerFloor, Seconds * FMath::Max(Hz, 0.0f))
			: FlashlightIntensity);
	}

	// Belt and braces: the torch is forced off on hide entry and refused back
	// on, so bFlickering is already false while hidden. The cost of the guard
	// is one bool and the failure it prevents - an electrical whine reporting
	// the player's position from cover - would be silent.
	if (bFlickering && !bHiding)
	{
		// The immediate report on entering the band, then the repeats. Gated on
		// the interval rather than on the band edge alone because a single report
		// tells the player nothing about how long the light has been dying, and
		// a rhythm is what a dying bulb sounds like.
		DyingNoiseTimer += DeltaSeconds;
		if (DyingNoiseTimer >= FMath::Max(DyingFlashlightNoiseInterval, KINDA_SMALL_NUMBER))
		{
			DyingNoiseTimer = 0.0f;
			// 0.35 is above StalkHearingThreshold 0.30 (GNThreat.h:50) and below
			// ChargeHearingThreshold 0.75 (GNThreat.h:66): a dying torch makes him
			// come, and never makes him charge. It rides the same
			// UAISense_Hearing::ReportNoiseEvent path as a footstep, so it needs
			// no change in GNThreat and is heard by the code that is already there.
			MakeNoiseForAI(DyingFlashlightNoiseLoudness, GetActorLocation());
		}
	}
	else
	{
		// Reset, not decrement: carrying a partial interval across a flicker
		// would make the first report after a band entry arrive early.
		DyingNoiseTimer = 0.0f;
	}

	// --- the gauge push, quantized like the stamina bar ---
	const int32 BatteryStep = FMath::FloorToInt(GetFlashlightBatteryNormalized() * 20.0f);
	if (BatteryStep != LastBatteryStep)
	{
		LastBatteryStep = BatteryStep;
		OnBatteryChanged(GetFlashlightBatteryNormalized());
	}
}

void AGNCharacter::EmitFootstepNoise()
{
	// GDD §2.2: "Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство."
	// 120/40 = 3.0, so sprinting triples the emitted loudness.
	//
	// RESOLVED 2026-09-26 — the "KNOWN GAP" note that used to sit here is
	// STALE and was actively dangerous: it claimed the loudness axis was severed
	// and this multiplier inert. Both are false, and believing either would have
	// meant deleting the 3.0 that is the only reason GDD §2.2's 120 m is true.
	// Verified against source, not assumed:
	//   - AGNThreat::OnPerceptionUpdated now reads Stimulus.Strength into
	//     LastNoiseLoudness (GNThreat.cpp:1880) and consumes both thresholds
	//     (GNThreat.cpp:1889-1891). The axis is live.
	//   - UE's model is audible = HearingRange * Loudness, linear, no ceiling:
	//     AISense_Hearing.cpp:147. The MaxRange clamp at :152 is INACTIVE here
	//     because ReportNoiseEvent is called with 4 args above, so MaxRange
	//     defaults to 0 = unlimited (AISense_Hearing.h:106).
	//   - HearingRange is a UPROPERTY (GNThreat.h:97) but its shipped default is
	//     still 4000 cm, giving walk 22 m rather than the GDD's 40 m. Raising it
	//     to 7273 would deliver 40 m and 120 m simultaneously, but it changes how
	//     far he hears on the already-built L_ParkNight, so it is a measured
	//     tuning decision for a deliberate pass - see GNThreat.h:91-95. It is
	//     deliberately NOT folded in here.
	// With the axis live the four gaits separate cleanly against the
	// existing thresholds (0.3 stalk / 0.75 charge). CORRECTED 2026-09-27: the
	// word "inaudible" that used to sit against crouch here was false, and
	// believed it would misdescribe the stealth contract. OnPerceptionUpdated
	// refreshes LastKnownNoiseLocation for EVERY successfully sensed noise
	// (GNThreat.cpp:1879-1882) and only the PROMOTION is threshold-gated
	// (:1889-1891). So a crouch step at 0.2475 is tracked — if he is already
	// Stalking he will creep to it — it just does not pull him out of Wander.
	// That is GAMEPLAY_LOOP.md §3.5's table, and the honest summary is:
	//   crouch 0.2475 -> tracked, no promotion
	//   walk   0.55   -> tracked, promotes to Stalk      (>= 0.3)
	//   land   0.9    -> tracked, promotes to Charge     (>= 0.75)
	//   sprint 1.65   -> tracked, promotes to Charge     (>= 0.75)
	// The getter, not a second copy of the ladder: it is the one place the
	// rain and puddle multipliers compose, so the value a test reads off the
	// CDO is the value this call site emits.
	const float Loudness = GetGaitNoiseLoudness(bSprintActive, IsCrouched());

	// [GNLog] the gait, the number it went out at, and the multiplier that
	// produced it. Gated on BOTH a loudness change and a 100 cm cooldown from
	// the last logged step, because a sprint step is 3x a walk step and that
	// transition is the informative event — a per-footstep line would be ~3/s of
	// log for the whole night and would bury it.
	//
	// The 0.75 charge threshold is NOT compared here, and that is deliberate:
	// ChargeHearingThreshold is AGNThreat's (GNThreat.h:66) and it is compared
	// where it is owned, in OnPerceptionUpdated (GNThreat.cpp:1862) and the
	// Stalk commit (:1901-1903), both of which already log through
	// `[GNLog] threat state`. Printing a second copy of the threshold in the
	// character would be the same number with two owners, which is the exact
	// class of bug this pass exists to remove.
	if (!FMath::IsNearlyEqual(Loudness, LastLoggedGaitLoudness)
		&& FVector::Dist(GetActorLocation(), LastFootstepLogLocation) >= FootstepLogCooldownDistance)
	{
		LastLoggedGaitLoudness = Loudness;
		LastFootstepLogLocation = GetActorLocation();
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase noise gait=%s loudness=%.4f sprintMult=%.2f"),
			bSprintActive ? TEXT("sprint") : (IsCrouched() ? TEXT("crouch") : TEXT("walk")),
			Loudness,
			SprintNoiseLoudnessMultiplier);
	}

	// Real hearing-sense event: registered by Grandpa's AI Perception.
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);
}

void AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)
{
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);
}

void AGNCharacter::ReportChaseLureNoise(float Loudness)
{
	// Deliberately two statements: record first (so a test can read what the
	// beat ASKED for), then forward. The report itself stays on this side of
	// the fence so ReportNoiseEvent keeps exactly one owner (see the header
	// comment).
	LastChaseNoiseLoudness = Loudness;
	MakeNoiseForAI(Loudness, GetActorLocation());
}

void AGNCharacter::TriggerDeath()
{
	// Idempotent by contract: the lethal beam and the proximity check can both
	// resolve in one frame, and the fall check in Landed() can land on the same
	// frame as either. The second call must do nothing at all — in particular
	// OnDeath() must fire exactly once, because the BP death presentation is
	// not idempotent.
	if (bDead)
	{
		return;
	}

	// bDead latches before anything else, and every step below depends on it.
	// It is what stops Tick() emitting footstep noise from a corpse (:118),
	// what makes IsDead() true for the AI's TransitionCheck guard, and what
	// makes the whole function re-entrant-safe.
	bDead = true;

	// The ability states are cleared by assignment, NOT by calling their
	// setters. Both setters early-return on bDead, which is correct for a
	// player-initiated change and wrong here: a corpse must not be left mid-listen
	// or mid-lean with the camera frozen 40 cm to the right and the FOV at 74.
	// Writing the flags directly is the only way to guarantee the release, and
	// the hooks are still fired so the vignette and the audio layer unwind.
	if (bPeeking)
	{
		bPeeking = false;
		OnPeekingChanged(false);
	}
	if (bListening)
	{
		bListening = false;
		OnListeningChanged(false);
	}

	// Death leaves cover, audibly in the log and silently in the world: the
	// hide's exit is not a noise the threat needs, because the death beat is
	// already the loudest event in the night. ExitHide is used rather than
	// calling SetHiding(false), because the setter early-returns on bDead -
	// exactly the reason peek and listen are cleared by assignment above.
	if (bHiding || bHoldingBreath)
	{
		ExitHide(TEXT("death"));
	}

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		DisableInput(PC);
	}

	// Not SetFlashlight(false): that early-returns on bDead and would leave the
	// torch burning on a dead body, with no OnFlashlightToggled for the audio
	// layer. The order here is deliberate and is the fix for the coupling noted
	// in BUILD_ORDER.md T1.2.
	if (bFlashlightOn)
	{
		bFlashlightOn = false;
		ForceFlashlightOff();
	}

	if (UWorld* World = GetWorld())
	{
		if (AGrandpaNightGameMode* GM = World->GetAuthGameMode<AGrandpaNightGameMode>())
		{
			GM->NotifyPlayerDied();
		}
	}

	OnDeath();
}
