// Night with Grandpa — GameMode implementation.

#include "GrandpaNightGameMode.h"

#include "Character/GNCharacter.h"
#include "GNAudioDirector.h"
#include "GNAudioPlayMap.h"
#include "GNMenuPlayerController.h"
#include "GNMenuSystem.h"
#include "GNMenuWidget.h"
#include "GNNitCalibration.h"
#include "GNThreat.h"
#include "GNShotDirector.h"
#include "GNCutsceneEndpoint.h"
#include "GNHudWidget.h"
#include "GNLoadingScreen.h"
#include "GNGameUserSettings.h"
#include "GNDifficultyProfile.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
// UPackage is only forward-declared by Engine/World.h; BeginNightLoadingScreen
// calls GetOutermost()->GetName() and needs the complete type.
#include "UObject/Package.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Misc/Parse.h"
#include "GameFramework/Controller.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
// For AWorldSettings::KillZ, which the dawn gate reads as the world's own kill
// plane. KillZ is a verified public `float` UPROPERTY on AWorldSettings —
// "any actor falling below this level gets destroyed" (Epic 5.8 API docs,
// /Engine/Source/Runtime/Engine/Classes/GameFramework/WorldSettings.h) — but see
// the kill-plane comment at EvaluateDawnGate below for why reading it ALONE
// would not catch the defect this gate exists to fix.
#include "GameFramework/WorldSettings.h"

// The project's own log category, declared at GNAudioDirector.h:75. Every line
// below is prefixed [GNLog] so one grep over Saved/Logs recovers the whole
// terminal-state history — the same convention GNThreat.cpp uses.
//
// Stable per-state name. Not UEnum::GetValueAsString: that resolves
// StaticEnum<EGNTerminalState>(), which does not link in this module, which is
// the same reason GNThreat.cpp:26-37 hand-rolls its table.
//
// DELIBERATELY NOT NAMED GNTerminalStateName. AGrandpaNightGameMode declares a
// static member of exactly that name (it is private, so it is not callable from
// outside, but name lookup inside a member function does not care about
// access — it finds the member first). A file-static function of the same name
// would therefore be shadowed at every call site inside this class, and
// AGrandpaNightGameMode::GNTerminalStateName's own body would resolve to itself.
// The name differs by one letter for that reason and no other.
static const TCHAR* GNTerminalStateLabel(EGNTerminalState State)
{
	switch (State)
	{
	case EGNTerminalState::None:      return TEXT("None");
	case EGNTerminalState::Jumpscare: return TEXT("Jumpscare");
	case EGNTerminalState::Death:     return TEXT("Death");
	case EGNTerminalState::Win:       return TEXT("Win");
	case EGNTerminalState::Lose:      return TEXT("Lose");
	default:                          return TEXT("Unknown");
	}
}

const TCHAR* AGrandpaNightGameMode::GNTerminalStateName(EGNTerminalState State)
{
	return GNTerminalStateLabel(State);
}

AGrandpaNightGameMode::AGrandpaNightGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	// Default pawn set in level Blueprint (BP_GNCharacter); keep Character here
	// so any level can override with a Blueprint child without C++ changes.
	DefaultPawnClass = AGNCharacter::StaticClass();

	// The player controller, and the ONLY thing it contributes is one engine flag
	// that makes the pause menu escapable - see GNMenuPlayerController.h. It has
	// to be set HERE rather than left to a level, because a level that does not
	// override it would otherwise get the engine default controller, which does
	// not tick while paused, and the game would become unpausable in that level
	// only. That is a bug you cannot reproduce on the level you built it in.
	PlayerControllerClass = AGNMenuPlayerController::StaticClass();

	// Set here rather than as a UPROPERTY initializer: a UPROPERTY FName default
	// is parsed by UHT out of the header text, and FName(TEXT("...")) is a
	// constructor call rather than a literal UHT can round-trip.
	JumpscareStingerClip = FName(TEXT("Stinger_Jumpscare"));

	// --- GDD §12 chase beat table (GDD.md:166-170) ---
	//
	// Two rows, and they are two different beats rather than one beat twice.
	// Set here, not as a UPROPERTY initializer, for the same reason as the FName
	// above plus one more: a TArray of USTRUCTs cannot be written as a UHT
	// initializer, and building it in the constructor is what makes the values
	// greppable as literals instead of hiding them behind a default-constructed
	// array that silently has zero rows.
	//
	// CHASE_1 — «подъезд закрыт на замок → 20с погоня через двор к воротам
	// завода: Дед в Charge, стамина-спринт (Shift только в chase),
	// heartbeat-музыка» (GDD.md:168).
	//   Trigger 1.0 h   = the Phase 1->2 handoff the row's own text describes.
	//   20 s            = verbatim from the GDD.
	//   Charge          = verbatim ("Дед в Charge"). ChargeSpeed 520 against
	//                     SprintSpeed 400, so he is 1.3x FASTER than a
	//                     sprinting player: over 20 s he covers 10 400 cm and
	//                     the player covers 8 000. That is the design — a
	//                     chase you cannot win by running. You reach the gates
	//                     or he catches you.
	//   pool 6 / rec 12 = 2:1 recovery on open flat ground, so a panicked
	//                     sprint costs more than a clean one.
	//   escape 6000 cm  = 60 m from the beat origin, roughly the yard's long
	//                     axis to the factory gates. NOT reachable by walking
	//                     the whole beat (240 * 20 = 4800 cm), so the success
	//                     gate is itself a sprint gate — which is only possible
	//                     because StartChaseBeat opened the gate.
	//   lose 4500 / 3 s = GDD.md:170 «Провал погони если Дед потерял
	//                     (дистанция + время)». Note the direction: it is HE
	//                     who loses YOU, so the beat punishes running away as
	//                     hard as it punishes standing still. The 3 s grace
	//                     stops one corner from ending a 20-second beat.
	//
	// CHASE_2 — «вертикальная погоня по башне: Дед лезет следом по лестнице,
	// Игнат прыгает по настилам, падение = смерть» (GDD.md:169).
	//   Trigger 3.0 h   = the Phase 3->4 handoff.
	//   26 s            = longer than CHASE_1, deliberately. CHASE_2's danger
	//                     is the DROP — FallDeathHeight 150 cm, GNCharacter.h
	//                     — not the clock, so the beat must outlast the
	//                     traversal instead of rushing it.
	//   Stalk, NOT Charge = he climbs a ladder behind you. StalkSpeed 260 is
	//                     half of ChargeSpeed, and a 520 cm/s endoskeleton on
	//                     a water-tower ladder is not a chase, it is a bug that
	//                     leaves no room for the traversal. This is the single
	//                     most important difference between the two beats:
	//                     CHASE_1 you outrun the noise, CHASE_2 you cannot
	//                     outrun him at all — you only have to not fall.
	//   pool 8 / rec 10 = INVERTED against CHASE_1: bigger pool, faster
	//                     recovery, because tower decks are short and narrow
	//                     and you stop constantly. The 2:1 yard recovery would
	//                     leave a climbing player permanently locked out.
	//   escape 1960 cm  = the authored ladder head on L_TowerNight, horizontal
	//                     term ignored — a vertical gate. RETUNED from 2400; the
	//                     derivation and the evidence are at the assignment below.
	//   The fall is CHASE_2's OTHER failure and it was already implemented:
	//   AGNCharacter::Landed -> TriggerDeath above FallDeathHeight. Untouched
	//   here; UpdateChase resolves the beat as Captured by polling IsDead().
	ChaseBeatRules.SetNum(2);

	FGNChaseBeatRule& Yard = ChaseBeatRules[0];
	Yard.TriggerGameHour = 1.0f;
	Yard.DurationSeconds = 20.0f;
	Yard.ExpectedThreatState = EGNThreatState::Charge;
	Yard.StaminaPoolSeconds = 6.0f;
	Yard.StaminaRecoverySeconds = 12.0f;
	Yard.EscapeRadiusCm = 6000.0f;
	Yard.EscapeHeightCm = 0.0f;
	Yard.LoseDistanceCm = 4500.0f;
	Yard.LoseGraceSeconds = 3.0f;

	FGNChaseBeatRule& Tower = ChaseBeatRules[1];
	Tower.TriggerGameHour = 3.0f;
	Tower.DurationSeconds = 26.0f;
	Tower.ExpectedThreatState = EGNThreatState::Stalk;
	Tower.StaminaPoolSeconds = 8.0f;
	Tower.StaminaRecoverySeconds = 10.0f;
	Tower.EscapeRadiusCm = 0.0f;

	//   escape 1960 cm, RETUNED from 2400 cm. A real level-design defect, found
	//   by a test lane and resolved here rather than pinned.
	//
	// WHAT THE GATE ACTUALLY MEASURES, because the number has to be judged
	// against the right thing. UpdateChase (:1296-1303) tests
	//     (PlayerLoc.Z - ChaseOrigin.Z) >= EscapeHeightCm
	// and both operands are AActor::GetActorLocation() (Actor.h:2502, the root
	// component's location), read on an ACharacter — so BOTH are capsule
	// CENTRES, not feet. At a CONSTANT stance the capsule half-height is
	// therefore subtracted twice and cancels: the gate is FLOOR TO FLOOR, and it
	// never needs to know that the standing capsule is 82 cm tall
	// (GNCharacter.cpp:42, InitCapsuleSize(34, 82)).
	//
	// ⛔ "AT A CONSTANT STANCE" IS LOAD-BEARING AND USED TO BE OMITTED (RV04-11).
	// Crouch is a real input (`C`, GNCharacter.cpp:305, :1643-1652) and it
	// resizes the capsule: UCharacterMovementComponent::Crouch replaces the
	// half-height with CrouchedHalfHeight = 40 (CharacterMovementComponent.cpp
	// :758, :3316-3318) and shifts the actor by the 42 cm difference — the
	// centre moves, the feet do not. So a beat whose ChaseOrigin was captured
	// standing and is checked while crouched (or the reverse) measures 42 cm of
	// stance as height. That cannot flip the 1960 cm gate below, which is the
	// point of the number; it does mean the honest formulation is "floor to
	// floor within one stance", not "nothing about a half-height can matter".
	//
	// THE MEASURED VERTICAL BUDGET OF L_TowerNight, from the actor roster in
	// Research/tower_home_shell_plan_2026-09-29.md:44-66 (world bounds, exact,
	// Saved/shots/tower_rows_flat.txt):
	//
	//   SM_TowerPumpHall  z  -20 ..  276   floor slab top face z = 0   (:104)
	//   PlayerStart_0     (300, 350, 0)                            (:69)
	//   SM_TowerLadder    z    0 ..  420   _11, Loc z 0
	//                      z  400 ..  820   _12, Loc z 400
	//                      z  800 .. 1220   _13, Loc z 800
	//                      z 1200 .. 1620   _14, Loc z 1200
	//                      z 1600 .. 1720   _15, Loc z 1600, Z scale 0.286
	//                      z 1720 .. 1960   _16, Loc z 1720, Z scale 0.571
	//   SM_TowerDecks     z  240 .. 1721                                (:48)
	//   SM_Tower_Tank     z 1712 .. 1960                                (:49)
	//   SM_TowerRoofDeck  z 1960 .. 2170                                (:50)
	//   SM_TowerFinial    z 2160 .. 2200   finial, not floor            (:52)
	//   SM_TowerWindow    z 1964 .. 2230   window, not floor            (:54)
	//
	// So the climb the level authors is 0 -> 1960, six ladder placements on a
	// 400 cm pitch with a 20 cm overlap each, terminating against the tank. The
	// roof deck's crown at 2170 is the optimistic reading — reachable only if the
	// player steps off the ladder head ONTO the deck — and 1960 is the
	// conservative one, which needs nothing but the ladder. The gate is set to
	// the CONSERVATIVE figure: it is satisfiable under both readings, and it
	// still has 210 cm of slack under the optimistic one.
	//
	//   0 -> 1960 = 1960 cm of floor-to-floor climb = 4.67 x the 420 cm deck
	//   pitch (GNThreat.h:120), and 4.9 x the 400 cm pitch the ladder is
	//   actually placed on. Both figures are stated because they disagree by
	//   20 cm and that disagreement is on the level, not here.
	//
	// THE 2400 THAT WAS HERE WAS NEVER SATISFIABLE, and the "666 cm out of
	// reach" figure that circulated about it was itself measured wrong. It came
	// from SM_Tower_ShaftShell's cap at z 1712 (gen_level_shells_report.json:73-76,
	// bounds_world min z 270 / max z 1712). That mesh is the shaft ENCLOSURE the
	// 29.09 geometry lane authored to close the void in the mid-tower
	// (plan:107, "the tower's void to exactly one volume: the shaft, z 270 ->
	// 1712"). It is a wall around the climb, not the top of the climb. Reading
	// the tower's height off it yields 1712 - (-22) = 1734 and understates the
	// tower by 226 cm, because SM_Tower_Tank and SM_TowerRoofDeck both sit
	// ABOVE that cap and are the actual summit. The honest shortfall against
	// 2400 is 2400 - 1960 = 440 cm, not 666.
	//
	// WHAT GEOMETRY 2400 WOULD REQUIRE, and which this lane cannot author:
	// a STANDABLE surface with its top face at z >= 2400 — 440 cm above the
	// ladder head and 230 cm above the existing roof-deck crown. Concretely:
	// one more SM_TowerLadder placement (Loc z 1960, full 420 scale, replacing
	// _16's 0.571 Z scale) plus a landing deck whose top face clears 2400, and
	// the roof deck's crown raised to match. Until that exists, 2400 is a number
	// the beat can never satisfy and CHASE_2 can only end Timeout, Captured or
	// LosesHim — which is what the 28.09 PIE log shows (escape=0cm/2400cm ->
	// outcome=Timeout, NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3340
	// and :3342).
	//
	// NOT WEAKENED INTO TRIVIALITY: 1960 cm is the whole ladder, four and two
	// thirds decks, with the fall (FallDeathHeight 150 cm) live the whole way.
	// CHASE_1 is untouched — its row sets EscapeHeightCm = 0 above and keeps its
	// 6000 cm radial gate, so this change cannot reach a chase that works.
	Tower.EscapeHeightCm = 1960.0f;
	Tower.LoseDistanceCm = 3000.0f;
	Tower.LoseGraceSeconds = 2.0f;
}

// ============================================================================
// WHICH PlayerStart THE GAME SPAWNS AT
//
// The defect, measured rather than reported. One pass over every actor of
// L_ParkNight, map asserted three ways (the loaded World object's name, the
// EditorLevelLibrary editor world's name, and its full path), 314 actors of
// which 289 are StaticMeshActors - _staging/w13_park_census.json:
//
//   PlayerStart_0   label "PS_Ignat"          ( 2100, -2100, 200)
//   PlayerStart_1   label "PlayerStart_PIEGate" (-2500,  4400, 124)
//   TargetPoint_0   label "TP_GrandpaSpawn"   (-2100, -2100, 200)
//   SM_Ground_Park  world AABB X[-6000,+6000] Y[-6000,+6000]
//
// The game spawns at PlayerStart_1. It has done so in 103 logged occurrences
// across 30 PIE logs, and PlayerStart_1 was placed there by commit d0fe322 whose
// own message reads "Placed PlayerStart_1 at (-2500, 4400, 124). The errors
// vanish and the night is real." - i.e. it was a fix for spawn ERRORS, not a
// design decision.
//
// WHY THAT IS THE WORST-LOCATED SPAWN IN THE GAME, against the same census:
//
//   * 3500 cm from the ground's west face and 1600 cm from its north face. That
//     is the walk to the void that produced z = -445 819.
//   * The authored park is a walled ring whose inner faces are at
//     X[-1760,+1760] Y[-1110,+1460] (measured from the 17 ParkWall_* world
//     AABBs, which agree to the centimetre: E walls span X[1760,1840], W walls
//     X[-1840,-1760], N walls Y[1460,1540], S walls Y[-1190,-1110]). The spawn
//     is 740 cm WEST and 2940 cm NORTH of that - outside his own park.
//
// ⛔ WHY THE ENGINE PREFERRED PlayerStart_1 IS MEASURED, AND THE OLD "NO ENGINE
// SOURCE" CLAIM IS RETRACTED (RV04-09). The 5.9 source IS on this machine
// (E:\fortnite\UE_5.9), and AGameModeBase::ChoosePlayerStart_Implementation asks
// exactly ONE question per start: does the pawn class's CDO encroach blocking
// geometry at this transform? (GameModeBase.cpp:1093-1138; the test is
// UWorld::EncroachingBlockingGeometry at :1116, implemented at
// LevelActor.cpp:1462.) Clean starts go to UnOccupiedStartPoints, encroached
// ones to OccupiedStartPoints only if FindTeleportSpot can adjust them (:1120),
// and an unoccupied start is preferred (:1126-1135). There is no reachability
// term and no score term at all - which is why "ordering, reachability,
// collision, or a score" was the wrong list to wonder about.
//
// The override below still exists, for two reasons that survive the answer:
// (a) it makes the choice deterministic rather than a RandRange over the
// candidates, and (b) it PRINTS the candidate set and engine_would_have_picked
// on every spawn, which is how the park's actual fault (a marker inside a tree)
// was found. Since RV04-06 its CanPawnFitAt asks the same
// EncroachingBlockingGeometry question the engine asks, so the override and the
// engine now agree on what "fits" means.
//
// THE RULE ITSELF, in one sentence: the player spawns at the PlayerStart
// nearest the centroid of the level's authored static geometry - inside the
// park, not beside it.
//
// WHY NOT A NAME. `PlayerStart_0` is the design and `PlayerStart_1` is the
// accident, but a name is a label an artist can retype in a level, and a rule
// that reads a label is a rule that breaks silently and reads as a crash. The
// centroid rule says what it means and happens to agree with the names today:
//
//     park centroid, measured: the ring is symmetric about X=0 and spans
//     Y[-1190,+1540], the fence is at Y=-2350, so the authored mass centres at
//     roughly (0, -300).
//       PlayerStart_0 -> hypot(2100, -1800) =  2766 cm
//       PlayerStart_1 -> hypot(-2500, 4700) =  5323 cm
//     PlayerStart_0 is the nearer, by 2557 cm, so the rule picks the design.
//
// FALLBACKS, and each one exists for a stated reason:
//   * zero or one PlayerStart -> Super's choice, untouched. A level with a
//     single start must not be given a rule that could disagree with the engine.
//   * no static geometry at all -> Super's choice. A rule that needs a centroid
//     and invents one when there is nothing to centre is worse than no rule.
//   * Super returns null but we found candidates -> the nearest, because
//     returning null spawns the pawn at the origin, which on this park is the
//     void itself and is the pre-d0fe322 failure.
//
// ============================================================================
// ⛔ AND NOW THE ACTUAL MECHANISM, MEASURED - the question the brief called the
//    single highest-value line in the report
// ============================================================================
//
// The first run of this override answered it, and the answer is NOT the one the
// rule above was written expecting. `soakpie_arm1_051153.log`:
//
//   [GNLog] playerstart candidate label=PS_Ignat name=PlayerStart_0
//           loc=(2100.0,-2100.0,200.0) dist_to_centroid=2971.3cm authored_meshes=289
//   [GNLog] playerstart candidate label=PlayerStart_PIEGate name=PlayerStart_1
//           loc=(-2500.0,4400.0,124.0) dist_to_centroid=5073.6cm authored_meshes=289
//   [GNLog] playerstart SELECTED ... engine_would_have_picked=PlayerStart_1
//
//   LogSpawn:   Warning: SpawnActor failed because of collision at the spawn
//               location [X=2100.000 Y=-2100.000 Z=200.000] for [GNCharacter]
//   LogGameMode: Warning: SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of
//               type GNCharacter at Rotation: Pitch 0.000000 Yaw 0.000000
//
// ⛔ SO THE ENGINE DID PREFER PlayerStart_1, and for exactly the reason the
// source above now spells out: PlayerStart_0 ENCROACHED (it is inside
// AAA_Treeline_05), so it could not be an UnOccupiedStartPoint; PlayerStart_1
// could, and was preferred. The engine's selection was RIGHT. The failure was
// in THIS override, which picked the centroid-nearest marker with no
// spawnability test and then could not spawn a pawn there. And the run proved
// the consequence: `player=(0,0,0)` on every chase line and NOT ONE `character
// floor datum latched` line in 3 308 lines of log - because there was no pawn
// for the guard to protect. A "pick the better marker" rule with no spawnability
// test is therefore not a small refinement, it is a rule that deletes the player
// from the game.
//
// WHY PlayerStart_0 IS UNSPAWNABLE, from the level itself
// (_staging/w13_park_census.json, every mesh whose world AABB covers 2100,-2100):
//
//   AAA_Treeline_05   SM_ParkTree_Decid  X[  935, 2310] Y[-2794,-1719] Z[-469, 958]
//   AAA_ApronTree_07  SM_ParkTree_Broad  X[ 1547, 2259] Y[-2224,-1956] Z[-100, 695]
//
// The design marker is inside TWO TREES. `PlayerStart_1` at (-2500, 4400) is
// covered by exactly one AABB - `SM_Ground_Park` - and the ground is what it
// should be covered by, so it spawns cleanly.
//
// ⛔ AND THIS IS WHY commit `d0fe322` ADDED PlayerStart_1. Its own message is
// "Placed PlayerStart_1 at (-2500, 4400, 124). The errors vanish and the night
// is real." The "errors" were precisely these two spawn-collision warnings. That
// lane diagnosed the SYMPTOM (noisy warnings, no pawn) and moved the marker; it
// never established that the marker it left behind was inside two trees. The
// marker is a floor-level annotation in a treeline and the trees are where the
// art pass put them.
//
// So the rule below is the corrected one, and it is still one sentence: the
// player spawns at the PlayerStart nearest the centroid of the level's authored
// geometry THAT A PAWN ACTUALLY FITS IN. The spawnability half is not a
// nicety - it is the half that decides whether there is a player at all.
//
// ============================================================================
// ? CORRECTION 2026-11-02 - THE PLACEMENT WAS FIXED, SO EVERY POSITION ABOVE IS
//    NOW HISTORY. The RULE is unchanged and still correct; the COORDINATES in
//    this block are stale and are recorded as stale rather than deleted.
// ============================================================================
//
// A playtest report - "where is the gameplay, and why can't I get into the
// park?" - sent a lane into the packaged build with real input instead of into
// this comment, and the answer was that the rule above is doing exactly what it
// says on a level whose inputs were wrong:
//
//   * `PlayerStart_0` was outside the park, 2975 cm from the geometry centroid,
//     facing +X, i.e. AWAY from the level. The centroid rule therefore PICKED
//     the right marker - the nearest one - and the player spawned on an empty
//     moonlit slab with the park 30 m behind him.
//   * The park's only gate was CLOSED and its 330 cm opening was filled by a
//     295 cm leaf, leaving 17.5 cm a side against a 44 cm agent radius. The
//     park was sealed to the navmesh, not merely to the eye.
//   * `BP_Threat_C_0` at (-2500, 1500) was 741 cm OUTSIDE the wall ring, so his
//     1800 cm patrol disc covered only the north-west corner of a park nobody
//     could enter.
//
// `_staging/w76_park_fix.py` (result: `_staging/w76_park_fix.json`) moved all
// three, in the LEVEL, with no change to this rule and no change to any
// spawnability test:
//
//   PlayerStart_0   (2100, -2100, 200) yaw 0    -> (-240, -1050, 103.1) yaw 90
//   BP_Threat_C_0   (-2500, 1500, 116)          -> (300, 900, 103.1)
//   ParkGate        (0, -1150, 0) yaw 0         -> (-147.5, -1297.5, 0) yaw -90
//
// `PlayerStart_0` is now 60 cm inside the south wall's inner face and faces the
// plaza; the gate leaf hangs OUTWARD down the apron and leaves a measured
// 306.3 cm clear doorway; the antagonist is inside his own park with the plaza
// inside his disc. The old `dist_to_centroid=2971.3cm` line above is therefore
// the receipt for the defect, not for the current level.
//
// WHAT DID NOT CHANGE: the centroid rule, `CanPawnFitAt`, the fallback order,
// and the fact that a marker a pawn does not fit in is demoted rather than
// used. `PlayerStart_1` at (-2500, 4400) is untouched and remains the fallback
// for an empty world - it is simply no longer the operative start, because the
// full census in `w18_RECEIPT.md` moved the one tree that encumbered
// `PlayerStart_0` and `pawn_fits=1` is now the measured state.
//
// ? CORRECTION 2026-11-03 - THE SPAWN MOVED AGAIN, and again the rule was right.
//    The 11-02 position (-240, -1050) was inside the ring but inside a CONIFER:
//    `_staging/w77_art_probe.json` measured ZERO clearance from it to
//    AAA_Canopy_14's foliage AABB, and the packaged first frame
//    (`_staging/w76_c_spawn.png`) is a flat teal surface filling the lower-left.
//    A spruce also stood dead centre 300 cm inside the only doorway, so walking
//    in put the camera inside it (`_staging/w76_j_inside_again.png`). A
//    clearance sweep of the whole gate approach found no usable ground at all,
//    so `_staging/w77_gate_court.py` opened the court - fir and spruce moved out
//    to the apron - and put the spawn in the doorway:
//
//      PlayerStart_0   (-240, -1050, 103.1) -> (0, -1000, 103.1)   yaw 90
//      AAA_Canopy_14   ( 584,  -810, 0)     -> (900, -1600, 0)      SM_ParkFir
//      AAA_Spruce_02_Canopy / _Trunk (0, -850, 0) -> (400, -1500, 0)
//
//    Clearance at the spawn went 0 -> 251 cm, the navmesh rebuild after the
//    moves still answered 5 of 6 standing points, and the .umap changed by
//    -240 B rather than the -77 559 B that a save-before-bake produces. The
//    lesson for this rule: "the nearest marker the pawn fits in" is a statement
//    about COLLISION, and collision cannot see that the camera is inside a bush.
//    Rectangle-inside and capsule-fits are both satisfiable by a spawn no player
//    can see out of; only a render answers that.
//
// ============================================================================

