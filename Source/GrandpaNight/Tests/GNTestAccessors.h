// Night with Grandpa - test-only accessors for members that are deliberately
// not public API.
//
// WHY THIS FILE EXISTS
// -------------------
// Several automation tests need to do things the shipping code must not be able
// to do:
//
//   * drive Tick() by hand, because a unit test has no world tick and the whole
//     point is to step stamina/battery arithmetic deterministically;
//   * read tunables (peek duration, listen stamina drain) that exist to be
//     asserted against, not called by gameplay.
//
// The three ways to arrange that are all wrong in one direction or another:
//
//   1. Make them public. Then any gameplay code can call Character->Tick(0.1f)
//      and step a possessed pawn outside the engine's tick. That is a real
//      encapsulation regression, not a theoretical one.
//   2. Declare 25 friend classes. It works, it is brittle (a renamed test breaks
//      the build of the class under test), and it scatters test knowledge
//      through a shipping header.
//   3. One friended accessor struct, per class. The header names exactly one
//      extra symbol, the accessor is test-only, and a renamed test changes
//      nothing outside Tests/.
//
// This is (3). The friend declarations are guarded by WITH_DEV_AUTOMATION_TESTS,
// so a Shipping build never even sees the friend.
//
// Nothing here is a stub: every function forwards to a real member, and if a
// member is renamed this file stops compiling rather than silently passing.

#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "CoreMinimal.h"

// Real includes, not forward declarations. A forward declaration is enough to
// name a type but NOT to call a member on it, so the inline definitions below
// need the complete type - otherwise every accessor body fails with
// C2027 "use of undefined type 'AGNCharacter'".
#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"

struct FGNCharacterTestAccessor
{
	/** Step the character manually. Reaches the protected AActor::Tick override
	 *  that the stamina/battery contracts are written against. */
	static void Tick(AGNCharacter& Character, float DeltaSeconds)
	{
		Character.Tick(DeltaSeconds);
	}

	/** Seconds a single peek may last before it is refused. */
	static float GetPeekMaxDuration(const AGNCharacter& Character)
	{
		return Character.GetPeekMaxDuration();
	}

	/** Stamina per second that listening costs (as opposed to battery). */
	static float GetListenStaminaDrainRate(const AGNCharacter& Character)
	{
		return Character.GetListenStaminaDrainRate();
	}
};

struct FGNGameModeTestAccessor
{
	/** Step the game mode manually, for the terminal-state and dawn-timer
	 *  contracts, which are pure clock arithmetic. */
	static void Tick(AGrandpaNightGameMode& GameMode, float DeltaSeconds)
	{
		GameMode.Tick(DeltaSeconds);
	}
};

#endif // WITH_DEV_AUTOMATION_TESTS
