// Night with Grandpa - the player controller, which exists for exactly one reason
// and says so.
//
// WHY THIS CLASS EXISTS AT ALL
// ===========================
// The pause menu could be opened and nothing could close it.
//
// UGNMenuSystem performs a REAL pause (APlayerController::SetPause, called at
// GNMenuSystem.cpp:1807; declared PlayerController.h:669), and a paused world
// does not tick. So while the game is paused the PlayerController does not run its
// input processing, Esc never reaches AGNCharacter::HandleMenuToggle, and the
// player is locked out of the game they just paused - with no way back and no
// crash to explain it.
//
// The flag that prevents that is bShouldPerformFullTickWhenPaused:
//
//   PlayerController.h:1749-1751
//     /** Whether we fully tick when the game is paused, if our tick function is
//      *  allowed to do so. If false, we do a minimal update during the tick. */
//     UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=PlayerController)
//     uint32 bShouldPerformFullTickWhenPaused : 1;
//
// It is EditAnywhere and BlueprintReadWrite, so it looks settable from a
// Blueprint, but the enclosing access specifier at that point in the header is
// PROTECTED, and there is no public setter anywhere in the file. Setting it from
// AGNCharacter is C2248, "cannot access protected member declared in class
// 'APlayerController'". Setting it in the character's CONSTRUCTOR is C2065,
// undeclared identifier, because APawn has no such member at all - both were
// tried and both are recorded here so neither is tried a third time.
//
// There IS a public getter, ShouldPerformFullTickWhenPaused()
// (PlayerController.h:2184), and TicksWhilePaused() below reads it directly. The
// getter ORs a VR-HMD term on top of the flag (PlayerController.cpp:6621-6626),
// so on a machine with a connected HMD it reads true for every controller; this
// project is non-VR.
//
// A SUBCLASS CAN set it, because protected members are reachable from a derived
// class. That is the whole reason this file exists, and it is a genuine engine
// constraint rather than a design preference: on a project with a Blueprint
// player controller this would be one checkbox, and this project has no
// Blueprint to put it on.
//
// WHAT IT DOES NOT DO
// ==================
// It does not own menu state, input mode, or the pause itself. UGNMenuSystem
// owns all three and this class only removes the engine-level obstacle to
// reaching it. A second owner of "is the game paused" is the exact mistake this
// project has shipped four times over with cvars, so there is deliberately
// nothing else in here.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "GNMenuPlayerController.generated.h"

/**
 * The project's only player controller.
 *
 * It adds no behaviour of its own beyond one engine flag, and that is the
 * correct size for it: the project's menu logic belongs to UGNMenuSystem, and
 * this class is the piece of plumbing the engine requires before that logic can
 * be reached while the game is paused.
 */
UCLASS()
class GRANDPANIGHT_API AGNMenuPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AGNMenuPlayerController();

	/**
	 * True when this controller will run its full tick while the game is
	 * paused.
	 *
	 * Reads the engine's own flag through its public getter rather than
	 * keeping a copy: a mirror is set once in the constructor and can never
	 * notice the real flag changing, so it would answer about the past instead
	 * of about the engine.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Menu")
	bool TicksWhilePaused() const { return ShouldPerformFullTickWhenPaused(); }
};