bool AGrandpaNightGameMode::CanPawnFitAt(const APlayerStart& Start)
{
	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		// Unknown is treated as "fits", so a world this method cannot inspect
		// never removes a candidate the engine might have used.
		return true;
	}

	// THE ENGINE'S OWN SPAWNABILITY TEST, not a hand-rolled approximation of it.
	//
	// AGameModeBase::ChoosePlayerStart_Implementation asks exactly one question
	// per PlayerStart (GameModeBase.cpp:1097-1118): does the pawn class's CDO
	// encroach blocking geometry at the start's transform? It resolves the CDO
	// with GetDefaultPawnClassForController(Player) and calls
	// UWorld::EncroachingBlockingGeometry. This method now asks the same question
	// with the same call instead of rebuilding it out of an overlap query.
	//
	// ⛔ THE HAND-ROLLED VERSION WAS WRONG IN A WAY THAT MATTERED. It tested
	// ECC_WorldStatic only, so it missed any blocker whose profile blocks the
	// pawn but is not WorldStatic (a PhysicsBody or Pawn blocker), and it made
	// its own capsule instead of reading the pawn's collision profile and
	// response. The engine's helper uses the component's own blocking channel
	// and response (LevelActor.cpp:1290-1319), shrinks the shape by
	// CVarEncroachEpsilon = 0.15 cm (LevelActor.cpp:1284), and prefers the
	// movement component's UpdatedPrimitive - which for ACharacter is the
	// capsule (Character.cpp:114). That is the criterion the real spawn is held
	// to, so a candidate this method keeps is one the spawn can actually use.
	//
	// The CDO is a legitimate TestActor: EncroachingBlockingGeometry needs only
	// a root component and a query-collision primitive (LevelActor.cpp:1469-1500),
	// both of which exist on the class default object.
	const UClass* const PawnClass = GetDefaultPawnClassForController(nullptr);
	const APawn* const PawnToFit = PawnClass ? PawnClass->GetDefaultObject<APawn>() : nullptr;
	if (PawnToFit == nullptr)
	{
		// Unknown is treated as "fits", for the same reason as the null world
		// above: never remove a candidate on the strength of a test we could
		// not run.
		return true;
	}

	const bool bEncroaches = World->EncroachingBlockingGeometry(
		PawnToFit, Start.GetActorLocation(), Start.GetActorRotation());

	return !bEncroaches;
}

const FVector& AGrandpaNightGameMode::GetAuthoredCentroidXY() const
{
	if (!bAuthoredCentroidComputed)
	{
		bAuthoredCentroidComputed = true;
		AuthoredCentroidXY = FVector::ZeroVector;
		AuthoredStaticMeshCount = 0;

		UWorld* const World = GetWorld();
		if (World != nullptr)
		{
			// Only STATIC meshes. A PlayerStart, a light and a sky sphere are not
			// "authored geometry" and must not drag the centroid toward the
			// origin or toward a corner.
			for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
			{
				const AStaticMeshActor* const Mesh = *It;
				if (Mesh == nullptr || Mesh->GetStaticMeshComponent() == nullptr)
				{
					continue;
				}
				AuthoredCentroidXY += Mesh->GetActorLocation();
				++AuthoredStaticMeshCount;
			}

			if (AuthoredStaticMeshCount > 0)
			{
				AuthoredCentroidXY /= static_cast<double>(AuthoredStaticMeshCount);
			}
		}
	}

	return AuthoredCentroidXY;
}

/**
 * The actor's LABEL in the editor, its NAME in a packaged build.
 *
 * AActor::GetActorLabel() is `WITH_EDITOR` only -- it does not exist in Shipping, and calling it
 * unguarded is why the first `BuildCookRun` on 2026-10-23 failed to compile at all:
 *   GrandpaNightGameMode.cpp(507,3): error C2039: 'GetActorLabel': is not a member of 'APlayerStart'
 *   GrandpaNightGameMode.cpp(556,2): error C2039: 'GetActorLabel': is not a member of 'APlayerStart'
 * The spawn diagnostic is worth keeping in BOTH configurations, so the fallback is the actor's own
 * name rather than an empty string: a shipped night must still be able to say which marker it chose.
 */
static FString GNSpawnLabel(const AActor* A)
{
#if WITH_EDITOR
	return A ? A->GetActorLabel() : FString(TEXT("none"));
#else
	return A ? A->GetName() : FString(TEXT("none"));
#endif
}

AActor* AGrandpaNightGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	// What the ENGINE would have chosen, captured before anything here runs.
	// This is the measurement, and it is why the override is safe to ship: the
	// engine's answer is still obtained and still printed on every spawn.
	AActor* const SuperPick = Super::ChoosePlayerStart_Implementation(Player);

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return SuperPick;
	}

	// Enumerate by CLASS, never by `find_actors(name=...)`. That MCP helper
	// filters on LABEL rather than actor name and silently returns nothing when
	// given both a name and an actor_type, which is the shape that manufactures
	// work instead of reporting it.
	TArray<APlayerStart*> Candidates;
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		if (APlayerStart* const Start = *It)
		{
			Candidates.Add(Start);
		}
	}

	if (Candidates.Num() <= 1)
	{
		// Nothing to choose between. Say so, because "0 candidates" and "1
		// candidate" are different states and this line is the only record of
		// which one a night hit.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] playerstart candidates=%d selection=engine "
				 "(no choice to make) engine_pick=%s"),
			Candidates.Num(), SuperPick != nullptr ? *SuperPick->GetName() : TEXT("none"));
		return SuperPick;
	}

	const FVector& Centroid = GetAuthoredCentroidXY();
	if (AuthoredStaticMeshCount == 0)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] playerstart candidates=%d selection=engine "
				 "reason=no-authored-static-geometry engine_pick=%s"),
			Candidates.Num(), SuperPick != nullptr ? *SuperPick->GetName() : TEXT("none"));
		return SuperPick;
	}

	// The nearest candidate, and the nearest SPAWNABLE candidate, are tracked
	// separately. On this park they are different actors, and conflating them is
	// the bug the first run of this function exposed.
	APlayerStart* Best = nullptr;
	double BestDistSq = TNumericLimits<double>::Max();
	APlayerStart* NearestAny = nullptr;
	double NearestAnyDistSq = TNumericLimits<double>::Max();

	// The full candidate set is printed every spawn: distance, the spawnability
	// verdict and all. The `pawn_fits` column is what makes this line a DIAGNOSIS
	// rather than a preference - a reader can see which marker is blocked, and how
	// much further the rule had to walk to find one that is not.
	for (const APlayerStart* const Start : Candidates)
	{
		const FVector Loc = Start->GetActorLocation();
		const double DistSq = FVector::DistSquared2D(Loc, Centroid);
		const bool bFits = CanPawnFitAt(*Start);

		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] playerstart candidate label=%s name=%s loc=(%.1f,%.1f,%.1f) ")
			TEXT("dist_to_centroid=%.1fcm pawn_fits=%d authored_meshes=%d centroid=(%.1f,%.1f)"),
			*GNSpawnLabel(Start), *Start->GetName(),
			Loc.X, Loc.Y, Loc.Z, FMath::Sqrt(DistSq),
			bFits ? 1 : 0, AuthoredStaticMeshCount, Centroid.X, Centroid.Y);

		// `<` and not `<=`, so a tie keeps the FIRST candidate in world
		// iteration order - a deterministic winner without inventing a tiebreak
		// rule that would itself need justifying.
		if (NearestAny == nullptr || DistSq < NearestAnyDistSq)
		{
			NearestAny = const_cast<APlayerStart*>(Start);
			NearestAnyDistSq = DistSq;
		}

		// A blocked marker is NOT a candidate. Returning one produces a spawn
		// collision, no pawn, and a night that logs a survival receipt for an
		// empty world - see CanPawnFitAt's own header for the measured run.
		if (!bFits)
		{
			continue;
		}

		if (Best == nullptr || DistSq < BestDistSq)
		{
			Best = const_cast<APlayerStart*>(Start);
			BestDistSq = DistSq;
		}
	}

// NOTHING fits. Returning the nearest anyway would recreate exactly the
	// failure this function exists to end - a spawn collision, NO pawn, and a
	// night that logs a survival receipt for a world with nobody in it. So the
	// engine's choice is returned, the engine's own error is allowed to stand,
	// and the reason is named at Error verbosity so it cannot be skimmed past.
	if (Best == nullptr)
	{
		UE_LOG(LogGNLog, Error,
			TEXT("[GNLog] playerstart candidates=%d selection=engine ")
			TEXT("reason=NO-CANDIDATE-A-PAWN-FITS-IN - nearest marker %s is blocked, so no pawn will ")
			TEXT("spawn here at all; moving a marker out of a tree is a LEVEL edit, not something this ")
			TEXT("rule can do"),
			Candidates.Num(),
			NearestAny != nullptr ? *NearestAny->GetName() : TEXT("none"));
		return SuperPick;
	}

	const FVector Loc = Best->GetActorLocation();
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] playerstart SELECTED label=%s name=%s loc=(%.1f,%.1f,%.1f) "
			 "dist_to_centroid=%.1fcm candidates=%d authored_meshes=%d "
			 "engine_would_have_picked=%s"),
		*GNSpawnLabel(Best), *Best->GetName(),
		Loc.X, Loc.Y, Loc.Z, FMath::Sqrt(BestDistSq),
		Candidates.Num(), AuthoredStaticMeshCount,
		SuperPick != nullptr ? *SuperPick->GetName() : TEXT("none"));

	return Best;
}

float AGrandpaNightGameMode::ResolveRainMaskingFactor(
	const UGNGameUserSettings* Settings, float Fallback)
{
	// No settings object — commandlet, dedicated server, headless fixture:
	// keep the GameMode's authored fallback (0.75, Normal's column). With
	// settings, the persisted difficulty selection owns the number.
	if (Settings == nullptr)
	{
		return Fallback;
	}
	return UGNDifficultyProfile::GetPresetRef(Settings->GetDifficultyPreset()).RainMaskingFactor;
}

void AGrandpaNightGameMode::BeginPlay()
{
	Super::BeginPlay();

	PlayerCharacter = Cast<AGNCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	SpawnThreat();

	// The DEFEND lane's one pushed value: rain masking. The difficulty preset
	// owns the number when a settings object exists; RainMaskingFactor is the
	// no-settings fallback. Pushed rather than polled, so a preset change takes
	// effect through the same one assignment instead of two owners of one
	// number.
	if (PlayerCharacter)
	{
		PlayerCharacter->SetRainMaskingFactor(
			ResolveRainMaskingFactor(UGNGameUserSettings::GetGNSettings(), RainMaskingFactor));
	}

	// The photo harness, immediately after the threat exists and before the menu
	// pauses the world. It only ARMS a timer; the placement itself runs on the
	// first unpaused second, so the control rotation it reads is the
	// PlayerStart's authored yaw rather than an uninitialised one.
	ArmPhotoCapture();

	// The voice-trigger layer's ONE level read. Resolved here rather than per
	// frame in Tick: a night belongs to exactly one map, and the clean name is
	// what the level-cue table is keyed on ("L_ParkNight", never
	// "UEDPIE_0_L_ParkNight"). The same call and the same argument the cutscene
	// endpoint uses (SpawnCutsceneEndpoint below).
	NightLevelName = UGameplayStatics::GetCurrentLevelName(this, /*bRemovePrefixString=*/true);
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice trigger layer up level=%s level_cues=%d"),
		*NightLevelName, UGNAudioPlayMap::NumLevelCues());

	// Third, and last: the director. Order matters only in that the audio bed
	// should not come up before there is a world to play into, and BeginPlay is
	// the first frame there is one. The call is self-contained — it resolves,
	// caches and logs — so nothing below has to know whether it succeeded.
	ResolveAudioDirector();

	// Fourth: the menu. Whether it may open is decided by ShouldPresentMainMenu
	// (:746), called from PresentMainMenu (:810): that function reads the game
	// instance, the night-level list and whether a front end is already up.
	// OpenMainMenu() itself reads neither the world nor the player controller -
	// it is SetScreen(MainMenu) unconditionally (GNMenuSystem.cpp:822-826) - and
	// that is exactly why PresentMainMenu resolves the controller BEFORE the
	// commit rather than after it.
	PresentMainMenu();

	// The loading screen's seam is armed by the front end above, not by a timer:
	// PresentMainMenu pauses the world, so this actor does not tick while the menu
	// is open, and its first tick with the menu gone IS the Play transition (see
	// TickNightStartLoadingScreen). MenuWidget is set by PresentMainMenu only
	// after the screen was actually handed over, so a session with no front end
	// arms nothing and shows no loading screen - there is no Play to wait for.
	bNightStartLoadingArmed = (MenuWidget != nullptr);

	// Fifth, and last: the cutscene endpoint. Order is after the menu because the
	// endpoint DEFERS its own cue to the first tick on which the front end is
	// closed (GNCutsceneEndpoint::Tick), so a cutscene cannot play behind the menu.
	// It is here rather than in UGNMenuSystem::ConfirmPlay because this is where
	// the night actually begins - see the note on the audio bed above.
	//
	// It resolves, spawns and logs; nothing below depends on whether it succeeded,
	// and it refuses loudly on every failure path rather than starting nothing.
	SpawnCutsceneEndpoint();
}

float AGrandpaNightGameMode::GetHideBreathLoudness() const
{
	// ONE derivation, shared with the character and the tests:
	// AGNCharacter::ComputeHideBreathLoudness. The audible distance is the
	// character's authored GDD number; the range is the LIVE threat's.
	const float AudibleCm = PlayerCharacter
		? PlayerCharacter->GetHideBreathAudibleCm()
		: GetDefault<AGNCharacter>()->GetHideBreathAudibleCm();
	const float Range = Threat
		? Threat->HearingRange
		: GetDefault<AGNThreat>()->HearingRange;
	return AGNCharacter::ComputeHideBreathLoudness(AudibleCm, Range);
}

UGNMenuSystem* AGrandpaNightGameMode::ResolveMenuSystem()
{
	// Not cached, unlike the audio director. The director is asked for on every
	// beat and the lookup would be noise; the menu is asked for once, and a cache
	// field would be a second owner of the same fact for no gain.
	UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
	if (!GameInstance)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] menu resolve FAILED reason=no-UGameInstance (GetGameInstance returned null)"));
		return nullptr;
	}

	UGNMenuSystem* const Found = GameInstance->GetSubsystem<UGNMenuSystem>();
	if (!Found)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] menu resolve FAILED reason=no-UGNMenuSystem-subsystem on the game instance"));
		return nullptr;
	}
	return Found;
}

bool AGrandpaNightGameMode::ShouldPresentMainMenu(const UGameInstance* GameInstance,
												 const FString& LevelName,
												 const TArray<FName>& NightLevels)
{
	// No game instance means no subsystem to ask, so the answer is no rather than
	// a guess. A commandlet and a headless test world both land here.
	if (GameInstance == nullptr)
	{
		return false;
	}
	if (NightLevels.Num() == 0)
	{
		return false;
	}

	// The level must be one of the nights, matched on the CLEAN file name.
	//
	// The list is passed in rather than read here ON PURPOSE. Deciding what a
	// night level is belongs to UGNMenuSystem, which already answers it as
	// EGNMenuBlocker::NotANightLevel and holds DestinationLevelName. A second
	// list written in this file would be a second owner of the same fact, which
	// is the mistake this project has shipped four times with cvars.
	const FName ShortName(*FPaths::GetCleanFilename(LevelName));
	if (!NightLevels.Contains(ShortName))
	{
		return false;
	}

	UGNMenuSystem* const Menu = GameInstance->GetSubsystem<UGNMenuSystem>();
	if (Menu == nullptr)
	{
		return false;
	}
	// ONCE per session, and once per night: the menu is a FRONT END, not a
	// per-level overlay. A game-instance subsystem means a level transition
	// cannot re-open the menu over a night already in progress. A local static
	// would be worse than either - it survives a PIE restart inside one process
	// and leaves the second session with no menu at all.
	return !Menu->IsMenuOpen();
}

UUserWidget* AGrandpaNightGameMode::PresentMainMenu()
{
	UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
	UGNMenuSystem* const Menu = ResolveMenuSystem();
	if (Menu == nullptr)
	{
		return nullptr;
	}

	const FString ThisLevel = UGameplayStatics::GetCurrentLevelName(this, true);
	const FName ShortName(*FPaths::GetCleanFilename(ThisLevel));

	// The destination is the system's own fact, and the world this level is
	// running in is always a candidate: the front end has to come up on the night
	// the player is standing in, whether or not one was chosen yet.
	TArray<FName> NightLevels;
	const FName Destination = Menu->GetDestinationLevelName();
	if (!Destination.IsNone())
	{
		NightLevels.AddUnique(Destination);
	}
	NightLevels.AddUnique(ShortName);

	if (!ShouldPresentMainMenu(GameInstance, ThisLevel, NightLevels))
	{
		UE_LOG(LogGNLog, Verbose,
			TEXT("[GNLog] main menu NOT presented level=%s reason=gate-closed (already open, or not a night level, or no game instance)"),
			*ThisLevel);
		return nullptr;
	}

	// THE CONTROLLER IS RESOLVED BEFORE THE COMMIT, and the order is the fix.
	// OpenMainMenu() below is not a request that can be refused: it sets
	// ActiveScreen = MainMenu unconditionally (GNMenuSystem.cpp:1121-1124), and
	// IsMenuOpen() is exactly ActiveScreen != Closed (GNMenuSystem.h:793). A
	// world with no local player used to leave the subsystem committed to a menu
	// that was never created - and IsMenuOpen() is the gate's deciding input
	// (ShouldPresentMainMenu, :784), so the front end stayed disabled
	// for the rest of the session. Nothing below this point can run without a
	// controller to own the widget, so there is nothing worth committing for.
	APlayerController* const PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC == nullptr)
	{
		// Not an error. A commandlet and a dedicated server have no local player,
		// so there is nothing to own a widget and nowhere to draw it.
		UE_LOG(LogGNLog, Verbose,
			TEXT("[GNLog] main menu NOT presented level=%s reason=no-local-player-controller"),
			*ThisLevel);
		return nullptr;
	}

	// The three setters below are facts the presentation needs, NOT permission.
	// Whether the front end is allowed was decided by ShouldPresentMainMenu
	// above; the subsystem's EGNMenuBlocker list is not consulted on this path,
	// and OpenMainMenu() cannot refuse.
	Menu->SetDestinationLevelName(ShortName);

	// The night is ALREADY RUNNING by this point: BeginPlay spawned the character
	// and the threat above, and the clock and the audio bed start with it. Saying
	// so is what makes Play close the menu instead of reloading this very level -
	// see the note on UGNMenuSystem::SetNightAlreadyStarted, and the loop that
	// this flag exists to prevent.
	Menu->SetNightAlreadyStarted(true);

	// The calibration screen's class is a UPROPERTY(Transient) on the subsystem
	// (GNMenuSystem.h:806-807), so no asset can name it and it is null in every
	// shipping configuration - which made OpenNitsCalibration refuse at
	// GNMenuSystem.cpp:734-738 with "no-widget-class" and left outcome #8
	// unreachable from a player. This is its only caller. Set here rather than in
	// a subsystem constructor because the subsystem outlives any one front end,
	// and this is the one place the game knows it is about to show a menu.
	//
	// The C++ class, not a Widget Blueprint: no WBP subclass exists anywhere under
	// Content/, so StaticClass() is the whole class list - the same reasoning as
	// the CreateWidget<UGNMenuWidget> below.
	Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());

	// NO POST-COMMIT "did it open?" GUARD, deliberately. OpenMainMenu() cannot
	// refuse: it is SettingsOriginScreen = MainMenu followed by
	// SetScreen(EGNMenuScreen::MainMenu) (GNMenuSystem.cpp:822-826), and SetScreen
	// assigns ActiveScreen = NewScreen unconditionally before anything else
	// (:1123-1124). IsMenuOpen() is exactly ActiveScreen != Closed
	// (GNMenuSystem.h:793), so after this call it is true by construction. The
	// guard that used to stand here claimed "OpenMainMenu() refused"; it could
	// never fire, and its only effect was to make a refusal look possible.
	Menu->OpenMainMenu();

	UGNMenuWidget* const Widget = CreateWidget<UGNMenuWidget>(PC, UGNMenuWidget::StaticClass());
	if (Widget == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] main menu FAILED level=%s reason=CreateWidget-returned-null"),
			*ThisLevel);
		// The three widget failures below are only discoverable by trying, so
		// they cannot be hoisted above the commit the way the controller check
		// was. Each rolls the commit back instead: a committed menu with no
		// widget disables ShouldPresentMainMenu for the rest of the session,
		// exactly as a missing controller did.
		Menu->CloseMenu();
		return nullptr;
	}

	// ShowPage BEFORE PresentScreen, so the subsystem never hands a blank widget
	// to the screen. That order is the whole difference between a menu that
	// appears populated and one that appears empty for a frame.
	Widget->ShowPage(EGNMenuPage::MainMenu);

	// AddToPlayerScreen, NOT AddToScreen and NOT AddToViewport. Measured on this
	// install's UserWidget.h:
	//   :342  void AddToViewport(int32 ZOrder = 0);       <- returns VOID
	//   :351  bool AddToPlayerScreen(int32 ZOrder = 0);   <- returns bool
	// There is no AddToScreen in 5.9 at all, and AddToViewport cannot be checked,
	// which would make a failed add indistinguishable from a successful one - the
	// exact failure this feature already spent a wave on. AddToPlayerScreen also
	// lands the menu on the PLAYER's screen layer rather than the world's, so it
	// does not fight a HUD for draw order once a HUD exists.
	if (!Widget->AddToPlayerScreen(/*ZOrder*/ 100))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] main menu FAILED level=%s reason=AddToPlayerScreen-returned-false"),
			*ThisLevel);
		Menu->CloseMenu();
		return nullptr;
	}

	if (!Menu->PresentScreen(Widget, 100))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] main menu FAILED level=%s reason=PresentScreen-refused"),
			*ThisLevel);
		Menu->CloseMenu();
		return nullptr;
	}

	// Set only after the handoff succeeded: a field written before the check it
	// depends on is a claim about a menu that may never have reached the screen.
	MenuWidget = Widget;

	// THE receipt. One line, and it is the only thing here that proves the menu
	// is ON SCREEN rather than merely constructed - which is the distinction this
	// whole feature spent a wave being wrong about.
	//
	// night_started=1 is in the line because it is the fact that decides what Play
	// will do, and it is otherwise invisible: a session where it silently went
	// back to false would give a Play button that reloads the level the player is
	// standing in, and the only symptom is a menu that keeps reappearing.
	UE_LOG(LogGNLog, Display,
		TEXT("[GNLog] main menu presented level=%s screen=%s rows=%d widgets=%d night_started=%d"),
		*ThisLevel,
		*UEnum::GetValueAsString(Menu->GetActiveScreen()),
		Widget->GetRows().Num(),
		Widget->GetBuiltWidgetCount(),
		Menu->HasNightAlreadyStarted() ? 1 : 0);

	return Widget;
}

// ===========================================================================
// THE NIGHT-START LOADING SCREEN (Q7 G1)
// ===========================================================================
//
// The loading-screen audit found the class complete, tested and NEVER SHOWN: no
// GameMode reference, no Content asset, no Config key. This is the production
// caller. The seam it uses is the one this product actually has - the front end
// closing onto the first frame of the night - because Play resumes a night that
// is already running in this map rather than travelling (see ConfirmPlay and
// SetNightAlreadyStarted). Everything the screen claims on this path is the
// truth: the area comes from the level's own clean name, the bar comes from a
// real FStreamableHandle over the area's real package, and 1.0 can only be
// reached from HasLoadCompleted. The removal is the class's own predicate; a
// flow owner that used a timer instead would tear down a bar the engine still
// reports as streaming, and one that waited without asking would pin the first
// frame of the night behind a dead screen.

void AGrandpaNightGameMode::TickNightStartLoadingScreen()
{
	// THE SEAM, ONCE. The flag armed in BeginPlay is the memory that a front end
	// came up: the menu pauses the world, so the open state is never observable
	// from this actor's tick. When the menu is gone the seam has fired - whether
	// the player pressed Play or Escape from the main menu, both of which start
	// the night in place.
	if (bNightStartLoadingArmed)
	{
		UGNMenuSystem* const Menu = ResolveMenuSystem();
		// A missing subsystem consumes the seam too: nothing will ever close a
		// menu that does not exist, and waiting would silently keep the flag set
		// for the rest of the night.
		if (Menu == nullptr || !Menu->IsMenuOpen())
		{
			bNightStartLoadingArmed = false;
			PresentNightStartLoadingScreen();
		}
	}

	if (NightStartLoadingScreen == nullptr)
	{
		return;
	}

	// ⛔ THE ONLY TEARDOWN QUESTION, asked of the class that owns it. Both arms
	// are reachable on this path: a completed load holds for the dwell, and a
	// refused source (null path / no AssetManager) dismisses through the same
	// dwell after being asked. Anything else keeps the screen up - that is the
	// class's contract, not this function's choice.
	if (NightStartLoadingScreen->CanDismissNow())
	{
		NightStartLoadingScreen->RemoveFromParent();
		NightStartLoadingScreen = nullptr;
		UE_LOG(LogGNLog, Display,
			TEXT("[GNLog] loading screen removed dwell_s=%.2f (CanDismissNow true)"),
			NightStartLoadingDwellSeconds);
	}
}

void AGrandpaNightGameMode::PresentNightStartLoadingScreen()
{
	if (NightStartLoadingScreen != nullptr)
	{
		// One per night. A second call means the seam fired twice, which the
		// armed flag exists to prevent; say nothing and never replace a live
		// widget, because the replacement would be an unreported second screen.
		return;
	}

	UWorld* const World = GetWorld();
	if (World == nullptr || World->bIsTearingDown)
	{
		return;   // no world, no screen to own one
	}

	// The same precondition CreateWidget actually checks, and the same one
	// EnsureHudWidget spells out: a local controller with a valid Player.
	APlayerController* const PC = World->GetFirstPlayerController();
	if (PC == nullptr || PC->GetLocalPlayer() == nullptr)
	{
		return;
	}

	// ⛔ THE AREA IS RESOLVED BEFORE THE WIDGET EXISTS. An unknown level must not
	// produce a screen at all: the hero line is the area, and the class has no
	// honest way to draw one it cannot name. It would also sit in NoSource with
	// no load attempted, which CanDismissNow refuses forever - a pinned screen,
	// not merely a wrong label.
	EGNLoadingScreenPhase Phase = EGNLoadingScreenPhase::Park;
	if (!GNLoadingPhaseForLevelName(NightLevelName, Phase))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] loading screen NOT shown level=%s reason=not-a-night-level (no honest area name)"),
			*NightLevelName);
		return;
	}

	UGNLoadingScreen* const Widget = CreateWidget<UGNLoadingScreen>(
		PC, UGNLoadingScreen::StaticClass());
	if (Widget == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] loading screen FAILED level=%s reason=CreateWidget-returned-null"),
			*NightLevelName);
		return;
	}

	Widget->SetMinimumDwellSeconds(NightStartLoadingDwellSeconds);

	// ⛔ THE REAL PACKAGE OF THE AREA BEING ENTERED, taken from the world rather
	// than reassembled from the level's name (one owner for where a map lives).
	// PIE prefixes a world's package with UEDPIE_<n>_; RemovePIEPrefix is the
	// engine's own stripper (World.h:4457) and this project already uses it in
	// GNDifficultyProfile.cpp:292. On this product's Play path the package is the
	// map the night is ALREADY running in, so it is resident and the handle
	// completes on the first poll - which is the truth the screen shows. The
	// return value is logged rather than branched on: a refused source is still a
	// screen, and it still dismisses through CanDismissNow's refusal arm.
	const FString PackageName = UWorld::RemovePIEPrefix(World->GetOutermost()->GetName());
	const bool bLoadStarted = Widget->BeginLoadForArea(Phase, FSoftObjectPath(PackageName));

	// Z 150: over the night (the HUD is 10) and under the pause menu (200). The
	// main menu (100) is already closed on this path, so there is no conflict.
	if (!Widget->AddToPlayerScreen(/*ZOrder*/ 150))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] loading screen FAILED level=%s reason=AddToPlayerScreen-returned-false"),
			*NightLevelName);
		return;
	}

	NightStartLoadingScreen = Widget;

	// THE receipt, with the two fields that matter: load_started=0 is the honest
	// refused-source arm (the screen is still shown and still dismisses after the
	// dwell), and the phase is the area the hero line carries.
	UE_LOG(LogGNLog, Display,
		TEXT("[GNLog] loading screen shown level=%s phase=%s package=%s load_started=%d dwell_s=%.2f"),
		*NightLevelName, *UEnum::GetValueAsString(Phase), *PackageName,
		bLoadStarted ? 1 : 0, Widget->GetMinimumDwellSeconds());
}

UGNAudioDirector* AGrandpaNightGameMode::ResolveAudioDirector()
{
	// The one guard, so no caller can forget it and so a second instance can
	// never be produced: this is a UGameInstanceSubsystem (GNAudioDirector.h:396),
	// which the engine's subsystem collection has already created and owns, so
	// there is nothing to duplicate. IsValid() rather than a bare null test
	// because the cached pointer is a UPROPERTY over a whole game instance and a
	// teardown between two beats must read as "gone", not as a dangling call.
	if (IsValid(AudioDirector))
	{
		return AudioDirector;
	}

	// The SAME two-step PlayJumpscareStinger has always used, and it is the
	// correct one: UGameplayStatics::GetGameInstance(this) walks out of THIS
	// actor to the game instance that owns this world. Both nulls are logged,
	// because a headless test world has no game instance and a commandlet has no
	// audio device, and neither may fail silently.
	UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
	if (!GameInstance)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio director resolve FAILED reason=no-UGameInstance (GetGameInstance returned null)"));
		return nullptr;
	}

	UGNAudioDirector* const Found = GameInstance->GetSubsystem<UGNAudioDirector>();
	if (!Found)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] audio director resolve FAILED reason=no-UGNAudioDirector-subsystem on the game instance"));
		return nullptr;
	}

	AudioDirector = Found;

	// ONE line per night, and it is the line that distinguishes the three
	// possible "no audio" states from each other: this one says the mixer is up
	// and names it, so a later `BEAT ... no-UGNAudioDirector` can be read as the
	// resolver defect it is rather than as a missing instance.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] audio director up director='%s' resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])"),
		*Found->GetName());

	return AudioDirector;
}

void AGrandpaNightGameMode::SpawnThreat()
{
	// ADOPT a hand-placed Grandpa before considering a spawn.
	//
	// Levels ship Grandpa as a placed BP_Threat (L_ParkNight's BP_Threat_C_0 is
	// preserved working state, and it is the instance carrying the per-level
	// tuning plus the anim overrides). ThreatClass is EditAnywhere with no
	// default, so on a stock level it is null and this function used to return
	// immediately — meaning the placed actor never received SetGameMode, its GM
	// stayed null, and TransitionCheck bailed on its very first line
	// (`GM ? GM->GetPlayerCharacter() : nullptr`). The antagonist was therefore
	// completely inert in PIE: no hunting, no state changes, no audio cues.
	// Spawning a second copy instead would leave the level's copy inert again
	// and put two Grandpas in the park, so adoption is the only correct path.
	if (!Threat)
	{
		// First (and only needed) placed threat. An `if`, not a for/break: the
		// loop's increment could never execute, which is what -Wloop-analysis
		// reported. Same single-object search.
		TActorIterator<AGNThreat> It(GetWorld());
		if (It)
		{
			Threat = *It;
		}
		if (Threat)
		{
	// A placed actor wins outright, even when ThreatClass is also set:
		// spawning as well would put two Grandpas in the level.
		Threat->SetGameMode(this);
		ProjectAdoptedThreatOntoNavMesh(*Threat);
		return;
	}

	}

	if (!ThreatClass)
	{
		// Nothing placed and no class to spawn (e.g. menu level) — silent night.
		return;
	}

	// Snap the requested spawn onto the navmesh before spawning. Same class of
	// defensive fix as the IsAlreadyBound guard in GNThreat::BeginPlay: every
	// later MoveToLocation fails from an off-navmesh point, so one bad floor
	// height in a level would leave Grandpa unable to walk for the whole night.
	FVector SpawnLocation = ThreatSpawnLocation;
	if (UNavigationSystemV1* NavSys = UNavigationSystemV1::GetCurrent(GetWorld()))
	{
		FNavLocation Projected;
		if (NavSys->ProjectPointToNavigation(ThreatSpawnLocation, Projected, FVector(ThreatSpawnNavSnapRadius)))
		{
			SpawnLocation = Projected.Location;
		}
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Threat = GetWorld()->SpawnActor<AGNThreat>(ThreatClass, SpawnLocation, FRotator(0.0f, 0.0f, 0.0f), Params);
	if (Threat)
	{
		Threat->SetGameMode(this);
	}
}

namespace GrandpaNightStage
{
	// THE ONE ROW, and the only owner of the shot's staging datum.
	//
	// (624, 1197, 348.2) is the measured opening position of both committed
	// re-shoot nights - the first cine sample of w22_result_AFTER1.json and
	// w22_result_L_HomeDawn.json. It is the actor's capsule centre (a threat_loc,
	// not a floor point), inside the authored envelope, and it was already
	// rendered readable at g000 in both nights.
	//
	// -50.8 deg is the bearing from the mark to the shipped lens at
	// (1550, 60, 415): atan2(-1137, 926), so he faces the camera.
	static const FVector CS03StageMark(624.0f, 1197.0f, 348.2f);
	static constexpr float CS03StageYaw = -50.8f;

	static const FName CS03DawnName(TEXT("CS_03_Dawn"));
}

bool AGrandpaNightGameMode::StageThreatForCutscene(FName CutsceneName)
{
	using namespace GrandpaNightStage;

	// THE SCOPE. CS_03_Dawn is the only cutscene whose framing depends on where
	// the antagonist is standing; every other cutscene must leave the AI alone,
	// or a cutscene added later would freeze the night behind the camera.
	if (CutsceneName != CS03DawnName)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene stage cutscene='%s' applied=0 reason=not-scoped"),
			*CutsceneName.ToString());
		return false;
	}

	if (!Threat)
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene stage cutscene='%s' mark=(%.1f,%.1f,%.1f) yaw=%.1f applied=0 reason=no-threat"),
			*CutsceneName.ToString(),
			CS03StageMark.X, CS03StageMark.Y, CS03StageMark.Z, CS03StageYaw);
		return false;
	}

	// Every line carries mark= and yaw= so the re-shoot log states the pose that
	// was actually applied, not the one the table intended.
	Threat->BeginStagedHold(CS03StageMark, CS03StageYaw);
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene stage cutscene='%s' mark=(%.1f,%.1f,%.1f) yaw=%.1f applied=1"),
		*CutsceneName.ToString(),
		CS03StageMark.X, CS03StageMark.Y, CS03StageMark.Z, CS03StageYaw);
	return true;
}

void AGrandpaNightGameMode::ReleaseStagedThreat()
{
	// Idempotent by construction: the endpoint calls this on the natural finish,
	// on StopCutscene and on EndPlay, and a teardown can run more than one. The
	// reason= field tells a reader which case this was, so a release that never
	// had a stage to undo is visible rather than silent.
	const bool bApplied = Threat != nullptr && Threat->IsStagedHold();
	if (bApplied)
	{
		Threat->EndStagedHold();
	}
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene stage release applied=%d reason=%s"),
		bApplied ? 1 : 0,
		Threat == nullptr ? TEXT("no-threat")
			: (bApplied ? TEXT("staged") : TEXT("not-staged")));
}

void AGrandpaNightGameMode::ArmPhotoCapture()
{
	// A DETERMINISTIC SUBJECT FOR A PACKAGED CAPTURE, AND NOTHING ELSE.
	//
	// Why this exists at all: a cloak colour and a 4 cm height change cannot be
	// checked by assertion, and letting the AI bring him into frame is not
	// reliable enough to gate a visual change on. A 12 s Charge buys roughly
	// 2.9-3.1 km, while beats open 4.8-7.0 km away (w93), so two 360-degree
	// camera sweeps in the shipped build caught him zero times in 160 s. A
	// capture gate that only sometimes has a subject is not a gate.
	//
	// INERT WITHOUT THE SWITCH. FParse::Param matches one literal command-line
	// parameter, so a normal launch - editor, PIE, or the shipped exe - never
	// reaches either function below. Same class of affordance as gn.night.autoplay
	// (GNMenuSystem.cpp:2908): a capture tool that ships and does nothing.
	if (!FParse::Param(FCommandLine::Get(), TEXT("gnphoto")))
	{
		return;
	}

	// One second AFTER the front end closes rather than at BeginPlay.
	// PresentMainMenu() pauses the world and a paused world does not tick
	// timers, so this fires on the first unpaused second - which is also the
	// first second the control rotation is the PlayerStart's authored yaw.
	GetWorldTimerManager().SetTimer(
		PhotoCaptureTimer, this, &AGrandpaNightGameMode::PlaceThreatForPhotoCapture, 1.0f, false);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] photo capture ARMED flag=-gnphoto delay_s=1.00 subject=threat "
			 "reason=a-visual-change-cannot-be-gated-on-an-arrival-that-may-not-happen"));
}

void AGrandpaNightGameMode::PlaceThreatForPhotoCapture()
{
	if (!Threat || !PlayerCharacter)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] photo capture SKIPPED threat=%s player=%s - nothing placed, so the night is unchanged"),
			Threat ? TEXT("present") : TEXT("null"),
			PlayerCharacter ? TEXT("present") : TEXT("null"));
		return;
	}


	// WHY THE CAMERA MOVES AND THE SUBJECT DOES NOT.
	//
	// Five captures on 2026-11-23 failed to put a 196 cm body in a frame, and the last
	// three had already been "fixed" by searching for somewhere the PLAYER could see:
	//   * `forward * 420` with a 250 cm nav snap spent ten frames on a parapet - the snap
	//     dropped him onto the court three metres below the gate wall;
	//   * refusing any floor that was not on the player's own plane then placed him
	//     nowhere at all: every bearing failed, the camera was never turned, and the
	//     frames were the same parapet;
	//   * keeping the best candidate and aiming in 3D placed him on the player's own
	//     plane and aimed at him correctly - and framed the gate fence, because its slats
	//     are thin enough that a line trace passes straight between them;
	//   * starting the fan at 180 degrees, away from the authored view, found no navmesh
	//     behind the spawn at all and fell back to forward: the same fence. That run also
	//     showed the other half of the problem - 450 cm is inside his reach, so `_pfront`
	//     was the "you were caught" page rather than a photograph.
	//
	// The mistake was anchoring the shot to the player. The spawn is a narrow apron
	// between a fence and the edge of the navmesh, and nothing about the shot needs it.
	// So the subject stays where the level already put him - the spot BeginPlay projected
	// onto the navmesh, which four full PACKAGED nights have walked - and the CAMERA is
	// spawned at a measured range and bearing from him. A camera actor is not tied to the
	// navmesh, so there is no spot to search and nothing to fall back to.
	float PhotoBearing = 0.0f;
	FParse::Value(FCommandLine::Get(), TEXT("gnphotobearing="), PhotoBearing);
	float PhotoSubjectYaw = 0.0f;
	FParse::Value(FCommandLine::Get(), TEXT("gnphotoside="), PhotoSubjectYaw);
	const bool bPhotoWalk = FParse::Param(FCommandLine::Get(), TEXT("gnphotowalk"));
	const bool bLetHimMove = bPhotoWalk || FParse::Param(FCommandLine::Get(), TEXT("gnphotomove"));

	// Feet, not capsule centre: GetNavAgentLocation on a character is the capsule's
	// bottom, so chest height is a fixed offset from a known datum instead of a number
	// that moves with the capsule this pass changed.
	const FVector Subject = Threat->GetNavAgentLocation();
	const FVector Chest = Subject + FVector(0.0f, 0.0f, 110.0f);

	// Range and lift are switches because the 2026-11-23 sweep produced eight frames of a
	// fence from eight different bearings: either the subject is not where his own nav
	// location says, or this is not the view being rendered. A 20 m aerial view, and a
	// screen-projection readout of the subject below, separate those two answers in one run
	// instead of another afternoon of guesses.
	float PhotoCamDistanceCm = 520.0f;
	FParse::Value(FCommandLine::Get(), TEXT("gnphotodist="), PhotoCamDistanceCm);
	float PhotoCamLiftCm = 25.0f;
	FParse::Value(FCommandLine::Get(), TEXT("gnphotolift="), PhotoCamLiftCm);

	// Walking shot: the camera goes on the line between him and the player, which is the line
	// he is about to walk down. A fixed camera anywhere else photographs his back receding.
	//
	// And he has to be ENABLED to walk at all. The night leaves him disabled until the first
	// chase beat (GNThreat.cpp:1474 is `SetActorHiddenInGame(!bEnabled)`), and a disabled
	// threat neither walks nor animates - the 15:37 run took eight frames of a standing man at
	// 20 m, which is a portrait, not a walking frame.
	if (bPhotoWalk && Threat)
	{
		Threat->SetThreatEnabled(true);
	}
	if (bPhotoWalk && PlayerCharacter)
	{
		PhotoBearing = (PlayerCharacter->GetActorLocation() - Subject).Rotation().Yaw;
	}

	FVector CamLoc = Chest
		+ FRotator(0.0f, PhotoBearing, 0.0f).Vector() * PhotoCamDistanceCm
		+ FVector(0.0f, 0.0f, PhotoCamLiftCm);
	bool bCamClear = false;

	// Body-width sweep, not a pin trace. A 45 cm sphere cannot pass between gate slats the
	// way a ray can, which is the failure this fixes; and the bearings are tried outward
	// from the requested one, so a wall behind him costs a step rather than the run.
	{
		FCollisionQueryParams SightParams(TEXT("GNPhotoSight"), false, PlayerCharacter);
		SightParams.AddIgnoredActor(Threat);

		static const float SightBearings[7] = { 0.0f, 35.0f, -35.0f, 70.0f, -70.0f, 105.0f, -105.0f };
		for (const float Extra : SightBearings)
		{
			const float Bearing = PhotoBearing + Extra;
			const FVector Candidate = Chest
				+ FRotator(0.0f, Bearing, 0.0f).Vector() * PhotoCamDistanceCm
				+ FVector(0.0f, 0.0f, PhotoCamLiftCm);

			FHitResult Sight;
			const bool bBlocked = GetWorld()->SweepSingleByChannel(
				Sight, Candidate, Chest, FQuat::Identity, ECC_Visibility,
				FCollisionShape::MakeSphere(45.0f), SightParams);
			if (!bBlocked)
			{
				CamLoc = Candidate;
				PhotoBearing = Bearing;
				bCamClear = true;
				break;
			}
		}
	}

	const FRotator CamRot = (Chest - CamLoc).Rotation();

	// A real camera actor through the game's own view target: no free-camera debug
	// affordance, no change to the pawn, and the HUD keeps drawing, so the frame is the
	// frame a player would see.
	FActorSpawnParameters CameraSpawn;
	CameraSpawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* const PhotoCamera = GetWorld() ? GetWorld()->SpawnActor<ACameraActor>(
		ACameraActor::StaticClass(), CamLoc, CamRot, CameraSpawn) : nullptr;
	if (PhotoCamera)
	{
		PhotoCamera->GetCameraComponent()->SetFieldOfView(55.0f);
		if (APlayerController* const PhotoController = Cast<APlayerController>(PlayerCharacter->GetController()))
		{
			PhotoController->SetViewTargetWithBlend(PhotoCamera, 0.0f);

			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] photo capture VIEWTARGET requested=%s actual=%s"),
				*GetNameSafe(PhotoCamera), *GetNameSafe(PhotoController->GetViewTarget()));

			FVector2D SubjectScreen(-1.0f, -1.0f);
			const bool bSubjectOnScreen =
				PhotoController->ProjectWorldLocationToScreen(Threat->GetActorLocation(), SubjectScreen);
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] photo capture SUBJECT_VIEW on_screen=%d screen=(%.0f,%.0f) ")
				TEXT("actor=(%.1f,%.1f,%.1f) hidden=%d mesh_visible=%d"),
				bSubjectOnScreen ? 1 : 0, SubjectScreen.X, SubjectScreen.Y,
				Threat->GetActorLocation().X,
				Threat->GetActorLocation().Y,
				Threat->GetActorLocation().Z,
				Threat->IsHidden() ? 1 : 0,
				(Threat->GetMesh() && Threat->GetMesh()->IsVisible()) ? 1 : 0);

			// AND RE-ASSERT IT. One write at t+1 s is a race, not a setting: the cutscene
			// endpoint and the menu both call SetViewTarget on their own schedule, and the
			// 14:40 run photographed the pawn's own view - the gate fence - while this
			// function had already returned having "set" the camera. A half-second loop
			// makes the shot survive whoever else writes the view target.
			//
			// The same loop re-shows the subject. GNThreat.cpp:1474 is
			// `SetActorHiddenInGame(!bEnabled)`, and the night leaves him disabled until the
			// first chase beat - so eight cameras were aimed at his chest on 2026-11-23 and
			// photographed a fence, because he was in the level and hidden in game. Nothing
			// about that is a camera problem, and no amount of bearing search can fix it.
			TWeakObjectPtr<ACameraActor> WeakCamera(PhotoCamera);
			TWeakObjectPtr<AGNThreat> WeakThreat(Threat);
			FTimerHandle HoldHandle;
			GetWorldTimerManager().SetTimer(HoldHandle, FTimerDelegate::CreateWeakLambda(this, [WeakCamera, WeakThreat]()
			{
				ACameraActor* const Cam = WeakCamera.Get();
				if (!Cam)
				{
					return;
				}
				if (AGNThreat* const Shown = WeakThreat.Get())
				{
					Shown->SetActorHiddenInGame(false);
				}
				if (APlayerController* const Held = Cast<APlayerController>(Cam->GetWorld()->GetFirstPlayerController()))
				{
					Held->SetViewTargetWithBlend(Cam, 0.0f);
				}
			}), 0.5f, true);
		}
	}

	// Standing still keeps the shot a portrait and keeps him out of the player's reach -
	// the run that ended on the death page had him 450 cm away and closing. The AI
	// controller is stopped too, because otherwise it turns him back towards the player
	// every tick and the portrait becomes a three-quarter of his shoulder.
	//
	// For the walking frame the caller asks for all of this to be left alone, and the
	// burst is then fast enough to catch him mid-stride before he crosses the 520 cm.
	if (!bLetHimMove)
	{
		if (UCharacterMovementComponent* const Move = Threat->GetCharacterMovement())
		{
			Move->StopMovementImmediately();
			Move->DisableMovement();
		}
		if (AController* const ThreatController = Threat->GetController())
		{
			ThreatController->SetActorTickEnabled(false);
		}
		Threat->SetActorRotation(FRotator(0.0f, (CamLoc - Subject).Rotation().Yaw + PhotoSubjectYaw, 0.0f));
	}

	// Shown once here as well as in the hold loop, so the very first frame after placement -
	// the one `_pfront` is taken from - cannot land in the window before the loop's first
	// half second.
	Threat->SetActorHiddenInGame(false);
	if (USkeletalMeshComponent* const ThreatMesh = Threat->GetMesh())
	{
		ThreatMesh->SetVisibility(true, true);
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] photo capture CAMERA subject=(%.1f,%.1f,%.1f) cam=(%.1f,%.1f,%.1f) ")
		TEXT("dist=%.1fcm bearing=%.1f clear=%d fov=55.0 move=%d"),
		Subject.X, Subject.Y, Subject.Z, CamLoc.X, CamLoc.Y, CamLoc.Z,
		FVector::Dist(CamLoc, Chest), PhotoBearing, bCamClear ? 1 : 0, bLetHimMove ? 1 : 0);

	// The height claim this capture exists to show, restated where the camera can see it.
	// The derivation that turns this number into the mesh's component scale is
	// GNThreat.cpp:1242; the capsule it divides into is the one this pass moved from 96
	// to 98.
	if (const UCapsuleComponent* const Capsule = Threat->FindComponentByClass<UCapsuleComponent>())
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] photo capture SUBJECT capsule_half_height=%.1fcm standing_height=%.1fcm"),
			Capsule->GetUnscaledCapsuleHalfHeight(),
			Capsule->GetUnscaledCapsuleHalfHeight() * 2.0f);
	}
}

void AGrandpaNightGameMode::ProjectAdoptedThreatOntoNavMesh(AGNThreat& InThreat)
{
	// THE ADOPTION BRANCH HAD NO PROJECTION, AND THE HEADER SAYS IT SHOULD HAVE.
	//
	// GrandpaNightGameMode.h:516-522 states the invariant without qualification:
	// "Grandpa's only movement primitive is MoveToLocation, which fails from an
	// off-navmesh point, so a spawn that lands a few cm inside a floor would leave
	// him unable to walk at all. Projected onto the navmesh before spawning."
	// GNThreat.h:299-301 repeats it for the other end of the same problem
	// (FindRetreatDestination returns false rather than issue a hopeless request).
	//
	// The implementation honoured that for exactly ONE of the two ways a threat
	// comes into existence. The spawn path at :318-322 projects
	// ThreatSpawnLocation. The adoption path — the one L_ParkNight actually uses,
	// because BP_Threat_C_0 is placed and ThreatClass has no default
	// (header:159-161) — returned at :302 with the actor wherever the level
	// author put it, unprojected. So the documented protection did not exist for
	// the only Grandpa this project ships, and a placed actor a few cm inside the
	// gazebo floor would be unable to walk for the entire night.
	//
	// THE SYMPTOM THIS EXPLAINS, from the 2026-09-28 10:22:55 PIE session
	// (Saved/Logs/NightWithGrandpa_2.log):
	//   chase start beat=CHASE_1_YardSprint ... threat=(0,0,96) contact=2970cm
	//   chase end   beat=CHASE_1_YardSprint outcome=Timeout ... threat=(0,0,96)
	//   chase start beat=CHASE_2_TowerClimb ... threat=(0,0,96) contact=2970cm
	//   chase end   beat=CHASE_2_TowerClimb outcome=Timeout ... threat=(0,0,96)
	// threat=(0,0,96) is byte-identical at 1 h and at 3 h. Z=96 is the CENTRE of
	// an R44/H192 capsule, i.e. a pawn standing on ground at Z=0. The world
	// origin of L_ParkNight is the gazebo (GNThreat.h:320-325), so he is standing
	// on the gazebo, and a gazebo platform authored at actor scale 100 is exactly
	// the kind of geometry that carries no navmesh polygon.
	//
	// Note the Z this requests. GetActorLocation() on an ACharacter is the
	// capsule CENTRE, not the feet, so a point at Z=96 is 96 cm above the floor
	// it is standing on. ProjectPointToNavigation's own query extent is
	// DefaultQueryExtent Z=250 (Config/DefaultEngine.ini:778), so that is inside
	// the extent and is not itself a reason a projection would fail — but the
	// projection is what turns "96 cm above whatever is down there" into "on the
	// polygon that is actually there".
	//
	// The failure is LOGGED, not swallowed, because a failed projection is the
	// single most informative line this whole diagnosis can produce: it is the
	// difference between "he is on the navmesh and something else stopped him"
	// and "there is no navmesh under him", and nothing in GNThreat can tell the
	// two apart (all four MoveToLocation calls at GNThreat.cpp:792, :803, :815,
	// :833 discard their EPathFollowingRequestResult, so a Failed request is
	// completely silent).
	//
	// ---- THE 2026-09-29 PIE FAILURE, AND WHY 15 m IS NOT THE DISTANCE ----
	//
	// PIE logged this line verbatim, twice, at 200 cm and then never again:
	//   threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0)
	//                                        snap_radius=200cm
	// and both scripted chases closed with outcome=Timeout threatState=Wander.
	// The 15 m reading is a red herring, and the engine source is what says so.
	//
	// `requested` is InThreat.GetActorLocation() — the failure is REPORTING WHERE
	// HE ALREADY STOOD, not a distance being asked of navigation. And the query
	// it fed is a local box, not a range: PImplRecastNavMesh.cpp calls
	// dtNavMeshQuery::findNearestPoly2D, which searches on X and Y only and then
	// snaps Z onto the polygon it found. The 200 cm is a half-width in the
	// horizontal plane and the Z of the request is nearly irrelevant.
	//
	// So the plain statement of the failure is: the 200 cm box centred on the
	// placed point contains no navmesh polygon. Not "too far", not "too low" —
	// EMPTY. Nothing navigation can do with a single 200 cm box repairs that, and
	// that is the defect: this function had exactly ONE attempt, and its failure
	// branch returned. One BeginPlay, one attempt, one empty box, and for the
	// rest of the night the antagonist is standing on ground no Recast polygon
	// was ever built for. Every later MoveToLocation is then issued from an
	// off-navmesh start, where the path following component fails the path
	// request — SILENTLY, because all four calls in GNThreat (cpp:792, :803, :815
	// and :833) throw away their EPathFollowingRequestResult. The symptom is
	// exactly the observed one: threatState=Wander forever, outcome=Timeout, and
	// no error anywhere, because the only line that could have said why is the one
	// that was never given a second chance to succeed.
	//
	// ---- THE FIX: a ladder, and what a wider rung is allowed to mean ----
	//
	// Same idiom as AGNThreat::FindRetreatDestination (GNThreat.cpp:854), which
	// already walks a ladder of progressively SMALLER requests when a full one
	// lands on the wrong island. This one walks progressively WIDER ones when a
	// request found nothing at all. It is not that function and must not become a
	// second copy of it: FindRetreatDestination is private to GNThreat
	// (GNThreat.h:301) and answers a different question — "where is a spot to
	// retreat TO" — while this answers "put the actor I am holding ON the mesh".
	// GNThreat has no self-placement of its own (zero SetActorLocation /
	// SetNavAgentLocation calls in the whole file), so this remains the only
	// implementation of that job, and the only one there has to be.
	//
	// The ladder is built FROM ThreatSpawnNavSnapRadius rather than hard-coding
	// 200, so a level that retunes the authored value gets a proportional
	// ladder, and rung 0 is still exactly the level author's number.
	//
	// A wider rung is NOT a bigger snap radius used to paper over a hole. Two
	// things keep that honest. First, the engine does not silently clamp the
	// extent: NavigationSystem.cpp:2194 passes the caller's Extent straight
	// through (`IsValidExtent(Extent) ? Extent : DefaultQueryExtent`), and
	// RecastNavMesh.h:1284 touches only Z. So rung 0 still reports rung 0, and
	// the success line prints WHICH rung landed — a level author reading the log
	// learns that Grandpa had to be recovered from 15 m away, which is the level
	// defect this is papering over. Second, a wider rung still returns the
	// GEOMETRICALLY NEAREST polygon to where he stands, which is the point he
	// could walk to: if any walkable ground lay between him and the hit,
	// findNearestPoly2D would have returned that instead. Reachability is
	// therefore structural, not assumed.
	const float ExtentLadder[] = { ThreatSpawnNavSnapRadius, ThreatSpawnNavSnapRadius * 3.0f, ThreatSpawnNavSnapRadius * 7.5f };
	const int32 LadderCount = static_cast<int32>(UE_ARRAY_COUNT(ExtentLadder));

	const FVector Requested = InThreat.GetActorLocation();

	// Unchanged from before, and deliberately so: a level with no nav system at
	// all keeps the raw authored location rather than being moved to an
	// arbitrary guess. Only a genuine hit ever replaces it.
	FVector Projected = Requested;
	int32 LandedRung = INDEX_NONE;

	UNavigationSystemV1* const NavSys = UNavigationSystemV1::GetCurrent(GetWorld());
	if (NavSys)
	{
		for (int32 Index = 0; Index < LadderCount; ++Index)
		{
			FNavLocation Hit;
			if (NavSys->ProjectPointToNavigation(Requested, Hit, FVector(ExtentLadder[Index])))
			{
				Projected = Hit.Location;
				LandedRung = Index;
				break;
			}
		}
	}

	if (LandedRung == INDEX_NONE)
	{
		// A no-nav-system world and a world whose Recast mesh is empty under
		// Grandpa are completely different faults and the old line conflated
		// them into "no navmesh polygon within reach", which is simply false in
		// the first case. Split, and name the two real causes of the second.
		const TCHAR* const Reason = NavSys
			? TEXT("no-polygon-within-max-ladder-extent — the NavMeshBoundsVolume does not cover this point, or the navmesh was never built there")
			: TEXT("no-UNavigationSystemV1 in this world — nothing can be projected at all");

		// THE BAKE IS ASYNCHRONOUS, SO A FAILED PROJECTION IS NOT YET A LEVEL FAULT.
		//
		// This line used to end the story: one BeginPlay, one attempt, one empty
		// box, and the antagonist stood still until dawn. That reading was wrong
		// for a reason that is measurable, and the two cases are now separated.
		//
		// MEASURED 2026-09-29, same level, same build, same placed actor, only the
		// PIE warmup changed:
		//   warmupSeconds = 6.0  ->  threat nav projection FAILED, rungs 200/600/
		//        1500 all empty, ZERO move requests for the whole session, actor
		//        never left (0,0,96).
		//   warmupSeconds = 25.0 ->  the same call SUCCEEDED, landing him at
		//        (-21,-184,113) - i.e. the polygons arrived, just late.
		// The Recast build in the first session logged
		// "FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build
		// time: 12.89s", which is longer than the 6 s that was allowed. So a
		// projection that fails at BeginPlay is very often just a projection that
		// ran early, and reporting that as a broken NavMeshBoundsVolume sends
		// the reader to edit a volume that is not at fault.
		//
		// So the failure now retries on a timer instead of concluding the night.
		// The ladder itself is unchanged - a real hole in the level will still
		// fail every rung on every attempt, and the give-up line below names that
		// case honestly. What changes is only WHEN we decide.
		// A FAILED PROJECTION DOES NOT RE-ARM ITS OWN TIMER. The retry loop owns
		// the schedule, and the first call comes from BeginPlay, which is not the
		// timer at all. Re-arming here produced an unbounded loop that also RESET
		// the attempt counter to 1 on every pass, so the give-up branch could
		// never be reached and the budget was a fiction - observed live as 20+
		// identical "attempt 1/10" lines with GAVE UP count 0.
		//
		// The attempt counter belongs to the caller. The initial call counts as
		// attempt 1; each timer tick increments before re-entering.
		PendingNavProjection = &InThreat;
		if (NavProjectionAttempts == 0)
		{
			NavProjectionAttempts = 1;
		}

		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] threat nav projection FAILED (attempt %d/%d) threat='%s' requested=(%.0f,%.0f,%.0f) rungs=(%.0f,%.0f,%.0f)cm reason=%s - the Recast bake may still be running, so this will be retried; a level that fails every attempt has a NavMeshBoundsVolume that does not cover the spawn, which no retry can fix."),
			NavProjectionAttempts, ThreatNavProjectionRetryCount,
			*InThreat.GetName(), Requested.X, Requested.Y, Requested.Z,
			ExtentLadder[0], ExtentLadder[1], ExtentLadder[2], Reason);

		// Arm only if not already running, so the initial call arms it once and
		// the ticks reuse the same looping handle.
		if (!GetWorldTimerManager().IsTimerActive(NavProjectionRetryTimer))
		{
			GetWorldTimerManager().SetTimer(
				NavProjectionRetryTimer, this, &AGrandpaNightGameMode::RetryAdoptedThreatProjection,
				ThreatNavProjectionRetryDelaySeconds, /*bLoop=*/true);

			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] threat nav projection: retrying every %.1fs for up to %d attempts. Until one lands he is off-mesh and will not move, because MoveToLocation fails from an off-navmesh start and GNThreat discards EPathFollowingRequestResult (cpp:792,803,815,833)."),
				ThreatNavProjectionRetryDelaySeconds, ThreatNavProjectionRetryCount);
		}
		return;
	}

	// GetActorLocation() on an ACharacter is the capsule CENTRE, not the feet,
	// while Projected is a point ON the polygon's surface. Setting the actor
	// there buries him: with InitCapsuleSize(44, 96) (GNThreat.cpp:336) the
	// capsule bottom lands 96 cm BELOW the floor, and bCanWalkOffLedges=false
	// (GNThreat.cpp:356) then forbids moving off a floor he does not have.
	//
	// MEASURED, in a live PIE session, on the 2026-09-29 build: four
	// MoveToLocation requests each returned RequestSuccessful and Grandpa
	// travelled 0 cm, because he was embedded. Raising him by the capsule half
	// height and re-issuing made him walk 2265 cm on his own Wander legs
	// (_staging/nav_proof_report.txt, arms C and D). The requests were never
	// the problem; he simply could not take a step.
	//
	// Read the half height from the actor rather than hardcoding 96, so a
	// change to InitCapsuleSize cannot silently reintroduce the burial.
	//
	// NOT the same thing as clearance, and an offset was tried and removed: a
	// 5 cm lift here is entirely consumed by falling on the first tick, and
	// measured resting heights came out identical with and without it (bottom at
	// Z=17.1 against a polygon at Z=20, _staging/nav_patrol_report.txt). The
	// residual few centimetres of resting penetration is a floor problem, not a
	// placement problem.
	//
	// CORRECTED 2026-09-29. This comment used to end "...and is handled by
	// bAlwaysCheckForFloor in the AGNThreat constructor". THAT SYMBOL DOES NOT
	// EXIST. There is no `bAlwaysCheckForFloor` anywhere in the UE 5.8.3 source
	// tree - it is the legacy pre-5.x spelling. The real property is
	// `bAlwaysCheckFloor` (CharacterMovementComponent.h:1046), and it was not
	// set in the constructor either, so the fix was documented here and never
	// written: the class compiled clean, spawned a grounded-looking capsule on a
	// navmesh, accepted every move request, and walked nowhere. `bAlwaysCheckFloor`
	// is now actually set, in the AGNThreat constructor. Nothing here needs a
	// magic number, which is why this function still has none.
	const float CapsuleHalfHeight = InThreat.GetSimpleCollisionHalfHeight();
	const FVector StandingLocation(Projected.X, Projected.Y, Projected.Z + CapsuleHalfHeight);

	// Same rule as before, and the actor is still only MOVED when the projection
	// actually landed somewhere: SetActorLocation on an adopted, level-authored
	// actor with an identical target is a needless physics notification.
	const bool bMoved = !StandingLocation.Equals(Requested);
	if (bMoved)
	{
		InThreat.SetActorLocation(StandingLocation, /*bSweep*/ false, nullptr, ETeleportType::TeleportPhysics);
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] threat nav projection threat='%s' requested=(%.0f,%.0f,%.0f) projected=(%.0f,%.0f,%.0f) standing=(%.0f,%.0f,%.0f) capsule_half_height=%.0fcm moved=%d rung=%d searched_extent=%.0fcm travelled=%.0fcm%s"),
		*InThreat.GetName(), Requested.X, Requested.Y, Requested.Z,
		Projected.X, Projected.Y, Projected.Z,
		StandingLocation.X, StandingLocation.Y, StandingLocation.Z, CapsuleHalfHeight,
		bMoved ? 1 : 0,
		LandedRung, ExtentLadder[LandedRung], FVector::Dist(Requested, Projected),
		// rung 0 is the healthy case and says nothing more; any later rung means
		// the level placed him somewhere navigation does not cover, which the log
		// must not let the next session rediscover from scratch.
		LandedRung == 0 ? TEXT("") : TEXT(" RECOVERED_FROM_OFF_MESH — the level placed him off the navmesh"));

	// A rung landed, so the bake is far enough along for this point. Stop the
	// retry loop, and say how many attempts it actually took, because "he is on
	// the navmesh" and "he was on it the first time" are very different facts for
	// whoever reads this log next — the first is a working level, the second is a
	// level whose bake happened to be lucky this session.
	if (NavProjectionAttempts > 1)
	{
		// (attempts - 1) intervals, not attempts: the FIRST attempt runs
		// synchronously from the spawn path, so N attempts span N-1 waits of
		// ThreatNavProjectionRetryDelaySeconds (RV04-07). The old product
		// overstated the elapsed time by one interval on every retried spawn.
		const float ElapsedWaitSeconds =
			FMath::Max(0, NavProjectionAttempts - 1) * ThreatNavProjectionRetryDelaySeconds;
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] threat nav projection: landed on rung %d after %d attempts over %.1fs. The bake was simply slower than BeginPlay — this is the warm-6s case, not a broken volume."),
			LandedRung, NavProjectionAttempts, ElapsedWaitSeconds);
	}

	GetWorldTimerManager().ClearTimer(NavProjectionRetryTimer);
	PendingNavProjection.Reset();
	NavProjectionAttempts = 0;
}

void AGrandpaNightGameMode::RetryAdoptedThreatProjection()
{
	// The actor can be gone: a level transition destroys it, and the weak pointer
	// is the only reason this timer is safe to leave armed at all.
	if (!PendingNavProjection.IsValid())
	{
		GetWorldTimerManager().ClearTimer(NavProjectionRetryTimer);
		return;
	}

	// A SUCCESSFUL LATE ATTEMPT IS THE NORMAL CASE, and the retry path has to be
	// able to reach it. The budget is deliberately large enough to outlive the
	// measured 12.89 s Recast tile build with room to spare, because the thing
	// being waited on is asynchronous and its duration is not bounded by anything
	// this function can see.
	if (NavProjectionAttempts >= ThreatNavProjectionRetryCount)
	{
		// Every rung, on every attempt, for the whole budget. This one IS a real
		// level fault, and it is the only case that is.
		//
		// Same interval arithmetic as the success line: the first attempt ran
		// immediately, so N attempts span N-1 retry delays (RV04-07).
		const float ElapsedWaitSeconds =
			FMath::Max(0, NavProjectionAttempts - 1) * ThreatNavProjectionRetryDelaySeconds;
		UE_LOG(LogGNLog, Error,
			TEXT("[GNLog] threat nav projection GAVE UP after %d attempts over %.1fs. This is a real level fault, not a slow bake: no Recast polygon exists within %.0fcm of the spawn. Fix the NavMeshBoundsVolume, or move Grandpa somewhere it covers. He will stand still for the rest of the night."),
			NavProjectionAttempts, ElapsedWaitSeconds,
			ThreatSpawnNavSnapRadius * 7.5f);
		GetWorldTimerManager().ClearTimer(NavProjectionRetryTimer);
		PendingNavProjection.Reset();
		return;
	}

	++NavProjectionAttempts;

	// The same call with the same ladder. A success inside it clears the timer
	// and resets the counter, so none of that bookkeeping is duplicated here.
	ProjectAdoptedThreatOntoNavMesh(*PendingNavProjection.Get());
}

void AGrandpaNightGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// The HUD comes up before anything else in the frame, so the very first
	// visible frame of the night already has its clock. Deferred from BeginPlay
	// because CreateWidget needs a local controller - see EnsureHudWidget().
	EnsureHudWidget();

	// The loading screen seam and its one teardown question. ABOVE the night-over
	// early-out below: a night that resolves while the screen is still holding
	// its dwell must not leave it pinned over the result.
	TickNightStartLoadingScreen();

	// The scare beat runs FIRST and ABOVE the night-over early-out below.
	//
	// This ordering is load-bearing and is the fix for the scare having no
	// length. Before this pass, NotifyPlayerDied() ended the night on the spot
	// (FinishNight(false) -> SetThreatEnabled(false) -> SetActorHiddenInGame(true),
	// GNThreat.cpp:326-332), so the Grab one-shot that GNThreat.cpp:444 had just
	// been hoisted to issue was handed to an actor hidden in the same frame —
	// the exact defect Research/threat_anim_pie_2026-09-27.md F9 measured, and the
	// one its §5.2 calls "not fixable in C++" because the Blueprint was expected
	// to un-hide him. It is fixable in C++ and it is fixed here, by giving the
	// beat a duration instead of having the presentation fight the hide.
	//
	// The early-out itself is untouched, and that is deliberate: once the player
	// is dead the night clock must stop, or an eight-minute night could tick
	// through to 6:00 during the scare and produce a WIN on the same frame as a
	// death. The win/lose latch enforces the same thing a second time, from the
	// other side.
	if (TerminalState == EGNTerminalState::Jumpscare)
	{
		TickJumpscare(DeltaSeconds);
	}

	// The GDD §12 chase runs in the same place, for the same structural reason.
	//
	// A chase has to be able to RESOLVE after the night has a result. If he
	// catches you mid-beat, the scare starts, bNotifiedDeath latches, and the
	// early-out below starts refusing everything — so a chase polled below that
	// gate would sit open forever, the player's sprint gate would stay open with
	// it, and the one chase outcome a PIE run most needs to see is the one that
	// can never be logged. UpdateChase resolves that as EGNChaseOutcome::Captured
	// by polling PlayerCharacter->IsDead(), the same pattern
	// AGNThreat::TransitionCheck uses (GNThreat.cpp:880), which also means this
	// half needs no cooperation from NotifyPlayerDied and cannot be broken by
	// however that function is shaped.
	UpdateChase(DeltaSeconds);

	if (bNightOver || bNotifiedDeath)
	{
		return;
	}

	// A non-positive rate makes `DeltaSeconds / RealSecondsPerGameHour` an
	// infinity or a NaN, and CurrentGameHour then compares `>= 6.0f` true on the
	// very first frame: a night that ends instantly and calls itself a win. One
	// EditAnywhere float is all it takes, so the divide is guarded rather than
	// trusted. Warned once, because this is a configuration mistake and 60
	// identical warnings a second would bury the log.
	if (RealSecondsPerGameHour <= 0.0f)
	{
		if (!bLoggedBadClockRate)
		{
			bLoggedBadClockRate = true;
			UE_LOG(LogGNLog, Warning, TEXT("[GNLog] night clock stalled: RealSecondsPerGameHour=%.3f is not positive — the night will not reach 6:00 until it is fixed (GameMode.cpp Tick)."),
				RealSecondsPerGameHour);
		}
		return;
	}

	// Advance the night clock: midnight (0h) to sunrise (6h).
	//
	// TIME based, not frame-count based, and that is the answer to "is the dawn
	// timer frame-rate dependent?": it is not. Every frame contributes its own
	// DeltaSeconds, so a 2.5 s hitch and forty 0.0625 s frames advance the night
	// by the same amount, and the six-hour night lasts
	// `6 * RealSecondsPerGameHour` seconds of WALL time whatever the frame rate.
	// At the shipped default of 80.0 that is 480 s — eight real minutes, which is
	// the GDD's own figure (GDD.md:93 «фаза 2 — реальные 8 минут до 6:00»),
	// adopted by the owner's P1-2 ruling on 2026-12-08
	// (owner_rulings_2026-12-08.md #3: "EIGHT — retune to 80 s/game-hour"). The
	// S22/S23 harness `measured_total` compares the wall clock against
	// `RealSecondsPerGameHour * 6`, which is now 480.
	CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;

	// The same DeltaSeconds into a seconds accumulator, so every terminal log
	// line can report a real elapsed figure that is independent of the rate —
	// the harness changes RealSecondsPerGameHour mid-night
	// (verify_loop.py:1518-1519), which would make anything derived from
	// CurrentGameHour disagree with the wall clock it claims to describe.
	NightElapsedSeconds += DeltaSeconds;

	// The objective line, once, after the intro cutscene has had its say
	// (UI_SPEC.md 5.2: "past the intro cutscene"). Guarded on the same
	// early-outs as everything below it, so a night that is already lost never
	// reveals an instruction the player cannot use.
	//
	// The delay is a MINIMUM and the cutscene is a veto. A delay alone put the
	// line on screen 61 frames before `CS_01_Gate` reported FINISHED, over the
	// cutscene's last shot (`_staging/w84_hud.log:1936` vs `:1942`) - the render
	// gate caught it, not an assertion, because "the line was shown" and "the
	// line was shown at the right moment" are different claims.
	if (HudWidget && !bObjectiveShown)
	{
		const bool bCutscenePlaying = IsCutscenePlaying();
		if (UGNHudWidget::ShouldRevealObjective(
				NightElapsedSeconds, ObjectiveRevealDelaySeconds, bCutscenePlaying))
		{
			bObjectiveShown = true;
			HudWidget->ShowObjective();
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] hud objective revealed elapsed_s=%.3f delay_s=%.2f cutscene=0"),
				NightElapsedSeconds, ObjectiveRevealDelaySeconds);
		}
		else if (bCutscenePlaying
			&& !bObjectiveDeferredLogged
			&& NightElapsedSeconds >= ObjectiveRevealDelaySeconds)
		{
			// Logged once. Without this line the deferral is invisible in the
			// receipt: the reveal line alone cannot distinguish "waited for the
			// cutscene" from "the delay was simply longer".
			bObjectiveDeferredLogged = true;
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] hud objective deferred reason=cutscene-playing elapsed_s=%.3f delay_s=%.2f"),
				NightElapsedSeconds, ObjectiveRevealDelaySeconds);
		}
	}

	CheckHourBoundary();

	// GDD §12 trigger check. Below CheckHourBoundary so it reads the clock this
	// frame advanced rather than last frame's, and above the dawn test so a beat
	// whose trigger sits near 6:00 gets its chance before the night resolves.
	CheckChaseTriggers();

	// Voice triggers (w14), a sibling of the chase check and under the same
	// ordering contract: they read NightElapsedSeconds after this frame's
	// advance, and they fire before the dawn test can end the night. Level cues
	// are cutscene-vetoed inside ShouldFireLevelCue; the two polled latches are
	// first-use and therefore fire the first time their condition is true.
	CheckLevelVoiceCues(NightLevelName);
	CheckStateVoiceTriggers(NightLevelName);

	// Proximity tier is a distance read, so it has to be sampled — a state
	// change alone is not enough, because he closes distance while staying in
	// one state. RefreshProximityTier only fires the event on an actual change.
	RefreshProximityTier();

	if (CurrentGameHour >= 6.0f)
	{
		// Exactly ONE RESULT, however the frames land. Two independent reasons,
		// and the second is the load-bearing one:
		//   * CurrentGameHour is monotone and only ever grows, so the first frame
		//     past 6.0 is the only frame that satisfies the test;
		//   * ResolveWin latches bNightOver, and Tick returns on bNightOver from
		//     the next frame on. Even a caller that reached ResolveWin by hand,
		//     or a hitch that lands three game-hours in one frame, cannot produce
		//     a second transition.
		//
		// ⛔ "WIN" WAS WRONG HERE UNTIL 2026-10-04, AND THAT IS THE POINT OF THE
		// LAST COMMENT. Reaching 6:00 no longer GUARANTEES a win: it guarantees a
		// result. ResolveWin now runs the dawn gate (EvaluateDawnGate, above it in
		// this file) and a night with no live player inside the world resolves as
		// a LOSS carrying trigger=dawn_gate_<reason>. The measured reason this was
		// written: a 360 s PIE night on L_ParkNight printed `state=Win
		// event=OnNightSurvived` with the player pawn at z = -427516, 4.3 km below
		// the world — a night this block used to report as survived no matter what.
		//
		// The latch argument above is UNCHANGED by that, and worth stating because
		// it is the reason the gate cannot re-fire per frame: whichever way the
		// gate resolves it ends up calling a resolver, and every resolver latches
		// bNightOver. So exactly one result is still exactly one result.
		ResolveWin(FName(TEXT("dawn_timer")));
	}
}

void AGrandpaNightGameMode::TickJumpscare(float DeltaSeconds)
{
	JumpscareElapsed += DeltaSeconds;

	if (JumpscareElapsed < JumpscareDuration)
	{
		return;
	}

	// A negative or zero duration would make this fire on the first frame, which
	// is legal but means the beat is not a beat. The UPROPERTY clamps at 0.05,
	// but a clamp is editor-side and a C++ caller can assign the member directly.
	const float Overshoot = JumpscareElapsed - JumpscareDuration;

	// The hand-off. "Definite" is the whole point: the beat is not a timer that
	// might be interrupted, it is a state transition with a destination, and the
	// destination is the death beat. Overshoot is carried so a hitch does not
	// silently add dead time to the night.
	CommitDeath(FName(TEXT("jumpscare_handoff")));

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat jumpscare complete duration=%.3fs overshoot=%.3fs handed_off_to=Death"),
		JumpscareDuration, Overshoot);
}

void AGrandpaNightGameMode::BeginJumpscare(FName Trigger)
{
	// --- Guard 1: a result is already latched. ---
	// This is the mutual-exclusion half, and it is the FIRST check on purpose.
	// Dying after the sun has come up must not overwrite a win, and the scare is
	// the only path that would try to.
	//
	// NOTE WHAT IS DELIBERATELY NOT CHECKED HERE: bNotifiedDeath. An earlier
	// draft did, and it was a guaranteed-false guard rather than a subtle one —
	// NotifyPlayerDied() sets bNotifiedDeath BEFORE calling this function, so
	// every legitimate call arrived already latched and the beat never started.
	// bNotifiedDeath is the re-entrancy latch for NotifyPlayerDied itself; the
	// beat's own idempotency is Guard 2, and between them a second entry is
	// refused on both the C++ path (the latch) and the Blueprint path (the state).
	if (bNightOver)
	{
		LogTerminalRefused(TEXT("BeginJumpscare"), TEXT("night_already_has_a_result"));
		return;
	}

	// --- Guard 2: a terminal state is already in progress. ---
	// Idempotency proper: entering the beat twice must be a no-op, not a
	// restart, or a caller that fires on a timer would hold the beat open
	// forever and the death would never land.
	if (TerminalState != EGNTerminalState::None)
	{
		LogTerminalRefused(TEXT("BeginJumpscare"), TEXT("terminal_state_already_set"));
		return;
	}

	// --- Guard 3: the world is going away. ---
	// HANDLED, not suppressed: the state latches and the line is written, so the
	// log still records that a death was committed during teardown, but the
	// presentation below is skipped because a camera fade and a queued audio
	// clip both need a live world. See the comment on IsWorldUnavailable().
	const bool bTeardown = IsWorldUnavailable();

	TerminalState = EGNTerminalState::Jumpscare;
	JumpscareElapsed = 0.0f;

	// A zero-length beat is legal but is not a beat, and it is the shape a
	// mis-set duration takes. Clamped to the property's own floor rather than
	// rejected, so a designer who types 0 still gets the scare.
	const float BeatSeconds = FMath::Max(JumpscareDuration, 0.05f);

	// Log BEFORE the presentation, for the same reason GNThreat::SetState plays
	// the voice cue before running the death path (GNThreat.cpp:242-243): a
	// presentation call that faults or blocks must not be able to swallow the
	// evidence that the beat started. The distance fields are the reachability
	// evidence — they are what distinguishes "he closed to AttackDistance" from
	// "he was placed there and never moved", which is the S13_THREAT_NAV
	// failure this harness is most likely to hit.
	{
		float DistanceToThreat = -1.0f;
		float AttackDistance = -1.0f;
		if (Threat && PlayerCharacter)
		{
			DistanceToThreat = FVector::Dist(Threat->GetActorLocation(), PlayerCharacter->GetActorLocation());
			AttackDistance = Threat->AttackDistance;
		}
		LogTerminal(EGNTerminalState::Jumpscare, *Trigger.ToString(), TEXT("Pending"));
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat jumpscare duration=%.3fs dist_to_threat=%.1fcm attack_distance=%.1fcm threat=%s player=%s teardown=%d"),
			BeatSeconds, DistanceToThreat, AttackDistance,
			Threat ? *Threat->GetName() : TEXT("None"),
			PlayerCharacter ? *PlayerCharacter->GetName() : TEXT("None"),
			bTeardown ? 1 : 0);
	}

	if (bTeardown)
	{
		// The beat still hands off, because the hand-off is bookkeeping and
		// bookkeeping works in a dying world. CommitDeath is reached from
		// TickJumpscare on the next frame, and if this world never ticks again
		// the night simply ends with the log saying exactly that.
		return;
	}

	// Order: clear the cutscene, then camera, then audio, then the Blueprint
	// hook. A cutscene has to be gone before the camera is touched, or the
	// director's RestoreViewTarget would immediately undo the snap below.
	ClearLiveCutscene();
	PlayJumpscareCameraAction();
	PlayJumpscareStinger();

	// C++ first, Blueprint second — the same ordering contract as
	// GNThreat::SetState, where PlayAnimForState runs at :444 and OnStateChanged
	// at :501.
	OnJumpscareStarted(BeatSeconds);
}

void AGrandpaNightGameMode::CommitDeath(FName Trigger)
{
	// The hand-off target. Legal from exactly two places: out of the scare beat,
	// which is the normal path, or straight from None when a caller has no beat
	// to run. Anything else is a double entry.
	if (TerminalState != EGNTerminalState::Jumpscare && TerminalState != EGNTerminalState::None)
	{
		LogTerminalRefused(TEXT("CommitDeath"), TEXT("death_already_committed_or_night_already_resolved"));
		return;
	}

	// A win already latched means the sun came up first. The scare is refused
	// earlier (BeginJumpscare guard 2) but a direct CommitDeath would arrive
	// here, so the check is repeated rather than assumed.
	if (bNightOver)
	{
		LogTerminalRefused(TEXT("CommitDeath"), TEXT("night_already_has_a_result"));
		return;
	}

	TerminalState = EGNTerminalState::Death;

	// The line for the DEATH BEAT. It deliberately does NOT carry the
	// "night failed" prose: that prose is the RESULT, it is emitted once by
	// ResolveLose below, and putting it on both lines would make a grep for
	// results count one death twice.
	LogTerminal(EGNTerminalState::Death, *Trigger.ToString(), TEXT("Caught"));

	// The fade out of the scare, per ui_spec_2026-09-27.md §3.5: red, then 1.2 s
	// to black, and the document is explicit that cutting instantly throws the
	// scare away and reads as a crash.
	if (!IsWorldUnavailable())
	{
		PlayDeathFadeToBlack();
	}

	// Presentation hook, C++-first. Fires once because the guard above refuses
	// every second entry.
	//
	// THE ORDERING HERE IS THE CONTRACT, and it is worth stating because Death
	// is a state that does not persist. A Blueprint implementing this event reads
	// GetTerminalState() == Death, and by the time anything runs after this
	// function returns, ResolveLose below has already overwritten it with Lose.
	// So: Death is what a death screen sees from inside its own hook, and the
	// log line above is where it stays readable afterwards. Being caught IS the
	// loss, and collapsing the two is why there is only ever one path to a
	// result — CommitDeath calls ResolveLose itself.
	OnDeathCommitted();

	// A death is a loss. Same function the pre-pass code called directly from
	// NotifyPlayerDied, so the night's result is recorded through one path only.
	ResolveLose(Trigger);
}

// ===========================================================================
// THE DAWN GATE — a win has to mean somebody was there to win it.
//
// ⛔ THE DEFECT THIS EXISTS TO FIX. Measured 2026-10-04. A full 360 s PIE night
// on L_ParkNight printed
//     night survived state=Win night_hours=6.000 elapsed_s=360.006
//         event=OnNightSurvived
// while the player pawn sat at z = -427516 — 4.3 km BELOW THE WORLD — and had
// been there for seconds. The win came off the CLOCK ALONE. Tick's
//     if (CurrentGameHour >= 6.0f) { ResolveWin(FName(TEXT("dawn_timer"))); }
// asked nothing whatsoever about the player, so an empty world, a pawn that
// fell out of the level, and a corpse all satisfied it and all three printed
// "you survived".
//
// The project's own record already knows this trap by name, and records that it
// has bitten before: AGENTS.md §4 ("`L_ParkNight` pawn") retires a 360 s
// OnNightSurvived receipt as VOID because the night behind it had no player in
// it at all. Two nights, the same false claim, a week apart. It was never
// unguarded by accident — it was unguarded because no line of code ever asked.
//
// So the gate lives at ResolveWin and not at the Tick call site, deliberately:
// the header's own contract (GrandpaNightGameMode.h:446-455) says the dawn timer
// is the ONLY legal source of a win, which means ResolveWin is the choke point
// every win must pass. Gating inside Tick would leave a C++ caller of
// ResolveWin able to buy a win with no survivor, and the whole defect is that
// this function trusted its caller.
//
// ORDERING IS PART OF THE CONTRACT. The gate sits BELOW the two existing
// guards, and that is why every refusal-ledger count already asserted in
// GNTerminalStateTests.cpp is unaffected: a second ResolveWin on a night that
// already has a result is still refused for `night_already_has_a_result`, and a
// win attempted over a death beat is still refused for
// `a_death_beat_is_in_progress`. The gate is only ever reached by a night that
// would otherwise have won.
// ===========================================================================

/**
 * The dawn gate's verdict on whether this night was actually survived.
 *
 * FILE-SCOPE AND NOT A MEMBER, and the reason is ownership rather than taste:
 * the gate needs no new public surface, because the only thing that must be
 * able to ask it is ResolveWin, which is already the single audited entry to a
 * win. Everything here reads through API that is already public and already
 * verified — GetPlayerCharacter(), AActor::GetWorld(),
 * AWorldSettings::KillZ, AGNCharacter::IsDead() — so this predicate adds no
 * seam for a Blueprint and no test-only door.
 *
 * The trigger strings ARE the contract. Each is `dawn_gate_<reason>`, which is
 * distinct from every other trigger the night writes (`dawn_timer`,
 * `threat_attack`, `jumpscare_handoff`, `level_objective`), so a harness — or a
 * person — can tell "lost because nobody was there" apart from "lost because he
 * caught you" without parsing prose, and a grep for `state=Win` can never be
 * satisfied by one of these.
 */
enum class EGNDawnGate : uint8
{
	/** A live player was present at dawn. The only verdict that may become a win. */
	Survived,

	/** No player pawn was ever latched. An empty world cannot survive anything. */
	NoPlayerPawn,

	/** No world, or no world settings, so no kill plane can be read at all. */
	NoWorldContext,

	/** The pawn is present and is dead — `bDead`, set by AGNCharacter::TriggerDeath. */
	PlayerIsDead,

	/** The pawn is below the kill plane. It has left the level. */
	PlayerBelowFloor,
};

static const TCHAR* GNDawnGateTrigger(EGNDawnGate Gate)
{
	switch (Gate)
	{
	case EGNDawnGate::Survived:         return TEXT("dawn_timer");
	case EGNDawnGate::NoPlayerPawn:     return TEXT("dawn_gate_no_player");
	case EGNDawnGate::NoWorldContext:   return TEXT("dawn_gate_no_world");
	case EGNDawnGate::PlayerIsDead:     return TEXT("dawn_gate_player_dead");
	case EGNDawnGate::PlayerBelowFloor: return TEXT("dawn_gate_player_below_floor");
	default:                            return TEXT("dawn_gate_unknown");
	}
}

/**
 * Was there a survivor at dawn?
 *
 * Three conditions, all three necessary, and the third is the one the measured
 * defect turns on.
 *
 *  1. A PLAYER PAWN IS LATCHED. `PlayerCharacter` is written exactly once, in
 *     BeginPlay (:235, via UGameplayStatics::GetPlayerCharacter(this, 0)), so a
 *     world that never produced a pawn leaves it null for the whole night. This
 *     condition is what makes "an empty world" unable to report a win, and it is
 *     the case the project has already been fooled by twice.
 *
 *  2. THAT PAWN IS ALIVE. `IsDead()` is GNCharacter.h:169, latched by
 *     TriggerDeath (:1701). The gate needs this independently of the clock's
 *     own `bNotifiedDeath` early-out (Tick :919): that early-out only fires when
 *     something actually CALLED NotifyPlayerDied, so a pawn killed by any path
 *     that does not notify would otherwise still be a win at dawn. Defence in
 *     depth against exactly the "silent path" shape that produced the defect.
 *
 *  3. THAT PAWN IS STILL IN THE WORLD. And the reasoning here is the part worth
 *     reading twice, because the obvious implementation is wrong.
 *
 *     ⛔ READING `KillZ` ALONE DOES NOT CATCH THE MEASURED CASE. The engine's
 *     default KillZ is roughly -1048575 cm and the engine's own hard removal is
 *     around -1050000 (both UNVERIFIED for this project's exact level value —
 *     there is no KillZ anywhere in Config/, so the authored WorldSettings
 *     carries whatever the engine gave it). The pawn in the 2026-10-04 receipt
 *     was at z = -427516, which is FOUR KILOMETRES above that plane. A bare
 *     `Player.Z < Settings->KillZ` would have returned FALSE, the gate would
 *     have passed, and the false win would have shipped unchanged — a predicate
 *     that reads as a fix and is not one.
 *
 *     So the plane is composed instead of read, and the composition is stated
 *     as a MAX: the gate honours a STRICTER authored kill plane when a level
 *     author sets one, and falls back to this project's own floor when the
 *     engine default is effectively infinite.
 *
 *     The fallback is -10000 cm, and it is defensible from the project's own
 *     authored data rather than from taste: every one of the four levels has
 *     its lowest authored geometry at z >= 0 (park floor z = 20, per AGENTS.md
 *     §2.4; factory, tower ground floor and home all at z = 0), and the
 *     recorded tower bake band tops out at z = 2210. So -10000 cm is 100 m below
 *     the lowest floor in the game and cannot clip a legitimate player standing
 *     on it, while sitting 417 km above the measured -427516.
 *
 *     ⛔ AND THE COST IS STATED RATHER THAN HIDDEN, in the same spirit as
 *     GNVerbDriver's `FloorMarginCm` note: a level that ever authors geometry
 *     below -10000 cm must raise this constant. Nothing currently does, and the
 *     alternative — trusting the engine default — is a gate that does not work.
 */
static EGNDawnGate EvaluateDawnGate(const AGrandpaNightGameMode& GameMode)
{
	const AGNCharacter* const Player = GameMode.GetPlayerCharacter();
	if (Player == nullptr)
	{
		return EGNDawnGate::NoPlayerPawn;
	}

	if (Player->IsDead())
	{
		return EGNDawnGate::PlayerIsDead;
	}

	const UWorld* const World = GameMode.GetWorld();
	if (World == nullptr)
	{
		return EGNDawnGate::NoWorldContext;
	}

	const AWorldSettings* const WorldSettings = World->GetWorldSettings();
	if (WorldSettings == nullptr)
	{
		return EGNDawnGate::NoWorldContext;
	}

	// See condition 3. See also `SetPlayerCharacter` in Tests/GNTestAccessors.h:99
	// for why a headless world has to latch its own pawn.
	static constexpr float GNDawnGateFallbackFloorZ = -10000.0f;
	const float KillPlaneZ = FMath::Max(WorldSettings->KillZ, GNDawnGateFallbackFloorZ);

	// Narrowing cast because `FVector::Z` is a `double` in UE5 and this is a
	// `float` comparison — the same narrowing GNVerbDriver.cpp:1246 does on its
	// own floor datum, and for the same reason.
	const FVector PlayerLocation = Player->GetActorLocation();
	if (static_cast<float>(PlayerLocation.Z) < KillPlaneZ)
	{
		return EGNDawnGate::PlayerBelowFloor;
	}

	return EGNDawnGate::Survived;
}

void AGrandpaNightGameMode::ResolveWin(FName Trigger)
{
	// THE win/lose latch. Both resolvers test it and neither ever clears it, so
	// the pair is mutually exclusive by construction rather than by
	// convention, and both are idempotent: the second call is a no-op.
	if (bNightOver)
	{
		LogTerminalRefused(TEXT("ResolveWin"), TEXT("night_already_has_a_result"));
		return;
	}

	// A death beat in progress is a loss in progress. Refusing here is what
	// stops a night that reached 6:00 in the same frame the player died from
	// reporting a win.
	if (TerminalState == EGNTerminalState::Jumpscare || TerminalState == EGNTerminalState::Death)
	{
		LogTerminalRefused(TEXT("ResolveWin"), TEXT("a_death_beat_is_in_progress"));
		return;
	}

	// ---- THE DAWN GATE --------------------------------------------------------
	//
	// A night is won by a survivor. If there was no survivor, there was no win,
	// and the night's honest result is a loss.
	//
	// WHY A LOSS AND NOT A REFUSAL-AND-HOLD. The alternative — decline to resolve
	// and leave the night open — is not available, and the reason is mechanical
	// rather than editorial. Tick's clock is monotone and CurrentGameHour is
	// already >= 6.0f on this frame, so a night that declined here would
	// re-evaluate the gate EVERY FRAME for as long as the world lives, which is
	// ~3600 identical log lines per second at 60 fps. And if it declined
	// SILENTLY instead, the player would sit in front of a frozen 6:00 screen
	// with no result and no way out. A loss is the only outcome that ends the
	// night, matches GDD.md §2 (death is the loss; the result prose is silence
	// and rain on black), and cannot be mistaken for a win by any consumer.
	//
	// It is routed through ResolveLose rather than through a private shortcut so
	// that there remains exactly ONE path to a recorded result. ResolveLose is
	// the audited sibling of this function: it takes the same `bNightOver` latch
	// (so the night cannot end twice), writes the one `state=Lose` line, and
	// broadcasts OnNightFailed. Nothing here calls FinishNight directly, which
	// is the same rule gameplay_park_2026-09-30.md §4 P1 states for the
	// bClockAwardsWin patch.
	//
	// TWO LINES, ON PURPOSE, AND THEY DO NOT COLLIDE. LogTerminalRefused first
	// so the CAUSE is on its own greppable line before the result is recorded,
	// then the loss. LogTerminalRefused's own contract is that it prints neither
	// "night survived" nor "night failed", and neither `trigger=` nor `outcome=`
	// nor `event=` — so the cause line cannot be counted as a result by the
	// verify_loop.py greps, and the result line cannot be read as carrying the
	// cause. The single `state=Lose` the night writes carries
	// `trigger=dawn_gate_<reason>`, which is where the reason becomes part of
	// the night's permanent record.
	//
	// ONE PROSE INACCURACY, NAMED RATHER THAN PAPERED OVER: ResolveLose writes
	// `outcome=Caught`, and a pawn at z = -427516 was not caught. That string is
	// the coarse night-RESULT class and the trigger beside it is the CAUSE, and
	// changing the prose would mean a second result token that
	// verify_loop.py:1506 does not know about. So the coarse word stays and the
	// precise one lives in the trigger.
	const EGNDawnGate Gate = EvaluateDawnGate(*this);
	if (Gate != EGNDawnGate::Survived)
	{
		LogTerminalRefused(TEXT("ResolveWin"), GNDawnGateTrigger(Gate));
		ResolveLose(FName(GNDawnGateTrigger(Gate)));
		return;
	}

	// The result. Logged before the broadcast, so the evidence survives a
	// Blueprint that faults inside its own event handler.
	LogTerminal(EGNTerminalState::Win, *Trigger.ToString(), TEXT("Survived"));

	// The terminal state is set before FinishNight, so anything FinishNight
	// triggers — including a Blueprint event it fires — already reads Win and
	// not None. A win screen that asks "what happened?" during OnNightSurvived
	// gets the right answer.
	TerminalState = EGNTerminalState::Win;
	FinishNight(true);

	// After FinishNight, so the win stinger cannot be cut short by whatever the
	// Blueprint OnNightSurvived handler does to the world.
	PlayWinBeat();
}

void AGrandpaNightGameMode::ResolveLose(FName Trigger)
{
	// The same single latch as ResolveWin. Idempotent and mutually exclusive by
	// the same construction.
	if (bNightOver)
	{
		LogTerminalRefused(TEXT("ResolveLose"), TEXT("night_already_has_a_result"));
		return;
	}

	// THE result line. This is one of the two the harness greps for: the prose
	// "night failed" (lower-case, space-separated) and the exact event name
	// "OnNightFailed". Both are required because
	// verify_loop.py:1506 tests `"OnNightFailed" in l` OR
	// `"night failed" in l.lower()`, and the second of those is a raw substring
	// test on the lower-cased line, not the whitespace-insensitive LogCursor.has().
	LogTerminal(EGNTerminalState::Lose, *Trigger.ToString(), TEXT("Caught"));

	TerminalState = EGNTerminalState::Lose;
	FinishNight(false);
}

void AGrandpaNightGameMode::CheckHourBoundary()
{
	const int32 Hour = FMath::FloorToInt(CurrentGameHour);
	if (Hour > LastAnnouncedHour)
	{
		LastAnnouncedHour = Hour;
		OnGameHourPassed(Hour);
		// AFTER the Blueprint event, and for the same ordering contract the rest
		// of this file uses (C++ first, Blueprint second — see the jumpscare beat
		// at :752-754). A Blueprint that plays its own hour cue therefore has
		// this one underneath it rather than racing it.
		PlayNightClockBeat(Hour);
	}
}

float AGrandpaNightGameMode::GetNightProgress() const
{
	return FMath::Clamp(CurrentGameHour / 6.0f, 0.0f, 1.0f);
}

EGNNightOutcome AGrandpaNightGameMode::GetNightOutcome() const
{
	// Derived, not stored, and deliberately so: Win and Lose are the two states
	// ResolveWin and ResolveLose latch, neither is ever replaced (both resolvers
	// refuse once bNightOver is set), and Death is always immediately followed by
	// Lose. A second stored variable could disagree with the state; this cannot.
	//
	// Note what this is NOT derived from: bNightOver alone would be true for both
	// outcomes, and the player's IsDead() is not consulted either, because a
	// player can be dead in a night whose clock had already passed 6:00 — the
	// result is whichever resolver latched first, and this says so.
	switch (TerminalState)
	{
	case EGNTerminalState::Win:
		return EGNNightOutcome::Survived;
	case EGNTerminalState::Lose:
		return EGNNightOutcome::Caught;
	case EGNTerminalState::None:
	case EGNTerminalState::Jumpscare:
	case EGNTerminalState::Death:
	default:
		return EGNNightOutcome::None;
	}
}

// ===========================================================================
// GDD §12 — ПОГОНИ. The whole chase state machine.
//
// BEFORE THIS PASS NONE OF THIS EXISTED. The module had no trigger, no
// duration, no threat-state mapping and no failure test for either of the two
// beats GDD.md:168-169 names. What it had instead was AGNCharacter's private
// bChaseActive, defaulting to false, whose only writer was a BlueprintCallable
// setter with no C++ caller and no reference in Content/. The consequence was
// not a missing wire but a missing feature: with the gate shut, sprint never
// engaged, the emitted footstep loudness topped out at walk 0.55, and 0.55 is
// below AGNThreat::ChargeHearingThreshold 0.75 (GNThreat.h:67) — so Charge
// itself was unreachable from footsteps and the whole chase vocabulary was
// dead code wearing a working feature's name.
//
// Ownership is argued at length in the header. The short form: the GameMode
// owns the gate because the gate's value is a level-design fact and this class
// is the only object holding the clock, the threat and the player; the
// character owns stamina because stamina is the body and its Tick already
// integrates it and writes MaxWalkSpeed. One writer, and it is not a Blueprint.
// ===========================================================================

const TCHAR* AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat Beat)
{
	// Hand-rolled for the same reason GNThreat.cpp:26 hand-rolled
	// GNThreatStateName: UEnum::GetValueAsString resolves StaticEnum<T>(), which
	// does not link in this module, and a table also pins one stable string per
	// beat for the PIE greps.
	switch (Beat)
	{
	case EGNChaseBeat::YardSprint: return TEXT("CHASE_1_YardSprint");
	case EGNChaseBeat::TowerClimb: return TEXT("CHASE_2_TowerClimb");
	case EGNChaseBeat::None:
	default:                        return TEXT("None");
	}
}

static const TCHAR* GNChaseOutcomeName(EGNChaseOutcome Outcome)
{
	// File-static, NOT a member: the class already declares a static member named
	// GNTerminalStateName, and a file-static of a colliding name is shadowed at
	// every call site inside a member function. Different name, no collision —
	// but the reasoning is recorded because it is the trap the sibling function
	// documents at the top of this file.
	switch (Outcome)
	{
	case EGNChaseOutcome::Escape:     return TEXT("Escape");
	case EGNChaseOutcome::LosesHim:   return TEXT("LosesHim");
	case EGNChaseOutcome::Timeout:    return TEXT("Timeout");
	case EGNChaseOutcome::Captured:   return TEXT("Captured");
	case EGNChaseOutcome::NightEnded: return TEXT("NightEnded");
	case EGNChaseOutcome::None:
	default:                          return TEXT("None");
	}
}

/**
 * EGNThreatState as a stable string, for the chase log lines.
 *
 * AGNThreat cannot be asked for this: GNThreat.cpp:26-37 hand-rolls
 * GNThreatStateName as a FILE-static, so there is no exported symbol to call, and
 * re-deriving the enum by hand here would be a second table that can drift.
 *
 * One table, TWO callers on the start line: the threat's ACTUAL state and the
 * rule's EXPECTED state. They must be named by the same vocabulary or the two
 * fields cannot be compared at all.
 */
static const TCHAR* GNThreatStateLabel(EGNThreatState State)
{
	// The full five-state table, shared by both halves of the start line: the
	// threat's ACTUAL state and the rule's EXPECTED state must be named by the
	// same vocabulary or the two fields cannot be compared by eye.
	//
	// ⛔ THE EXPECTED SIDE USED TO BE A TERNARY: `Charge ? "Charge" : "Stalk"`.
	// A row authored as Wander, Attack or Retreat was logged as Stalk — the
	// line said "the beat expected Stalk" about a rule that does not say that
	// (RV04-08). The rule table is EditAnywhere, so all five are reachable.
	switch (State)
	{
	case EGNThreatState::Wander:  return TEXT("Wander");
	case EGNThreatState::Stalk:   return TEXT("Stalk");
	case EGNThreatState::Charge:  return TEXT("Charge");
	case EGNThreatState::Attack:  return TEXT("Attack");
	case EGNThreatState::Retreat: return TEXT("Retreat");
	default:                      return TEXT("Unknown");
	}
}

static const TCHAR* GNChaseThreatStateName(const AGNThreat* InThreat)
{
	// Returns None for a null threat, so a beat that opened before SpawnThreat
	// adopted anybody still logs a complete line.
	if (InThreat == nullptr)
	{
		return TEXT("None");
	}

	return GNThreatStateLabel(InThreat->GetThreatState());
}

const FGNChaseBeatRule* AGrandpaNightGameMode::FindChaseBeatRule(EGNChaseBeat Beat) const
{
	// EGNChaseBeat is None=0, YardSprint=1, TowerClimb=2. `None` is a SENTINEL
	// - it means "no beat is open" and must never index a rule row - so the row
	// index is the ordinal MINUS the sentinel.
	//
	// This used to be `static_cast<int32>(Beat)`, with a comment claiming the
	// ordinal was "a coincidence ... NOT relied on". It WAS relied on, and the
	// coincidence failed for exactly the reason it was called a coincidence: the
	// sentinel occupies index 0. The first live PIE session on this project
	// (2026-09-28) showed the consequence in the log:
	//
	//   chase start beat=None   trigger=clock-1.00h   <- CHASE_1's trigger, rule null, skipped
	//   chase start beat=CHASE_1_YardSprint trigger=clock-3.00h
	//                    expectedState=Stalk ...     <- carrying CHASE_2's row
	//
	// i.e. YardSprint read the Tower row and TowerClimb returned nullptr, so
	// CHASE_1 could never open and CHASE_2 could never open at all.
	//
	// Subtracting the sentinel keeps the "a level that reorders or trims the
	// table gets nullptr for beats it no longer has" behaviour the comment
	// above wanted: out-of-range still returns nullptr rather than a shifted row.
	const int32 Index = static_cast<int32>(Beat) - 1;
	if (Beat == EGNChaseBeat::None || Index < 0)
	{
		return nullptr;
	}
	return ChaseBeatRules.IsValidIndex(Index) ? &ChaseBeatRules[Index] : nullptr;
}

float AGrandpaNightGameMode::GetChaseContactDistance() const
{
	if (!Threat || !PlayerCharacter)
	{
		return 0.0f;
	}
	return FVector::Dist(Threat->GetActorLocation(), PlayerCharacter->GetActorLocation());
}

float AGrandpaNightGameMode::GetChaseProgress() const
{
	const FGNChaseBeatRule* Rule = FindChaseBeatRule(ActiveChaseBeat);
	if (Rule == nullptr || Rule->DurationSeconds <= 0.0f)
	{
		return 0.0f;
	}
	return FMath::Clamp(ChaseElapsedSeconds / Rule->DurationSeconds, 0.0f, 1.0f);
}

void AGrandpaNightGameMode::CheckChaseTriggers()
{
	// The fired-record is sized HERE rather than in the constructor or BeginPlay,
	// and that is not laziness. ChaseBeatRules is EditAnywhere and Blueprint-
	// readable, so a level is free to trim it, extend it, or reorder it — at
	// load, or from a console mid-night. Re-syncing on a size mismatch means the
	// record can never be indexed out of range and can never silently address the
	// wrong row, and a table that grew gets fresh unfired rows rather than
	// inheriting the previous table's bookkeeping.
	//
	// The cost is one integer compare per frame, which is not a cost.
	if (ChaseBeatsFired.Num() != ChaseBeatRules.Num())
	{
		ChaseBeatsFired.SetNumZeroed(ChaseBeatRules.Num());
	}

	// Two comparisons per frame against a clock that only grows. Each row of
	// ChaseBeatRules whose TriggerGameHour the night has reached, and which has
	// not fired, opens that beat.
	//
	// ⛔ ADDING A THIRD BEAT IS NOT A DATA EDIT. This block used to claim it was,
	// and the guard below refuses exactly that: row N maps to enum value N+1,
	// and a value outside [YardSprint, TowerClimb] is logged as
	// `reason=no-enumerator` and marked fired (RV04-10). A third row needs
	//   1. a third enumerator in EGNChaseBeat (header),
	//   2. a case in GNChaseBeatName and in PlayChaseMusicBeat's cue mapping,
	//   3. the constructor's row for it.
	// What IS a pure data edit is retuning an existing row — duration, stamina,
	// trigger hour, gates — and retiring one is a negative trigger hour
	// (handled on its own branch below).
	for (int32 Index = 0; Index < ChaseBeatRules.Num(); ++Index)
	{
		if (ChaseBeatsFired[Index])
		{
			continue;
		}

		// ROW index -> ENUM value. ChaseBeatRules is a plain array indexed from
		// 0, but EGNChaseBeat is None=0, YardSprint=1, TowerClimb=2 - the None
		// sentinel occupies index 0 and must never name a real beat. So row N maps
		// to enum value N+1, and FindChaseBeatRule indexes back with `ordinal - 1`
		// for the same reason.
		//
		// The previous code cast the row index straight to the enum AND compared
		// the guard against `None`, which is never true for a non-negative index,
		// so the guard could not reject anything. Row 0 became `None` and was
		// REFUSED for a null rule row; row 1 became `YardSprint` and looked up
		// index 0, carrying CHASE_1's rule under CHASE_2's trigger hour. The first
		// real PIE session (2026-09-28) logged precisely that:
		//   chase start REFUSED beat=None reason=no-rule-row (ChaseBeatRules has 2 rows)
		//   chase start beat=CHASE_1_YardSprint trigger=clock-3.00h
		// i.e. CHASE_1 could never open and CHASE_2 could never open at all.
		const int32 BeatValue = Index + 1;
		if (BeatValue < static_cast<int32>(EGNChaseBeat::YardSprint) || BeatValue > static_cast<int32>(EGNChaseBeat::TowerClimb))
		{
			ChaseBeatsFired[Index] = true;
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] chase trigger REFUSED row=%d reason=no-enumerator (rows map to enum %d..%d because EGNChaseBeat::None occupies 0). Add the enumerator to the header."),
				Index,
				static_cast<int32>(EGNChaseBeat::YardSprint),
				static_cast<int32>(EGNChaseBeat::TowerClimb));
			continue;
		}

		const FGNChaseBeatRule& Rule = ChaseBeatRules[Index];
		if (Rule.TriggerGameHour < 0.0f)
		{
			// Explicitly retired by the level. Marked fired so it is not
			// re-examined 60 times a second for the rest of the night.
			ChaseBeatsFired[Index] = true;
			continue;
		}

		if (CurrentGameHour >= Rule.TriggerGameHour)
		{
			// ⛔ A REFUSED START MUST NOT CONSUME THE ROW (RV04-04). The old code
			// set ChaseBeatsFired[Index] = true BEFORE calling StartChaseBeat,
			// which can refuse (already-active, or a table that lost its rule
			// row) — so a beat that arrived while another was open was lost for
			// the rest of the night, and the refusal warning read like a
			// deferral. Now the row is deferred by simply leaving its bit clear:
			// a dependent beat opens on the first frame after the active one
			// closes, and no log flood is produced while it waits.
			//
			// The already-active case is checked here rather than inside
			// StartChaseBeat so the wait is silent; StartChaseBeat keeps its own
			// refusal for direct callers (tests, Blueprints) where replacing a
			// live beat would be wrong.
			if (IsChaseActive())
			{
				continue;
			}

			if (StartChaseBeat(static_cast<EGNChaseBeat>(BeatValue)))
			{
				ChaseBeatsFired[Index] = true;
			}
		}
	}
}

bool AGrandpaNightGameMode::StartChaseBeat(EGNChaseBeat Beat)
{
	const FGNChaseBeatRule* Rule = FindChaseBeatRule(Beat);
	if (Rule == nullptr)
	{
		// A level that trimmed the table down and left a trigger pointing at a
		// row that no longer exists. Logged, not fatal: the night still runs.
		// false is the caller's signal that "not started" is a fact and not a
		// successful start, so a trigger row is not marked fired on this path.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] chase start REFUSED beat=%s reason=no-rule-row (ChaseBeatRules has %d rows)"),
			GNChaseBeatName(Beat), ChaseBeatRules.Num());
		return false;
	}

	// One beat at a time. A second trigger while a beat is open (a level
	// shortening the night so both handoffs land inside one run, say) refuses
	// rather than replacing: swapping the gate out from under a player who is
	// mid-sprint is the sort of thing that looks like a bug because it is one.
	if (IsChaseActive())
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] chase start REFUSED beat=%s reason=already-active activeBeat=%s"),
			GNChaseBeatName(Beat), GNChaseBeatName(ActiveChaseBeat));
		return false;
	}

	ActiveChaseBeat = Beat;
	ChaseElapsedSeconds = 0.0f;
	ChaseOutOfContactSeconds = 0.0f;
	// A beat starts with no contact established. See the member's comment: the
	// out-of-contact clock may not run until the gap has been inside the lose
	// distance once, so a beat cannot open already "lost".
	bChaseContactEstablished = false;
	// The origin is the PLAYER at the moment the beat opens, not the threat and
	// not the beat's author. Every escape gate is measured from here, so this is
	// the only definition of "the gates" that does not need a level to hand one
	// over — and it is the one that scales if a designer moves the trigger.
	// AGameModeBase declares HIDE_ACTOR_TRANSFORM_FUNCTIONS(), so there is no
	// GameMode location to ask for. With no pawn yet the only honest origin is
	// the world origin, and a chase that opens before a pawn exists has no
	// player-relative gate to measure against anyway.
	ChaseOrigin = PlayerCharacter ? PlayerCharacter->GetActorLocation() : FVector::ZeroVector;

	if (PlayerCharacter)
	{
		// The profile goes on BEFORE the refill, so a player who entered CHASE_2
		// with 2 s left in a 6 s pool is rescaled into the 8 s pool by fraction
		// (SetSprintStaminaProfile scales, it does not top up) and then refilled
		// — starting a beat at full is correct, and starting it at a third of a
		// pool nobody can navigate a tower with is not.
		PlayerCharacter->SetSprintStaminaProfile(Rule->StaminaPoolSeconds, Rule->StaminaRecoverySeconds);
		PlayerCharacter->RefillSprintStamina();

		// THE ONE WRITER. AGNCharacter::SetChaseGateOpen is not a UFUNCTION and
		// is called from this function and EndChaseBeat and nowhere else, which
		// is what makes "is sprint reachable?" a question with an answer.
		PlayerCharacter->SetChaseGateOpen(true);
	}

	// Both positions on the start line, plus what the threat is ACTUALLY doing
	// beside what the beat expects. A PIE reader gets trigger, geometry and
	// expected-vs-actual from one grep, and a mismatch is visible rather than
	// inferred.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] chase start beat=%s trigger=clock-%.2fh elapsed=%.1fs player=(%.0f,%.0f,%.0f) threat=(%.0f,%.0f,%.0f) contact=%.0fcm threatState=%s expectedState=%s pool=%.1fs recovery=%.1fs escape=%.0fcm/%.0fcm lose=%.0fcm/%.1fs gate=1"),
		GNChaseBeatName(Beat),
		Rule->TriggerGameHour,
		NightElapsedSeconds,
		ChaseOrigin.X, ChaseOrigin.Y, ChaseOrigin.Z,
		Threat ? Threat->GetActorLocation().X : 0.0,
		Threat ? Threat->GetActorLocation().Y : 0.0,
		Threat ? Threat->GetActorLocation().Z : 0.0,
		GetChaseContactDistance(),
		GNChaseThreatStateName(Threat),
		GNThreatStateLabel(Rule->ExpectedThreatState),
		Rule->StaminaPoolSeconds,
		Rule->StaminaRecoverySeconds,
		Rule->EscapeRadiusCm,
		Rule->EscapeHeightCm,
		Rule->LoseDistanceCm,
		Rule->LoseGraceSeconds);

	// THE BEAT MAKES ITSELF HEARD. The header's comment on bChaseEmitsLure is
	// the why; in one line: the antagonist only ever moves on what he hears,
	// so a beat that never reports a noise is music and a stamina refill.
	//
	// Reported at the PLAYER's position through AGNCharacter::ReportChaseLureNoise,
	// which forwards to the real UAISense_Hearing event and is the same seam the
	// footstep ladder uses - so the loudness thresholds, the Stalk/Charge gate
	// and the stimulus lifetime are all the ones already in the product, and
	// nothing here writes the threat's state.
	//
	// Nobody to hear it, no lure: with no threat - or one whose range is unset -
	// there is no loudness that means anything, and inventing a `4000` fallback
	// here would be a SECOND owner of a value GNThreat.h:98 already defines.
	// A beat that failed to adopt a threat is NoThreatIsNotContact's subject.
	if (bChaseEmitsLure && PlayerCharacter && Threat && Threat->HearingRange > 0.0f)
	{
		const FVector LureLocation = PlayerCharacter->GetActorLocation();

		// Reach is the authored quantity and loudness is derived from it, not
		// the other way round. The first version authored the loudness and the
		// packaged run opened CHASE_1 at contact=6676cm against a 6 600 cm
		// reach - 76 cm short, so the beat was silent in practice while looking
		// correct in the table. HearingRange stays owned by the threat: the
		// engine's own test is linear (`HearingRange * Loudness`,
		// AISense_Hearing.cpp:147, restated at GNThreat.h:81-86), so dividing by
		// it here is the only place that relation is written outside GNThreat.
		const float HearingRangeCm = Threat->HearingRange;
		const float LureLoudness = ChaseLureReachCm / HearingRangeCm;

		++ChaseLureCount;
		PlayerCharacter->ReportChaseLureNoise(LureLoudness);

		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] chase lure beat=%s loudness=%.2f reach=%.0fcm hearing_range=%.0fcm at=(%.0f,%.0f,%.0f) count=%d"),
			GNChaseBeatName(Beat),
			LureLoudness,
			// The authored reach, printed as authored. Multiplying the derived
			// loudness back out here would round-trip to this same number and
			// could therefore never disagree with it - a log field that cannot
			// fail is not evidence.
			ChaseLureReachCm,
			HearingRangeCm,
			LureLocation.X, LureLocation.Y, LureLocation.Z,
			ChaseLureCount);
	}

	OnChaseBeatStarted(Beat);

	// After the event, for the same ordering contract as the hour boundary: C++
	// first, Blueprint second, so a Blueprint that plays its own cue layers over
	// this one instead of racing it.
	PlayChaseMusicBeat(Beat);

	// Only a beat that reached this point opened; every refusal above returns
	// false, and the trigger loop uses that to decide whether the row is spent.
	return true;
}

void AGrandpaNightGameMode::EndChaseBeat(EGNChaseOutcome Outcome)
{
	if (!IsChaseActive())
	{
		return;
	}

	const EGNChaseBeat Finished = ActiveChaseBeat;
	const FGNChaseBeatRule* Rule = FindChaseBeatRule(Finished);

	ActiveChaseBeat = EGNChaseBeat::None;
	LastChaseBeat = Finished;
	LastChaseOutcome = Outcome;

	if (PlayerCharacter)
	{
		PlayerCharacter->SetChaseGateOpen(false);
	}

	// The other half of the evidence pair with `chase start`: same two positions,
	// the elapsed figure, the outcome, and the threat's state at the end. A chase
	// you cannot grep for is not evidence, and an outcome you cannot attribute to
	// a geometry is not a verdict.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] chase end beat=%s outcome=%s elapsed=%.2fs of %.1fs player=(%.0f,%.0f,%.0f) threat=(%.0f,%.0f,%.0f) contact=%.0fcm threatState=%s outOfContact=%.2fs stamina=%.2f/%.2f gate=0"),
		GNChaseBeatName(Finished),
		GNChaseOutcomeName(Outcome),
		ChaseElapsedSeconds,
		Rule ? Rule->DurationSeconds : 0.0f,
		PlayerCharacter ? PlayerCharacter->GetActorLocation().X : 0.0,
		PlayerCharacter ? PlayerCharacter->GetActorLocation().Y : 0.0,
		PlayerCharacter ? PlayerCharacter->GetActorLocation().Z : 0.0,
		Threat ? Threat->GetActorLocation().X : 0.0,
		Threat ? Threat->GetActorLocation().Y : 0.0,
		Threat ? Threat->GetActorLocation().Z : 0.0,
		GetChaseContactDistance(),
		GNChaseThreatStateName(Threat),
		ChaseOutOfContactSeconds,
		PlayerCharacter ? PlayerCharacter->GetSprintStaminaSeconds() : 0.0,
		PlayerCharacter ? PlayerCharacter->GetSprintStaminaPoolSeconds() : 0.0);

	// The other stairwell: the next beat must not inherit this one's bookkeeping.
	ChaseOutOfContactSeconds = 0.0f;

	OnChaseBeatResolved(Finished, Outcome);

	// The chase's own audio tail, after the event for the same reason the start
	// beat is after its event.
	PlayChaseResolveBeat(Outcome);
}

void AGrandpaNightGameMode::UpdateChase(float DeltaSeconds)
{
	if (!IsChaseActive())
	{
		return;
	}

	const FGNChaseBeatRule* Rule = FindChaseBeatRule(ActiveChaseBeat);
	if (Rule == nullptr)
	{
		// The table was edited down mid-night from a console. Close the beat
		// rather than leave the gate open with no rule to close it.
		EndChaseBeat(EGNChaseOutcome::Timeout);
		return;
	}

	ChaseElapsedSeconds += DeltaSeconds;

	// --- Capture, by polling the player's own latch ---
	//
	// Not a call into NotifyPlayerDied, deliberately: that function is the
	// terminal-state owner's and this pass does not get to decide its shape.
	// IsDead() is already public BlueprintPure on AGNCharacter and
	// GNThreat::TransitionCheck reads it the same way (GNThreat.cpp:880), so
	// this resolves correctly whatever the death path looks like internally.
	if (!PlayerCharacter || PlayerCharacter->IsDead())
	{
		EndChaseBeat(EGNChaseOutcome::Captured);
		return;
	}

	const FVector PlayerLoc = PlayerCharacter->GetActorLocation();

	// --- Success ---
	//
	// Two shapes, told apart by the rule rather than by a second enum. A
	// non-zero EscapeHeightCm is a vertical gate and the horizontal term is
	// ignored outright: on a tower, standing several decks up but still under
	// the ladder you came up is not an escape, and a radial test would call it
	// one. What "several" is worth is set per row, above: CHASE_2's row is
	// measured against the measured height of the tower that exists, not
	// against a round number.
	if (Rule->EscapeHeightCm > 0.0f)
	{
		if ((PlayerLoc.Z - ChaseOrigin.Z) >= Rule->EscapeHeightCm)
		{
			EndChaseBeat(EGNChaseOutcome::Escape);
			return;
		}
	}
	else if (Rule->EscapeRadiusCm > 0.0f
		&& FVector::Dist2D(PlayerLoc, ChaseOrigin) >= Rule->EscapeRadiusCm)
	{
		EndChaseBeat(EGNChaseOutcome::Escape);
		return;
	}

	// --- Failure: he lost you (GDD.md:170) ---
	//
	// Player-to-threat, and the direction matters. The GDD says the chase FAILS
	// if GRANDPA loses YOU, so a wide gap is the loss, not the win. That inverts
	// the obvious reading and it is what makes the beat a decision rather than a
	// footrace: sprint for the gates to escape, but not so far that you break
	// contact. The grace period is what stops a single corner from ending it.
	//
	// A missing threat does not count as out of contact, AND it does not count
	// as contact either. If he failed to adopt or spawn, "he is far away" is a
	// bug in SpawnThreat, and resolving the beat as LosesHim would report a
	// gameplay outcome for a setup failure - while latching contact off a null
	// pointer would leave the beat claiming a contact that never happened.
	const bool bHasThreat = Threat != nullptr;
	if (bHasThreat && GetChaseContactDistance() > Rule->LoseDistanceCm)
	{
		// ...but only once the gap has been INSIDE the lose distance at least
		// once. A beat that opens at 6 676 cm against lose=4500cm/3.0s used to
		// resolve LosesHim at exactly 3.00 s with the gap still at 6 279 cm
		// (_staging/w93_lure_run1.log:2048 then :2060): a success outcome
		// awarded for standing still, on a beat nobody was ever in. The grace
		// period only means something if there was contact to break.
		if (bChaseContactEstablished)
		{
			ChaseOutOfContactSeconds += DeltaSeconds;
			if (ChaseOutOfContactSeconds >= Rule->LoseGraceSeconds)
			{
				EndChaseBeat(EGNChaseOutcome::LosesHim);
				return;
			}
		}
	}
	else if (bHasThreat)
	{
		bChaseContactEstablished = true;
		ChaseOutOfContactSeconds = 0.0f;
	}
	else
	{
		ChaseOutOfContactSeconds = 0.0f;
	}

	// --- Timeout ---
	//
	// Last, and only after the other three, so a beat that both reaches the
	// gates and expires on the same frame resolves as the escape it was.
	if (ChaseElapsedSeconds >= Rule->DurationSeconds)
	{
		EndChaseBeat(EGNChaseOutcome::Timeout);
	}
}

float AGrandpaNightGameMode::GetJumpscareRemaining() const
{
	if (TerminalState != EGNTerminalState::Jumpscare)
	{
		return 0.0f;
	}
	return FMath::Max(JumpscareDuration - JumpscareElapsed, 0.0f);
}

void AGrandpaNightGameMode::NotifyFlashlightToggled(bool bOn, FVector PlayerLocation, FVector PlayerForward)
{
	if (Threat)
	{
		Threat->OnPlayerFlashlight(bOn, PlayerLocation, PlayerForward);
	}

	// The Ignat04 latch (w14): the FIRST time the torch comes ON in a night.
	// Off is not a trigger — ForceFlashlightOff reaches this same entry point
	// on every refused re-light — and the latch is set before the dispatch so
	// a frame that fired cannot be re-entered by the character's own toggle
	// handler in the same frame. The line is Ignat warning himself never to
	// point the beam in Grandpa's face; first use is when that warning is
	// still news.
	//
	// NOT cutscene-vetoed: §3.2 of the design defines no veto for the verb
	// latches, and a torch toggle is a player action that only happens when
	// the player has input. During the intro's first second input is locked;
	// a toggle later in the ~9 s cutscene would replace its active line — a
	// risk that is recorded in the w14 receipt rather than silently vetoed
	// against the design.
	if (bOn && !bFlashlightIntroFired)
	{
		bFlashlightIntroFired = true;
		FireVoiceTrigger(FlashlightCueBeat);
	}
}

void AGrandpaNightGameMode::NotifyPlayerDied()
{
	// Re-entrancy latch, set BEFORE anything else so a re-entrant call from
	// inside the beat cannot get past it. Two callers reach this in the same
	// frame in the ordinary case: AGNCharacter::TriggerDeath (GNCharacter.cpp:601)
	// and GNThreat::SetState(Attack)'s own fallback for the no-pawn case
	// (GNThreat.cpp:480-487).
	if (bNotifiedDeath)
	{
		LogTerminalRefused(TEXT("NotifyPlayerDied"), TEXT("death_path_already_ran"));
		return;
	}
	bNotifiedDeath = true;

	// Not FinishNight(false) any more. That call ended the night in the same
	// frame the lunge was issued, which is precisely what made the Grab
	// one-shot unrenderable (Research/threat_anim_pie_2026-09-27.md F9). The
	// scare beat now runs first and hands off to CommitDeath -> ResolveLose, so
	// the night's result is still recorded — one path, just not instantaneously.
	BeginJumpscare(FName(TEXT("threat_attack")));
}

void AGrandpaNightGameMode::NotifyThreatStateChanged(EGNThreatState NewState)
{
	OnThreatStateChanged(NewState);

	// A state change is the cheapest reliable moment to re-read the tier, and it
	// is when the audio mix most wants to change.
	RefreshProximityTier();

	// The mirror the director's own header names as the intended wiring:
	// GNAudioDirector.h:426-436 points at THIS function ("the intended wiring is
	// AGrandpaNightGameMode::NotifyThreatStateChanged (GrandpaNightGameMode.h:53)
	// forwarding EGNThreatState straight in"), and the wire did not exist. Until
	// it did, the beds were frozen on whatever state last called
	// SetThreatState — the 2026-09-28 10:22:55 PIE session shows
	// "MIXER state=EGNThreatAudioState::Wander" and no second mixer line in the
	// following 6 minutes, while the threat's own state line never changed
	// either.
	//
	// MirrorThreatState is a cast, not a table: the static_asserts at
	// GNAudioDirector.h:121-126 pin EGNThreatAudioState to EGNThreatState
	// element-for-element, so a new AI state fails to compile rather than
	// silently mapping onto the wrong mix.
	//
	// AFTER the Blueprint event, for the same C++-first/Blueprint-second
	// contract this file uses everywhere else (see the jumpscare ordering note at
	// :752-754): a Blueprint that plays its own stinger layers under the
	// director's mix instead of racing it.
	if (UGNAudioDirector* const Audio = ResolveAudioDirector())
	{
		Audio->MirrorThreatState(NewState);
	}
}

EGNProximity AGrandpaNightGameMode::GetProximityTier() const
{
	if (!Threat || !PlayerCharacter)
	{
		return EGNProximity::Far;
	}

	const float Distance = FVector::Dist(Threat->GetActorLocation(), PlayerCharacter->GetActorLocation());

	// ⛔ THE COMMENT HERE USED TO DESCRIBE A GUARD THE CODE DID NOT HAVE. It
	// said "Near is tested first because ... a mis-set pair (Close > Near)" —
	// and then the code tested Close first, so with Close > Near every distance
	// that could be Near was already <= Close and the Near tier vanished whole
	// (RV04-03). Both distances are EditAnywhere, so that mis-set pair is one
	// inspector edit away.
	//
	// The guard is now real rather than described: the pair is ordered before it
	// is tested. Ordering (instead of testing Near first) is what keeps BOTH
	// tiers reachable — with the values swapped, Close = 5000 / Near = 3600, a
	// Near-first test would still return Close for everything under 3600 and the
	// Near band would remain empty. Sorting the thresholds yields the two bands
	// the author meant: <= min is Close, (min, max] is Near.
	const float CloseRadius = FMath::Min(CloseProximityDistance, NearProximityDistance);
	const float NearRadius = FMath::Max(CloseProximityDistance, NearProximityDistance);

	if (Distance <= CloseRadius)
	{
		return EGNProximity::Close;
	}
	if (Distance <= NearRadius)
	{
		return EGNProximity::Near;
	}
	return EGNProximity::Far;
}

void AGrandpaNightGameMode::RefreshProximityTier()
{
	const EGNProximity NewTier = GetProximityTier();
	if (NewTier != CurrentProximityTier)
	{
		CurrentProximityTier = NewTier;
		OnProximityTierChanged(NewTier);
	}
}

void AGrandpaNightGameMode::FinishNight(bool bSurvived)
{
	bNightOver = true;

	if (Threat)
	{
		Threat->SetThreatEnabled(false);
	}

	// ⛔ A NIGHT THAT ENDS MUST NOT LEAVE A BEAT OR A CUTSCENE RUNNING (RV04-05).
	//
	// The result page runs unpaused, so anything still open when the night line
	// is written keeps ticking afterwards. A chase that overlapped the result
	// therefore used to resolve AFTER the night's own verdict, firing its music
	// and OnChaseBeatResolved on the result page. A cutscene that overlapped it
	// kept the view target and the receiver's input lock on a screen the player
	// is supposed to be able to click. Closing both here — before the menu opens
	// and before the night hooks fire — is what makes the night line the LAST
	// thing that happens in the world rather than just the last thing logged.
	//
	// NightEnded, not Timeout: the beat did not run out of time, the night did.
	if (IsChaseActive())
	{
		EndChaseBeat(EGNChaseOutcome::NightEnded);

		// The beat's music belongs to the beat, not to the result page. On a
		// win the dawn stinger is fired right after this returns (ResolveWin's
		// PlayWinBeat), so stopping here cannot cut it short; on a loss the
		// night's designed end state is silence (GDD.md:95).
		UGNAudioPlayMap::StopMusic(bSurvived
			? TEXT("night won - the result page owns the mix")
			: TEXT("night ended - GDD.md:95 fail state is silence"));
	}

	if (UWorld* const World = GetWorld())
	{
		for (TActorIterator<AGNCutsceneEndpoint> It(World); It; ++It)
		{
			AGNCutsceneEndpoint* const Endpoint = *It;
			if (Endpoint == nullptr || !Endpoint->IsPlaying())
			{
				continue;
			}

			// Releases the receiver's input lock as well as playback
			// (GNCutsceneEndpoint.h:172-177), which is the half a result page
			// cannot live without: a page that cannot be clicked is a soft-lock.
			Endpoint->StopCutscene();
			UE_LOG(LogGNLog, Log,
				TEXT("[GNLog] night end cutscene STOPPED endpoint='%s' (the result page takes the view target and the input)"),
				*Endpoint->GetName());
			break;
		}
	}

	// ⛔ THE END-OF-NIGHT SCREEN, AND WHY IT IS HERE RATHER THAN IN THE HOOKS.
	//
	// FinishNight is the ONE place both outcomes converge: ResolveWin calls it
	// (GrandpaNightGameMode.cpp:1781) and ResolveLose calls it (:1807), and both
	// have already latched bNightOver. So this is the first frame on which the
	// night's result is a recorded fact, which is exactly what a result screen
	// has to state. Before it existed, both outcomes presented NOTHING: the two
	// hooks below are BlueprintImplementableEvents with no C++ implementer and
	// no Widget Blueprint in Content/, so a win ended on a dawn with no words
	// and a death ended on a black frame whose only exits were Alt+F4 - Esc
	// reaches OpenPauseMenu, which refuses with night-already-over, and the
	// pause menu's own ABANDON NIGHT refuses on the same answer.
	//
	// C++ FIRST, BLUEPRINT SECOND - the same ordering contract as
	// CommitDeath (:1467-1470) and GNThreat::SetState: the screen is up before
	// a Blueprint is told the night ended, so a hook that wants to react to it
	// reacts to something that exists.
	//
	// Safe when there is no menu subsystem (a headless test world, a dedicated
	// server): ResolveMenuSystem returns null and nothing happens, which is the
	// same degradation PresentMainMenu already relies on.
	//
	// The lookup is per call and not cached, deliberately: FinishNight runs once
	// per night, so a member pointer would buy nothing and would be one more
	// thing that can go stale across a level travel. ResolveAudioDirector caches
	// for the opposite reason - it is asked once per beat.
	if (UGNMenuSystem* const Menu = ResolveMenuSystem())
	{
		Menu->OpenNightResult(bSurvived ? EGNMenuResult::Survived : EGNMenuResult::Caught);
	}

	if (bSurvived)
	{
		OnNightSurvived();
	}
	else
	{
		OnNightFailed();
	}
}

bool AGrandpaNightGameMode::IsWorldUnavailable() const
{
	// UWorld::bIsTearingDown is public — Engine/Classes/Engine/World.h:1347,
	// under the `public:` at :1323 — and this module already reads it:
	// GNShotDirector.cpp:142 (PlayCutscene refuses) and :439 (SpawnShotActor
	// refuses). Same test, same reason, so it is not a new convention here.
	//
	// A null world is folded into the same answer on purpose. Every consumer of
	// this predicate is about to touch a camera, an audio device or a
	// Blueprint, and all three are meaningless without a world, so "no world"
	// and "the world is going away" need the same handling: skip the
	// presentation, keep the bookkeeping, say so in the log.
	const UWorld* World = GetWorld();
	return World == nullptr || World->bIsTearingDown;
}

bool AGrandpaNightGameMode::ClearLiveCutscene()
{
	// A cutscene and a jumpscare both want the view target and the input, and
	// only one of them can have them. The director is the project's own
	// cutscene authority — three code-driven cutscenes that need no editor asset
	// (GNShotDirector.h:1-12) — so it is also the right thing to ask.
	//
	// Found by iteration rather than by a UPROPERTY because a level may place
	// any number of them, and because the harness spawns its own at runtime
	// (verify_loop.py:1890-1897), so a cached pointer would be null in exactly
	// the case that matters.
	for (TActorIterator<AGNShotDirectorActor> It(GetWorld()); It; ++It)
	{
		AGNShotDirectorActor* Director = *It;
		if (!Director || !Director->IsPlaying())
		{
			continue;
		}

		// StopCutscene(true) restores the input as well as the view target
		// (GNShotDirector.h:169). Both are wanted: a player who is about to die
		// must not be left unable to look around, and a death screen that cannot
		// take the view target has nothing to show itself on.
		//
		// Safe to call during a live beat — the director tears a live cutscene
		// down the same way when PlayCutscene re-enters it
		// (GNShotDirector.cpp:165-168), and StopCutscene is a no-op when nothing
		// is playing (:201-204).
		Director->StopCutscene(true);

		UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat jumpscare cutscene_cleared director='%s' input_restored=1"),
			*Director->GetName());
		return true;
	}
	return false;
}

bool AGrandpaNightGameMode::IsCutscenePlaying() const
{
	// Iteration, not a cached pointer: SpawnCutsceneEndpoint() (:2635-2637)
	// refuses to cache one for the same reason, and a cache field would be null
	// in exactly the case that matters - a level that placed its own endpoint.
	// The caller stops asking once the objective has been revealed, so this is
	// bounded to the first ~10 s of a night rather than paid every frame.
	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return false;
	}
	for (TActorIterator<AGNCutsceneEndpoint> It(World); It; ++It)
	{
		if (const AGNCutsceneEndpoint* const Endpoint = *It)
		{
			if (Endpoint->IsPlaying())
			{
				return true;
			}
		}
	}
	return false;
}

void AGrandpaNightGameMode::EnsureHudWidget()
{
	if (HudWidget)
	{
		return;
	}

	UWorld* const World = GetWorld();
	if (!World)
	{
		return;
	}

	// A local controller with a valid Player is the precondition CreateWidget
	// actually checks; GetFirstPlayerController alone is not enough during the
	// first frames of a level load.
	APlayerController* const PC = World->GetFirstPlayerController();
	if (!PC || !PC->GetLocalPlayer())
	{
		return; // retry next frame
	}

	UGNHudWidget* const Widget = CreateWidget<UGNHudWidget>(PC, UGNHudWidget::StaticClass());
	if (!Widget)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] hud widget creation FAILED level=%s reason=CreateWidget-returned-null"),
			*GetWorld()->GetMapName());
		return;
	}

	Widget->SetClockOpacity(HudClockOpacity);

	// Z 10: above the game, below the pause menu (200) and the main menu (100),
	// which is the order UI_SPEC.md §3 fixes. AddToPlayerScreen rather than
	// AddToViewport for the reason the main menu records at :841-851 — it returns
	// a bool, so a silent failure is impossible.
	if (!Widget->AddToPlayerScreen(/*ZOrder*/ 10))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] hud widget FAILED level=%s reason=AddToPlayerScreen-returned-false"),
			*GetWorld()->GetMapName());
		return;
	}

	HudWidget = Widget;

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] hud widget added zorder=10 clock_opacity=%.2f objective_delay_s=%.2f"),
		HudClockOpacity, ObjectiveRevealDelaySeconds);
}

void AGrandpaNightGameMode::SpawnCutsceneEndpoint()
{
	// Found by iteration rather than by a cached pointer, for the same reason
	// ClearLiveCutscene() is (:1815-1818): a level may place one by hand, and a
	// cache field would be null in exactly the case that matters.
	for (TActorIterator<AGNCutsceneEndpoint> It(GetWorld()); It; ++It)
	{
		if (AGNCutsceneEndpoint* const Existing = *It)
		{
			UE_LOG(LogGNLog, Verbose,
				TEXT("[GNLog] cutscene endpoint REUSED endpoint='%s' (a second one would speak every line twice)"),
				*Existing->GetName());
			return;
		}
	}

	UWorld* const World = GetWorld();
	if (World == nullptr || World->bIsTearingDown)
	{
		// Folded into the same answer as IsWorldUnavailable() (:1804-1805), for
		// the same reason: a presentation that needs a world must say it has none.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint NOT spawned reason=%s"),
			(World == nullptr) ? TEXT("no-world") : TEXT("world-tearing-down"));
		return;
	}

	AGNCutsceneEndpoint* const Spawned =
		World->SpawnActor<AGNCutsceneEndpoint>(
			AGNCutsceneEndpoint::StaticClass(),
			FTransform::Identity);

	if (Spawned == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint NOT spawned reason=spawn-returned-null"));
		return;
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint SPAWNED endpoint='%s' level=%s"),
		*Spawned->GetName(), *UGameplayStatics::GetCurrentLevelName(this, true));
}

void AGrandpaNightGameMode::PlayJumpscareCameraAction()
{
	APlayerController* const PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC)
	{
		// Not fatal and not silent. A jumpscare with no controller is a
		// listen-server-less or pre-possession frame, and the beat still runs;
		// it just has nothing to move.
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] night beat jumpscare camera skipped: no PlayerController (GetPlayerController(0) returned null)"));
		return;
	}

	// Step 1 — snap the view onto Grandpa.
	//
	// GDD.md:46 asks for «лицо Деда с antag.png враскачку» — his face filling the
	// frame. Nothing about the camera does that by itself: a first-person player
	// who is looking at the floor when he is caught gets a jumpscare of their
	// own boots. So the control rotation is put on him.
	//
	// Yaw only, deliberately. Pitch is left where the player put it: a
	// first-person camera in this project sits at eye height, so a full
	// LookAt would be correct at a standing eye level and wrong the moment the
	// player is crouched, and a jumpscare is not the moment to discover that.
	// FVector::Rotation() is Core/Public/Math/Vector.h:832, documented there as
	// identical to ToOrientationRotator(), setting roll to zero.
	bool bSnapped = false;
	if (Threat)
	{
		// APlayerController::GetFocalLocation — Engine/Classes/GameFramework/
		// PlayerController.h:2195, public (under the `public:` at :2013) and
		// virtual. The pawn's own location would be wrong here: a first-person
		// camera sits at eye height, and snapping to the capsule's centre would
		// aim the view at Grandpa's shins.
		const FVector ToThreat = Threat->GetActorLocation() - PC->GetFocalLocation();
		if (!ToThreat.IsNearlyZero())
		{
			// AController::SetControlRotation — Engine/Classes/GameFramework/
			// Controller.h:163, public and UFUNCTION(BlueprintCallable). It also
			// writes the root component's rotation when that component is
			// absolutely rotated, which is the correct behaviour for a camera
			// move and the reason this is used instead of writing the pawn's
			// rotation directly.
			PC->SetControlRotation(FRotator(0.0f, ToThreat.Rotation().Yaw, 0.0f));
			bSnapped = true;
		}
	}

	// Step 2 — the red screen. GDD.md:46 names «красный экран» in the same breath
	// as the scare, so this is the GDD's own beat and not a horror-genre
	// embellishment.
	//
	// APlayerCameraManager::StartCameraFade —
	// Engine/Classes/Camera/PlayerCameraManager.h:865:
	//   ENGINE_API virtual void StartCameraFade(float FromAlpha, float ToAlpha,
	//     float Duration, FLinearColor Color, bool bShouldFadeAudio = false,
	//     bool bHoldWhenFinished = false);
	// Duration is the JumpscareDuration, not half of it: the fade has to last as
	// long as the beat or the hand-off cuts it off mid-ramp and the result is a
	// flicker rather than a hold. bHoldWhenFinished is false because the death
	// beat's own fade to black is what ends it, and a held fade would fight it.
	bool bFaded = false;
	if (APlayerCameraManager* const PCM = PC->PlayerCameraManager)
	{
		// 0.85 red, not 1.0: the clip on top of it is already the loudest file in
		// the batch, and a fully saturated red at full alpha over it clips.
		PCM->StartCameraFade(0.0f, 1.0f, FMath::Max(JumpscareDuration, 0.05f),
			FLinearColor(0.85f, 0.0f, 0.0f, 1.0f), /*bShouldFadeAudio=*/false, /*bHoldWhenFinished=*/false);
		bFaded = true;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat jumpscare camera snap=%d fade=%d fade_seconds=%.3f threat=%s"),
		bSnapped ? 1 : 0, bFaded ? 1 : 0, JumpscareDuration,
		Threat ? *Threat->GetName() : TEXT("None"));
}

void AGrandpaNightGameMode::PlayDeathFadeToBlack()
{
	APlayerController* const PC = UGameplayStatics::GetPlayerController(this, 0);
	APlayerCameraManager* const PCM = PC ? PC->PlayerCameraManager : nullptr;
	if (!PCM)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] night beat death fade skipped: no APlayerCameraManager on the local controller"));
		return;
	}

	// 0.0 -> 1.0 against black, over the 1.2 s ui_spec_2026-09-27.md §3.5
	// names, and HELD at the end.
	//
	// ⛔ THE ARGUMENTS WERE BACKWARDS AND THE BEAT RAN IN REVERSE. StartCameraFade
	// stores (From, To) as FadeAlpha (PlayerCameraManager.cpp:1385-1403) and
	// UpdateCamera interpolates FadeAlpha.X -> FadeAlpha.Y (:978-990). So
	// (1.0, 0.0) started the overlay fully opaquely and animated it to clear:
	// a fade IN from black. With bHoldWhenFinished=false the completion path
	// calls StopCameraFade, which leaves FadeAmount = FadeAlpha.Y = 0 and
	// disables the overlay (:986-989, :1405-1414) - i.e. the 1.2 s beat ended
	// with a fully visible screen, the opposite of a death fade.
	//
	// (0.0, 1.0, hold=true) starts at the clear state the jumpscare's own red
	// fade leaves behind (its `hold=false` completion also stops and clears the
	// overlay, :3128) and holds solid black once the beat ends, so the night
	// result opens against black rather than against the scene.
	PCM->StartCameraFade(0.0f, 1.0f, DeathFadeToBlackSeconds,
		FLinearColor::Black, /*bShouldFadeAudio=*/false, /*bHoldWhenFinished=*/true);

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat death fade_to_black seconds=%.3f"), DeathFadeToBlackSeconds);
}

void AGrandpaNightGameMode::PlayJumpscareStinger()
{
	// GDD.md:46's «белый шум». The clip is one of the 51 files in
	// Audio/Generated/ (Stinger_Jumpscare.wav, 74 924 bytes) and it is in
	// UGNAudioDirector's whitelist at GNAudioDirector.cpp:195, so ResolveClip()
	// can find it — the whitelist is the only door to a clip
	// (GNAudioDirector.h:437-440), which is also why no path outside
	// Audio/Generated/ is reachable from here.
	//
	// The director is a GameInstance subsystem, so it is reached through the
	// game instance rather than the world. Both null-checks and both skips are
	// logged: a headless test world has no game instance at all, and a
	// commandlet has no audio device, and neither may be allowed to take the
	// death beat down with it.
	//
	// Now the CACHED resolver rather than an inline resolve, so this function
	// and BeginPlay cannot disagree about whether the mixer exists. The
	// resolver itself owns the two logged null cases (added with the cache);
	// this function only decides what a missing mixer means for a jump.
	UGNAudioDirector* const Audio = ResolveAudioDirector();
	if (!Audio)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] night beat jumpscare stinger skipped: no UGNAudioDirector on the game instance"));
		return;
	}

	// PlayOneShot(FName, float, float) — GNAudioDirector.h:319, on the dry 2D
	// bus, which is the right bus for "this is happening to you". It returns
	// bool and false is a normal outcome (an unknown id, a missing file), so a
	// false is reported rather than treated as a fault.
	const bool bPlayed = Audio->PlayOneShot(JumpscareStingerClip, JumpscareStingerGainDb);
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night beat jumpscare stinger clip='%s' gain_db=%.2f played=%d"),
		*JumpscareStingerClip.ToString(), JumpscareStingerGainDb, bPlayed ? 1 : 0);
}

// =========================================================================
// Audio beat wiring — ADDED 2026-09-28
//
// Four thin forwards, all of them resolving a beat name and handing it to
// UGNAudioPlayMap. The rule this section follows is that it makes NO audio
// decisions: not a trim, not a bus, not a crossfade, not a voice choice. Those
// all live in the trigger map, and the reason is that a beat's mix has to be
// reviewable in one table — a designer asking "what does the 4 AM mark sound
// like" has to be able to read one row, not grep two files.
//
// FireBeat already logs its own refusal reasons and never throws, so none of
// these need a subsystem guard of their own: a headless world, a missing audio
// device or a commandlet all end in a logged skip, which is the same treatment
// PlayJumpscareStinger above gives them.
// =========================================================================

// =========================================================================
// Voice triggers (w14) — the CALLER layer P1-10 was missing.
//
// The play map has authored a row for almost every voice line since it was
// written; what it did not have was a caller. Twenty-odd rows with a Voice id
// had zero callers, so the line was unreachable while every test stayed
// green. This section supplies callers for nine of them and invents nothing:
// every dispatch below goes through UGNAudioPlayMap::FireBeat, which owns the
// row, the mix and the one [GNLog] line.
//
// What is deliberately NOT here:
//   * no fallback loudness, no fallback clip, no second queue — a beat that
//     cannot play logs its reason in FireBeat and the night continues;
//   * no line placement that belongs to a story decision. The phone cluster
//     (Ignat09 / Grandma01 / Grandma02 / Grandma04) and Grandpa05 are
//     owner-blocked and stay unwired;
//   * no "fix" for the HourZeroMark double-owner. The park's Ignat03 belongs
//     to the CS_01 payload; the tower gets the row because it has no
//     cutscene. See GNAudioPlayMap.cpp's level-cue table.
// =========================================================================

bool AGrandpaNightGameMode::ShouldFireSprintCue(bool bAlreadyFired, bool bWasSprinting, bool bIsSprinting)
{
	// Rising edge, once. `!bWasSprinting` is the load-bearing term: without it
	// a player who holds Shift would re-satisfy the condition every frame, and
	// the latch is what actually stops the second fire — the edge is what makes
	// the cue land when the sprint STARTS rather than whenever it is sampled.
	return !bAlreadyFired && !bWasSprinting && bIsSprinting;
}

bool AGrandpaNightGameMode::ShouldFireCarouselCue(const FString& CurrentLevelName, const FVector& PlayerLocation, float RadiusCm)
{
	// Park only. GDD.md:69 and :225 put the carousel in the park; firing the
	// line on another level would describe scenery that is not there.
	if (!CurrentLevelName.Equals(TEXT("L_ParkNight"), ESearchCase::IgnoreCase))
	{
		return false;
	}
	if (RadiusCm <= 0.0f)
	{
		return false;
	}
	// 2D: the carousel is a ground prop, and the player's Z differs between a
	// standing capsule and a crouched one — a 3D distance would make the
	// crouch silently change the trigger radius.
	return FVector::DistSquared2D(PlayerLocation, FVector::ZeroVector) <= FMath::Square(RadiusCm);
}

EGNBeatCue AGrandpaNightGameMode::ChaseMusicCue(EGNChaseBeat Beat)
{
	switch (Beat)
	{
	case EGNChaseBeat::YardSprint: return EGNBeatCue::ChaseOneStart;
	case EGNChaseBeat::TowerClimb: return EGNBeatCue::ChaseTwoStart;
	default: return EGNBeatCue::None;
	}
}

void AGrandpaNightGameMode::CheckLevelVoiceCues(const FString& CurrentLevelName)
{
	const int32 NumCues = UGNAudioPlayMap::NumLevelCues();

	// Re-synced on a size mismatch rather than sized in the constructor, for
	// the reason ChaseBeatsFired is: the table is built-time data that a lane
	// may extend, and a stale array must not index a row that no longer exists
	// or miss one that now does.
	if (LevelCuesFired.Num() != NumCues)
	{
		LevelCuesFired.SetNumZeroed(NumCues);
	}

	const FName CurrentLevel(*CurrentLevelName);

	// Cheap early-out. Rows for OTHER levels are never marked fired — a night
	// belongs to one map, and writing "fired" for a cue that could never apply
	// would be a latch with no fact behind it. So the predicate is "is there
	// anything pending FOR THIS LEVEL", and once the answer is no the cutscene
	// iterator below is not paid again.
	bool bAnyPendingForThisLevel = false;
	FGNLevelCueRow Row;
	for (int32 Index = 0; Index < NumCues; ++Index)
	{
		if (!LevelCuesFired[Index]
			&& UGNAudioPlayMap::GetLevelCue(Index, Row)
			&& Row.Level == CurrentLevel)
		{
			bAnyPendingForThisLevel = true;
			break;
		}
	}
	if (!bAnyPendingForThisLevel)
	{
		return;
	}

	// One read for the whole pass: the veto is a property of this frame, not of
	// a row. IsCutscenePlaying() iterates the endpoints, and bounding it to the
	// frames where a cue is still pending keeps it off the steady-state path.
	const bool bCutscenePlaying = IsCutscenePlaying();

	for (int32 Index = 0; Index < NumCues; ++Index)
	{
		if (LevelCuesFired[Index] || !UGNAudioPlayMap::GetLevelCue(Index, Row))
		{
			continue;
		}
		if (Row.Level != CurrentLevel)
		{
			continue;
		}
		if (!UGNAudioPlayMap::ShouldFireLevelCue(NightElapsedSeconds, Row.AtSeconds, bCutscenePlaying))
		{
			continue;
		}

		// Latched BEFORE the dispatch, and latched even if FireBeat returns
		// false (no director, no device): the alternative is a skip line every
		// frame for the rest of the night, and "the audio was missing" is not a
		// reason to retry a one-shot cue forever.
		LevelCuesFired[Index] = true;
		FireVoiceTrigger(Row.Beat);
	}
}

void AGrandpaNightGameMode::CheckStateVoiceTriggers(const FString& CurrentLevelName)
{
	// The sprint rising edge. POLLED rather than notified, and that is a file-
	// ownership decision recorded in the design: AGNCharacter's HandleSprintStart
	// has no game-mode hook, and adding one would edit the project's hottest
	// shared file for one bool. The poll reads the same public predicate the HUD
	// and the noise ladder read, so it cannot drift from what sprint means.
	const bool bSprinting = (PlayerCharacter != nullptr) && PlayerCharacter->IsChaseSprintActive();
	if (ShouldFireSprintCue(bRainCueFired, bWasSprinting, bSprinting))
	{
		bRainCueFired = true;
		FireVoiceTrigger(RainCueBeat);
	}
	bWasSprinting = bSprinting;

	// The carousel proximity cue. Radius = CloseProximityDistance (1200 cm,
	// EditAnywhere) rather than a second hardcoded number: the design makes the
	// radius owner-tunable, and the same distance already means "close" to the
	// audio tier.
	if (!bCarouselCueFired && PlayerCharacter != nullptr
		&& ShouldFireCarouselCue(CurrentLevelName, PlayerCharacter->GetActorLocation(), CloseProximityDistance))
	{
		bCarouselCueFired = true;
		FireVoiceTrigger(CarouselCueBeat);
	}
}

void AGrandpaNightGameMode::FireVoiceTrigger(EGNBeatCue Beat)
{
	const int32 Ordinal = static_cast<int32>(Beat);
	if (Beat == EGNBeatCue::None || Ordinal >= static_cast<int32>(EGNBeatCue::Count))
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] voice trigger REFUSED ordinal=%d reason=not-a-table-beat"), Ordinal);
		return;
	}

	if (VoiceTriggerFireCounts.Num() != static_cast<int32>(EGNBeatCue::Count))
	{
		VoiceTriggerFireCounts.SetNumZeroed(static_cast<int32>(EGNBeatCue::Count));
	}

	// Increment BEFORE the dispatch so the counter reports the dispatch even
	// when FireBeat is refused for want of a world or a mixer. The counter is a
	// record of TRIGGERING, not of playback — playback evidence is FireBeat's
	// own line and, ultimately, a human's ears.
	const int32 Count = ++VoiceTriggerFireCounts[Ordinal];
	const bool bPlayed = UGNAudioPlayMap::FireBeat(Beat);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] voice trigger beat=%s elapsed_s=%.3f played=%d count=%d"),
		*UGNAudioPlayMap::GetBeatName(Beat).ToString(), NightElapsedSeconds, bPlayed ? 1 : 0, Count);
}

int32 AGrandpaNightGameMode::GetVoiceTriggerFireCount(EGNBeatCue Beat) const
{
	const int32 Ordinal = static_cast<int32>(Beat);
	return VoiceTriggerFireCounts.IsValidIndex(Ordinal) ? VoiceTriggerFireCounts[Ordinal] : 0;
}

void AGrandpaNightGameMode::PlayNightClockBeat(int32 Hour)
{
	// Hour 0 is the only boundary with a line to play, so it is the only one that
	// gets a distinct beat. Clamped rather than trusted: CurrentGameHour is
	// monotone and reaches exactly 6.0, but a harness that sets
	// RealSecondsPerGameHour mid-night (the GameMode's own comment at :611-615 says
	// it can) can overshoot, and an out-of-range hour must not index a table.
	const int32 SafeHour = FMath::Clamp(Hour, 0, 5);

	const bool bPlayed = UGNAudioPlayMap::FireBeat(
		SafeHour == 0 ? EGNBeatCue::HourZeroMark : EGNBeatCue::HourMark);

	// ⚠ READ THIS BEFORE "FIXING" IT. The later hours are SILENT and that is a
	// reported asset gap, not an oversight: there is no clock-tick file in
	// Audio/Generated/, Audio/Music/ or Audio/Raw/. Row 1 of
	// Research/audio_coverage_gap_2026-09-28.md. Whoever adds the asset only has
	// to fill one table row in GNAudioPlayMap.cpp — nothing here changes.
	//
	// ⛔ hour= IS THE REAL BOUNDARY; cue_hour= IS THE CLAMPED TABLE INDEX.
	// This line used to print SafeHour alone, so the 6:00 boundary (Hour = 6,
	// clamped to 5 so the table cannot be indexed out of range) was logged as a
	// SECOND `hour=5` line on every winning night — w92_runE.log:2315 and :2380
	// are the pair. A reader counting boundaries saw hour 5 twice and hour 6 not
	// at all, and the clamp was invisible. Printing both keeps the clamp honest
	// about itself instead of hiding it behind the cue selection.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night clock hour=%d cue_hour=%d beat=%s played=%d night_hours=%.3f"),
		Hour, SafeHour, *UGNAudioPlayMap::GetBeatName(SafeHour == 0 ? EGNBeatCue::HourZeroMark : EGNBeatCue::HourMark).ToString(),
		bPlayed ? 1 : 0, CurrentGameHour);
}

void AGrandpaNightGameMode::PlayChaseMusicBeat(EGNChaseBeat Beat)
{
	// The index is the enum's, guarded the same way CheckChaseTriggers guards it
	// (:734): a bad ordinal gets no cue and says so, rather than indexing a
	// shifted row and playing the wrong chase cue over the right chase. The
	// mapping itself is ChaseMusicCue() so the double-ownership test can read
	// the shipped mapping instead of transcribing it.
	const EGNBeatCue Cue = ChaseMusicCue(Beat);
	if (Cue == EGNBeatCue::None)
	{
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] chase music skipped beat=%s reason=no-cue-for-this-beat"),
			GNChaseBeatName(Beat));
		return;
	}

	// The same beat also fires grandpa_01 — «тс-с-с» — which GDD.md:66 calls the
	// antagonist's ONLY line and places immediately before the lunge. That is
	// the line the engine had never fired, and a chase is the design's lunge.
	UGNAudioPlayMap::FireBeat(Cue);
}

void AGrandpaNightGameMode::PlayChaseResolveBeat(EGNChaseOutcome Outcome)
{
	if (Outcome == EGNChaseOutcome::Escape)
	{
		// Stop the cue rather than crossfading to something: GDD.md:233 is
		// "провал погони если Дед потерял (дистанция + время)", so an escape is
		// the music going away, not another cue arriving.
		UGNAudioPlayMap::FireBeat(EGNBeatCue::ChaseSurvived);
		return;
	}

	if (Outcome == EGNChaseOutcome::Captured)
	{
		// GDD.md:95: «Просто тишина: красное уходит в чёрное, и на чёрном —
		// тихое "Вас поймали. Дед догнал вас.", отсюда игрок сам возвращается
		// в меню». This fires a
		// beat that plays NOTHING, which is the entire point. The two files that
		// would contradict it — Stinger_Death (SFX lane) and STG_Death /
		// STG_Lose (music lane) — are deliberately NOT wired anywhere, and the
		// alternative is an owner decision, not a default. See the report.
		UGNAudioPlayMap::StopMusic(TEXT("chase captured - GDD.md:95 fail state is silence"));
		UGNAudioPlayMap::FireBeat(EGNBeatCue::DeathSilence);
	}
	// LosesHim and Timeout are not terminal for the night — the chase simply
	// ended — so they deliberately fire nothing and leave the music alone.
	// NightEnded fires nothing HERE for a different reason: FinishNight closes
	// the beat and stops the chase bed itself, because whether the night ended
	// in a win or a loss changes what should happen to the mix and that function
	// is the one that knows (RV04-05).
}

void AGrandpaNightGameMode::PlayWinBeat()
{
	// GDD.md:53: «Победа игры: 6:00 в сушильном цехе». STG_Win_Dawn is a 14 s
	// music-lane one-shot.
	//
	// ⚠ GDD.md:35 and :53 put the win in the drying shop while GDD.md:163 puts
	// the finale at the entrance ("Дед снимает кепку у подъезда"). Those two
	// readings want different cues, and this beat is the drying-shop one. If the
	// entrance wins the argument, this is the row to change — not the code
	// around it. See the report.
	UGNAudioPlayMap::FireBeat(EGNBeatCue::DawnWin);
}

void AGrandpaNightGameMode::LogTerminal(EGNTerminalState State, const TCHAR* Trigger, const TCHAR* Outcome) const
{
	// THE evidence line. One per transition, never per frame.
	//
	// The shape is fixed by a consumer, not chosen here.
	// `_staging/build/verify_loop.py:1499-1511` (S21_TERMINAL_LOG_GAP) counts
	// lines with
	//     "OnNightSurvived" in l   or   "night survived" in l.lower()    # winners
	//     "OnNightFailed"   in l   or   "night failed"   in l.lower()    # losers
	// Two things follow, and both are load-bearing:
	//
	//   * `l.lower()` means the prose half must be LOWER CASE. The event name
	//     alone does not satisfy the second test: "OnNightSurvived".lower() is
	//     "onnightsurvived", which contains no space and therefore never matches
	//     the needle "night survived".
	//   * The test is a RAW substring on the line, NOT LogCursor.has() — and
	//     has() is the whitespace-insensitive one (verify_loop.py:286-289,
	//     :323-324). S21 does not use it. So the prose must be separated by a
	//     single space, not a tab and not an underscore. `_norm` would have
	//     accepted anything; the raw `in` will not.
	//
	// Hence the exact leading phrase, and hence `event=` carrying the exact
	// casing of the Blueprint event that fires alongside it. The prose lead and
	// the event name are the two independent halves of the same fact, and
	// emitting both means the stage's two alternatives are each satisfiable.
	//
	// Everything after `outcome=` is for a human reading the log: the state, the
	// trigger that caused it, the night time on two scales, and the result.
	//
	// NOTE ON WHAT S21 CAN AND CANNOT SEE, recorded here so the next reader does
	// not have to rediscover it: S21 runs in the "jumpscare_and_death" PIE
	// session (verify_loop.py:2596-2599), in which the player is KILLED. A win
	// cannot occur in that session, so `survived_lines` will read 0 there and
	// the win line is only ever observable in the later "dawn_and_win" session.
	// The stage also returns FAIL unconditionally at :1507 — it is a hard-coded
	// FAIL today, not a conditional one — so populating the counts is what this
	// line can achieve; flipping the stage to PASS is a harness change and is
	// out of scope for the C++.
	const FString Prose = (State == EGNTerminalState::Win)
		? TEXT("night survived")
		: ((State == EGNTerminalState::Lose) ? TEXT("night failed") : TEXT("night terminal"));

	const FString EventName = (State == EGNTerminalState::Win)
		? TEXT("OnNightSurvived")
		: ((State == EGNTerminalState::Lose) ? TEXT("OnNightFailed") : TEXT("None"));

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] %s state=%s trigger=%s outcome=%s night_hours=%.3f elapsed_s=%.3f event=%s"),
		*Prose,
		GNTerminalStateName(State),
		(Trigger != nullptr && Trigger[0] != TEXT('\0')) ? Trigger : TEXT("unspecified"),
		Outcome,
		CurrentGameHour,
		NightElapsedSeconds,
		*EventName);

	// The same line, in memory, for the test-observable ledger. Identical text to
	// what was just logged - deliberately, so a test and a log reader cannot
	// disagree about what happened. See the header for why the log channel alone
	// is not assertable under the automation controller.
	TerminalAuditLog.Add(FString::Printf(
		TEXT("[GNLog] %s state=%s trigger=%s outcome=%s night_hours=%.3f elapsed_s=%.3f event=%s"),
		*Prose,
		GNTerminalStateName(State),
		(Trigger != nullptr && Trigger[0] != TEXT('\0')) ? Trigger : TEXT("unspecified"),
		Outcome,
		CurrentGameHour,
		NightElapsedSeconds,
		*EventName));
}

int32 AGrandpaNightGameMode::CountTerminalAuditContaining(const FString& Needle) const
{
	// ESearchCase::CaseSensitive, NOT FString::Contains' default of IgnoreCase -
	// a helper that looks exact but is not has already caused one false pass in
	// this project.
	int32 Count = 0;
	for (const FString& Line : TerminalAuditLog)
	{
		if (Line.Contains(Needle, ESearchCase::CaseSensitive))
		{
			++Count;
		}
	}
	return Count;
}

void AGrandpaNightGameMode::LogTerminalRefused(const TCHAR* What, const TCHAR* Reason) const
{
	// A guard that fires silently is indistinguishable from a guard that is not
	// there, and every latch in this file exists to be load-bearing. These lines
	// are also how "the beat was entered twice" is told apart from "the beat
	// never started" — the state line cannot show either, because it correctly
	// does not fire on a refusal.
	//
	// THREE FIELD NAMES ARE DELIBERATELY NOT SHARED WITH LogTerminal, and this is
	// a contract, not a style choice:
	//   * the message contains neither "night survived" nor "night failed", so a
	//     grep counting results cannot count a refusal as a result;
	//   * it prints `current_state=`, NOT `state=`, because the harness-facing
	//     evidence is the substring "state=Lose" / "state=Win" / "state=Death" /
	//     "state=Jumpscare" (see LogTerminal). A refusal that printed
	//     "state=Lose" would be indistinguishable from the real loss line to any
	//     counter reading `state=Lose`, and would double-count a loss that
	//     happened exactly once;
	//   * it prints neither `trigger=` nor `outcome=` nor `event=`, so the
	//     per-line content assertions on a real terminal line cannot be
	//     satisfied by a refusal line.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] night terminal refused call=%s reason=%s current_state=%s night_over=%d elapsed_s=%.3f"),
		What,
		Reason,
		GNTerminalStateName(TerminalState),
		bNightOver ? 1 : 0,
		NightElapsedSeconds);

	// Same line again into the ledger. The three non-colliding field names above
	// are what keep a refusal from ever satisfying a counter that is looking for
	// a result, and they hold identically for this in-memory copy - which is the
	// point: the ledger is a second OBSERVATION of the same event, not a second
	// decision about it.
	TerminalAuditLog.Add(FString::Printf(
		TEXT("[GNLog] night terminal refused call=%s reason=%s current_state=%s night_over=%d elapsed_s=%.3f"),
		What,
		Reason,
		GNTerminalStateName(TerminalState),
		bNightOver ? 1 : 0,
		NightElapsedSeconds));
}
